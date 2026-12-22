import re
import shutil
import sys
from pathlib import Path


def normalize_platform(platform):
  # Normalize SPADE transport aliases to the server platform used internally.
  platform = str(platform).lower()
  return {
    "spade-prosody": "prosody",
    "spade-tigase": "tigase",
  }.get(platform, platform)


def normalize_comm_type(comm_type):
  # Use the canonical CFP name for files and generated platform commands.
  return "cfp" if str(comm_type).lower() == "cnp" else str(comm_type)


def _replace_jason_belief(text, belief, value, filename):
  # Replace exactly one numbered belief so malformed templates fail explicitly.
  pattern = rf"(?m)^{re.escape(belief)}\(\d+\)\."
  updated, count = re.subn(pattern, f"{belief}({value}).", text, count=1)
  if count != 1:
    raise ValueError("Expected exactly one {} belief in {}".format(belief, filename))
  return updated


def _write_jason_project(
  output_dir,
  numOfContainers,
  numOfAgents,
  repeats,
  messageSize,
  commType,
  groupsize,
  seed,
  period="100",
):
  commType = normalize_comm_type(commType)
  seed = int(seed)
  if commType not in ("inform", "query", "cfp"):
    raise ValueError("Unsupported Jason communication type: {}".format(commType))
  if numOfContainers <= 0 or numOfAgents <= 0:
    raise ValueError("Jason requires at least one container and one agent")

  source_dir = Path(__file__).resolve().parent.parent / "src" / "jason"
  project_dir = Path(output_dir) / "jason"
  project_dir.mkdir(parents=True, exist_ok=True)

  # Copy the complete Jason project before applying benchmark-specific substitutions.
  project_files = (
    "build.gradle",
    "settings.gradle",
    "logging.properties",
    "benchmark_inform.mas2j",
    "benchmark_query.mas2j",
    "benchmark_cfp.mas2j",
    "init.asl",
    "inform.asl",
    "query.asl",
    "cfp.asl",
  )
  for filename in project_files:
    shutil.copy2(source_dir / filename, project_dir / filename)

  library_dir = project_dir / "myLib"
  library_dir.mkdir(exist_ok=True)
  for filename in ("uuid.java", "seed_random.java", "shuffle.java"):
    shutil.copy2(source_dir / "myLib" / filename, library_dir / filename)
  if commType == "inform":
    shutil.copy2(
      source_dir / "myLib" / "random_payload.java",
      library_dir / "random_payload.java",
    )
  shutil.copy2(source_dir / "myLib" / "timestamp.java", library_dir / "timestamp.java")

  # Rewrite init startup so the coordinator waits for workers in other containers.
  init_path = project_dir / "init.asl"
  init_text = init_path.read_text(encoding="utf-8")

  agent_source = "{}.asl".format(commType)
  agent_path = project_dir / agent_source
  agent_text = agent_path.read_text(encoding="utf-8")
  agent_text = _replace_jason_belief(agent_text, "repetitions_left", repeats, agent_path.name)
  agent_text = _replace_jason_belief(agent_text, "content_size", messageSize, agent_path.name)
  agent_text = _replace_jason_belief(agent_text, "seed", seed, agent_path.name)
  agent_text = _replace_jason_belief(agent_text, "period_ms", period, agent_path.name)
  if commType == "cfp":
    agent_text = _replace_jason_belief(agent_text, "groupsize", groupsize, agent_path.name)

  agent_names = ["agent{}".format(agent_id) for agent_id in range(numOfAgents)]
  agent_list = "[" + ", ".join(agent_names) + "]"
  docker_start_plan = """+!start <-
    ?agents_expected(Expected);
    !wait_for_agents(Expected).

+!wait_for_agents(Expected) <-
    .count(ready(_), Ready);
    if (Ready < Expected) {
        .wait(100);
        !wait_for_agents(Expected);
    } else {
        ?benchmark_agents(All);
        .my_name(Me);
        .findall(A, (.member(A,All) & A \\== Me), Targets);
        !send_starts(Targets);
        !stop_me
    }.

+ready[source(A)] <-
    +ready(A)."""

  init_path = project_dir / "init.asl"
  init_text = init_path.read_text(encoding="utf-8")
  start_marker = "+!start <-"
  next_plan_marker = "\n\n+!send_starts([])"
  if init_text.count(start_marker) != 1 or init_text.count(next_plan_marker) != 1:
    raise ValueError("Expected exactly one start plan in init.asl")
  # Replace the full startup plan so explanatory comments do not affect generation.
  start_offset = init_text.index(start_marker)
  next_plan_offset = init_text.index(next_plan_marker, start_offset)
  init_text = (
    init_text[:start_offset]
    + docker_start_plan
    + init_text[next_plan_offset:]
  )
  init_text = "agents_expected({}).\nbenchmark_agents({}).\n\n".format(numOfAgents, agent_list) + init_text
  init_path.write_text(init_text, encoding="utf-8")

  # Use the generated roster and readiness signal for distributed discovery.
  for filename in ("inform.asl", "query.asl", "cfp.asl"):
    path = project_dir / filename
    text = agent_text if filename == agent_source else path.read_text(encoding="utf-8")
    if filename != agent_source:
      text = _replace_jason_belief(text, "seed", seed, path.name)
    if text.count(".all_names(All);") != 1:
      raise ValueError("Expected exactly one .all_names(All) call in {}".format(filename))
    text = text.replace(".all_names(All);", "?benchmark_agents(All);", 1)
    if text.count("!log_init(initializing);") != 1:
      raise ValueError("Expected exactly one initializing log plan in {}".format(filename))
    text = text.replace(
      "!log_init(initializing);",
      "!log_init(initializing);\n    .send(init, signal, ready);",
      1,
    )
    text = "benchmark_agents({}).\n\n".format(agent_list) + text
    path.write_text(text, encoding="utf-8")

  mas_lines = [
    "MAS benchmark {",
    "    infrastructure: Jade",
    "",
    "    agents:",
    '        init init.asl at "mas0";',
  ]
  # Distribute agents across the available containers by stable index ranges.
  for agent_id in range(numOfAgents):
    container_id = min(agent_id * numOfContainers // numOfAgents, numOfContainers - 1)
    mas_lines.append(
      '        agent{} {} at "mas{}";'.format(agent_id, agent_source, container_id)
    )
  mas_lines.append("}")
  (project_dir / "benchmark.mas2j").write_text("\n".join(mas_lines) + "\n", encoding="utf-8")


def gen_compose(xmpp, numOfContainers, numOfAgents, repeats, messageSize, commType, groupsize, memsize="128MB", cpus="1", period="100", seed="213742189290"):
  """
  Generate a Docker Compose configuration file for multi-agent system (MAS) benchmark.
    This function creates a Docker Compose YAML configuration that sets up a distributed
    multi-agent system with the selected transport/platform and multiple MAS containers.
    Args:
      xmpp (str): Platform type, including "uagents" or "uagents-agentverse".
      numOfContainers (int): Number of MAS containers to generate in the composition.
      numOfAgents (int): Total number of agents to distribute across containers.
      repeats (int): Number of times to repeat the benchmark/test.
      messageSize (int or str): Size of messages for communication between agents.
      commType (str): Type of communication protocol to use.
      groupsize (int or str): Size of agent groups for communication.
      memsize (str, optional): Memory limit per container. Defaults to "128MB".
      cpus (str, optional): CPU limit per container. Defaults to "1".
      period (str, optional): Period for the ticker behavior. Defaults to "100".
      seed (str, optional): Random seed for reproducible benchmark execution.
    Returns:
      str: A complete Docker Compose YAML configuration as a string, including:
        - Platform or transport service configuration
        - Multiple MAS agent containers with distributed agent ranges
        - Network configuration (if using Prosody)
        - Resource limits for each container
    Example:
      >>> compose_config = gen_compose("prosody", 3, 30, 5, 1024, "tcp", 5, "256MB", "0.5", "200")
      >>> # Returns YAML string with 3 containers, 10 agents each

  """  
  xmpp = normalize_platform(xmpp)
  commType = normalize_comm_type(commType)
  seed = int(seed)
  if numOfContainers <= 0 or numOfAgents <= 0:
    raise ValueError("At least one container and one agent are required")
  if xmpp in ("uagents", "uagents-agentverse") and numOfAgents < 2:
    raise ValueError("uAgents requires at least two agents")
  if xmpp in ("uagents", "uagents-agentverse") and numOfAgents < numOfContainers:
    raise ValueError("uAgents requires at least one agent per container")
  if xmpp in ("uagents", "uagents-agentverse") and commType not in ("inform", "query", "cfp"):
    raise ValueError("Unsupported uAgents workload: {}".format(commType))
  rv = ""
  if numOfContainers > numOfAgents:
    raise ValueError("More containers than agents")
  agentsPerContainers = numOfAgents // numOfContainers

  header_tigase = """services:

    serverhello:
      image: tigase/tigase-xmpp-server:8.1.2
      ulimits:
        nofile:
          soft: 65536
          hard: 65536
      ports:
        - "8480:8080"
        - "5422:5222"
      environment:
        - DB_ROOT_USER=admin
        - DB_ROOT_PASS=${TIGASE_DB_PASSWORD:?Generate_test_environment_first}
        - ADMIN_JID=admin@serverhello
        - ADMIN_PASSWORD=${TIGASE_ADMIN_PASSWORD:?Generate_test_environment_first}
      volumes:
        - ./tigase/config/tigase.conf:/home/tigase/tigase-server/etc/tigase.conf
        - ./tigase/config/config.tdsl:/home/tigase/tigase-server/etc/config.tdsl
      healthcheck:
        test: ["CMD", "curl", "-f", "http://127.0.0.1:8080/rest/health"]
        interval: 15s
        timeout: 5s
        retries: 5
  """

  header_prosody = """services:

    serverhello:
      image: prosody/prosody:latest
      hostname: serverhello
      ulimits:
        nofile:
          soft: 65536
          hard: 65536
      environment:
        PROSODY_VIRTUAL_HOSTS: "serverhello"
      volumes:
        - ./prosody/conf/prosody.cfg.lua:/prosody/conf.d/prosody.cfg.lua
        - ./prosody/conf/prosody.cfg.lua:/etc/prosody/prosody.cfg.lua
        - ./prosody/certs:/etc/prosody/certs
  """

  header_jade = """services:
    serverhello: 
      image: jadeserver:latest
      ports:
        - "1099:1099"
        - "7778:7778"
      container_name: serverhello
      hostname: serverhello
      build:
        context: .
        dockerfile: Dockerfile
      command: java -cp /app/jade.jar:. jade.Boot -local-host  serverhello -port 1099  
      deploy:
        resources:
          limits:
            memory: 128MB
"""

  header_jason = """services:
    serverhello:
      image: jadeserver:latest
      ports:
        - "1099:1099"
        - "7778:7778"
      container_name: serverhello
      hostname: serverhello
      build:
        context: .
        dockerfile: Dockerfile.jade
      command: java -cp /app/jade.jar:. jade.Boot -local-host serverhello -port 1099
      # Port 1099 (0x044B) check via /proc avoids opening a probe connection to JICP.
      healthcheck:
        test: ["CMD-SHELL", "grep -q ':044B .* 0A ' /proc/net/tcp /proc/net/tcp6"]
        interval: 2s
        timeout: 2s
        retries: 30
      deploy:
        resources:
          limits:
            memory: 128MB
"""

  header_uagents = """services:
"""

  if (xmpp == "prosody"):  rv += header_prosody
  elif (xmpp == "tigase"): rv += header_tigase
  elif (xmpp == "jade"):   rv += header_jade
  elif (xmpp == "jason"):  rv += header_jason
  elif (xmpp in ("uagents", "uagents-agentverse")): rv += header_uagents
  else:
    raise ValueError("Unsupported platform type: {}".format(xmpp))

  if (xmpp == "prosody" or xmpp == "tigase"):
    # Build the shared MAS image once; later services reuse the resulting local tag.
    for i in range(numOfContainers):
        build_config = """      build:
        context: .
""" if i == 0 else ""
        rv += """
    mas{}:
      image: ${{COMPOSE_PROJECT_NAME}}-mas:latest
      pull_policy: never
{}      hostname: mas{}
      volumes:
        - ./ready:/tmp/mas-ready
      environment:
        MAS_READY_DIR: /tmp/mas-ready
        SPADE_AGENT_PASSWORD: ${{SPADE_AGENT_PASSWORD:?Generate_test_environment_first}}
      ulimits:
        nofile:
          soft: 65536
          hard: 65536
      command: python -u main.py -f {} -t {} -n {} -r {} -x {} -i {} -c {} -g {} --period {} --seed {}{}
      deploy:
        resources:
          limits:
            memory: {}
            cpus: {}
      depends_on:
      - serverhello
    """.format(i, build_config, i, i * numOfAgents // numOfContainers, (i+1) * numOfAgents // numOfContainers - 1, numOfAgents, repeats, messageSize, "1" if i == numOfContainers - 1 else "0", commType, groupsize, period, seed, " --insecure-tls" if xmpp == "tigase" else "", memsize, cpus)

  if (xmpp == "jade"):
    for i in range(numOfContainers):
        rv += """
    mas{}:
        image: jademas:latest
        build:
          context: .
          dockerfile: Dockerfile
        container_name: mas{}
        hostname: mas{}
        command: >
          sh -c '
            until nc -z serverhello 1099; do
              echo "Waiting for serverhello TCP 1099...";
              sleep 1;
            done
            exec java -cp /app/jade.jar:. Main -f {} -t {} -n {} -r {} -x {} -i {} -c {} -g {} -p {} --seed {} --container-name mas{}
          '
        deploy:
          resources:
            limits:
              memory: {}
              cpus: {}
    """.format(i, i, i, i * numOfAgents // numOfContainers, (i+1) * numOfAgents // numOfContainers - 1, numOfAgents, repeats, messageSize, "1" if i == numOfContainers - 1 else "0", commType, groupsize, period, seed, i, memsize, cpus)
 
  if (xmpp == "jason"):
    for i in range(numOfContainers):
        build_config = """      build:
        context: .
        dockerfile: Dockerfile.jason
""" if i == 0 else ""
        rv += """
    mas{}:
      image: jasonmas:latest
{}      container_name: mas{}
      hostname: mas{}
      command:
        - /app/benchmark.mas2j
        - -container
        - -host
        - serverhello
        - -port
        - "1099"
        - -container-name
        - mas{}
      depends_on:
        serverhello:
          condition: service_healthy
      deploy:
        resources:
          limits:
            memory: {}
            cpus: {}
    """.format(i, build_config, i, i, i, memsize, cpus)

  if (xmpp in ("uagents", "uagents-agentverse")):
    # AgentVerse uses the same workload with remote transport and explicit credentials.
    uagents_transport = "agentverse" if xmpp == "uagents-agentverse" else "local"
    for i in range(numOfContainers):
        rv += """
    mas{}:
      image: uagentsmas:latest
      build:
        context: .
        dockerfile: Dockerfile.uagents
      container_name: mas{}
      hostname: mas{}
      command:
        - python
        - -u
        - main.py
        - --agent-count
        - "{}"
        - --container-count
        - "{}"
        - --container-index
        - "{}"
        - --workload
        - {}
        - --transport
        - {}
        - --repeats
        - "{}"
        - --message-size
        - "{}"
        - --group-size
        - "{}"
        - --period-ms
        - "{}"
        - --seed
        - "{}"
      {}
      deploy:
        resources:
          limits:
            memory: {}
            cpus: {}
    """.format(
            i,
            i,
            i,
            numOfAgents,
            numOfContainers,
            i,
            commType,
            uagents_transport,
            repeats,
            messageSize,
            groupsize,
            period,
            seed,
            (
                'environment:\n        AGENTVERSE_API_TOKEN: "${AGENTVERSE_API_TOKEN:?Set AGENTVERSE_API_TOKEN}"\n        AGENTVERSE_TEAM: "${AGENTVERSE_TEAM:-}"'
                if xmpp == "uagents-agentverse"
                else ""
            ),
            memsize,
            cpus,
        )

  return rv

def compose_tofile(dcname, x, nc, na, repeats, ms, ct, gs, memsize, cpus, period, seed="213742189290"):
  """
  Generate a Docker Compose configuration file with specified parameters.

  This function generates Docker Compose content based on the provided configuration
  parameters and writes it to a file with a descriptive filename.

  Args:
    dcname (str): Name of the Docker Compose configuration.
    x (str): Platform identifier.
    nc (int): Number of containers.
    na (int): Number of agents.
    repeats (int): Number of repetitions.
    ms (int): Message size.
    ct (str): Communication type ["cfp", "inform", "query"].
    gs (str): group size - only for "cfp" communication type.
    memsize (str): Memory size allocation.
    cpus (str): CPU allocation.
    period (str): Period for the ticker behavior.

  Returns:
    None

  Side Effects:
    Creates and writes to a file named: docker-compose-{nc}c-{na}a-{ms}ms-{ct}-{gs}g-{x}-{memsize}-{cpus}-p{period}.yml
    The file contains the generated Docker Compose configuration content.

  Raises:
    IOError: If the file cannot be written to the filesystem.
  """
  x = normalize_platform(x)
  ct = normalize_comm_type(ct)
  compose_content = gen_compose(x, nc, na, repeats, ms, ct, gs, memsize, cpus, period, seed)
  if x == "jason":
    # Jason containers also need a generated project matching their composed topology.
    _write_jason_project(
      Path(dcname).resolve().parent, nc, na, repeats, ms, ct, gs, seed, period
    )
  with open(dcname, "w") as f:
      f.write(compose_content)


if __name__ == "__main__":
  if len(sys.argv) not in (12, 13):
    print("Usage: python gen_compose.py <dcname> <platform> <num_containers> <num_agents> <repeats> <message_size> <comm_type> <group_size> <memsize> <cpus> <period> [seed]")
    sys.exit(1)

  compose_tofile(
    sys.argv[1],           # dcname
    sys.argv[2],           # xmpp
    int(sys.argv[3]),      # num_containers
    int(sys.argv[4]),      # num_agents
    int(sys.argv[5]),      # repeats
    int(sys.argv[6]),      # message_size
    sys.argv[7],           # comm_type
    sys.argv[8],           # group_size
    sys.argv[9],           # memsize
    sys.argv[10],          # cpus
    sys.argv[11],          # period
    sys.argv[12] if len(sys.argv) == 13 else "213742189290"
  )
  print(f"Docker Compose file generated successfully!")
