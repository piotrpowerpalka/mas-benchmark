# MAS-Benchmark: Containerized Evaluation Framework for Multi-Agent Platforms

[![Release](https://img.shields.io/github/v/release/piotrpowerpalka/mas-benchmark?display_name=tag)](https://github.com/piotrpowerpalka/mas-benchmark/releases)
[![License](https://img.shields.io/github/license/piotrpowerpalka/mas-benchmark)](LICENSE)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25292359-blue)](https://doi.org/10.5281/zenodo.25292359)

![Python](https://img.shields.io/badge/Python-analysis%20%26%20workloads-3776AB?logo=python&logoColor=white)
![Java](https://img.shields.io/badge/Java-agent%20platforms-ED8B00?logo=openjdk&logoColor=white)
![Bash](https://img.shields.io/badge/Bash-experiment%20runner-4EAA25?logo=gnubash&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-containerized%20experiments-2496ED?logo=docker&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker%20Compose-multi--container%20deployments-2496ED?logo=docker&logoColor=white)
![Gradle](https://img.shields.io/badge/Gradle-Java%20builds-02303A?logo=gradle&logoColor=white)
![YAML](https://img.shields.io/badge/YAML-configuration%20%26%20logs-CB171E?logo=yaml&logoColor=white)

<img width="1672" height="941" alt="Infografika MAS-BENCHMARK_ platforma testowa" src="https://github.com/user-attachments/assets/3b6b7dba-5ef4-43a0-8555-d1f244fed84d" />

MAS-BENCHMARK, an open-source, Docker-based benchmarking framework designed around comparability, usability, reproducibility, validity, and extensibility

**Technology stack:** Python powers workload and analysis scripts; Java is used by the agent platforms; Bash runs experiments; Docker Compose coordinates containers; Gradle builds Java components; YAML stores configuration and logs. Evaluated platforms include JADE, SPADE, Jason, and uAgents, with Prosody or Tigase as XMPP services and optional Agentverse Mailboxes for uAgents.

This project operationalizes three representative interaction patterns - **Inform**, **Query**, and **Contract Net Protocol (CNP)** - and evaluates platforms using a common set of communication, lifecycle, and resource-efficiency metrics. The framework is designed to improve **reproducibility**, **comparability**, and **extensibility** of experimental studies on multi-agent systems.

---

## Overview

Quantitative comparison of multi-agent platforms is often difficult because published experiments differ in workload design, infrastructure, measurement procedures, and runtime configuration. The framework described in the accompanying paper addresses this gap by combining:

- **explicit protocol-driven workloads**,
- **Docker-based execution environments**,
- **unified metric definitions**, and
- **scripted post-processing of experiment logs**.

The framework is demonstrated on a comparative study of:

- **JADE**
- **SPADE + Prosody**
- **SPADE + Tigase**
- **Jason on JADE infrastructure**
- **uAgents**

---

## Goals

The framework is built around five design goals:

- **Comparability** - platforms are evaluated using shared workloads, measurement points, and reporting formats.
- **Practical usability** - experiments are executed through a unified runner workflow.
- **Reproducibility** - experiments are defined through containerized deployment and explicit parameterization.
- **Measurement validity** - repeated interactions, standardized logging, and consistent post-processing support systematic evaluation.
- **Extensibility** - new platforms, transports, and metrics can be added with limited changes.


---

## Evaluated Workloads

The benchmark suite currently includes three FIPA-inspired workloads:

### 1. Inform
A one-way notification pattern stressing message dispatch, delivery latency, and sustained communication throughput.

### 2. Query
A request-response interaction pattern used to assess conversational overhead, end-to-end responsiveness, and round-trip behavior.

### 3. Contract Net Protocol (CNP)
A coordination- and negotiation-oriented workload that stresses multi-party interactions, message fan-out, and selection logic.

Together, these workloads cover a meaningful subset of communication patterns commonly encountered in multi-agent systems.

---

## Metrics

The framework defines a common metric set in three groups.

### Communication metrics
- Mean latency
- Jitter
- Mean throughput (messages/s)
- Mean throughput (bytes/s)
- Mean round-trip time (RTT) for Query workloads

### Agent and platform lifecycle metrics
- Platform readiness time
- Mean agent creation time

### Resource-efficiency metrics
- CPU utilization (p95)
- Peak memory consumption
- Estimated per-agent memory consumption

The framework derives these values from two main sources:

- **platform/application logs** generated during initialization and communication phases,
- **container resource logs** collected from Docker runtime statistics.

---

## Conceptual Architecture

At a high level, the framework consists of the following components:

- **Experiment runner** - orchestrates the full benchmark workflow.
- **Experiment generator** - prepares experiment-specific artifacts and configuration files.
- **Docker configuration generator** - creates the containerized deployment setup.
- **Data collector** - gathers application logs and Docker resource measurements.
- **Logs analyzer** - parses raw logs and computes quantitative metrics.

The experiment model is parameterized by:

- platform under test,
- transport/backend configuration,
- workload type,
- number of agents,
- number of containers/machines,
- number of repetitions,
- message size,
- CNP group size.

---

## Reproducibility

The framework is intended to support artifact-oriented experimentation by packaging execution environments, communication services, and measurement tooling into Docker-based deployments.

To make the repository fully reproducible in practice, the following artifacts should be version-controlled together:

- container build files,
- deployment descriptors,
- workload source code,
- experiment configuration files,
- runner scripts,
- log parsers,
- metric calculation scripts,
- raw or sample output datasets,
- documentation of the execution environment.

---


## Getting Started

### Python virtual environment

To keep the benchmark scripts and analysis tools reproducible, the project now includes a local virtual environment configuration.

1. Create the environment:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

3. Use the helper script:

```bash
bash scripts/setup-venv.sh
```

This keeps all Python-based workloads and analysis scripts isolated from the global interpreter and makes the environment easy to recreate on any machine.

### Prerequisites

- Docker
- Docker Compose or another compatible container orchestration tool
- Python (for analysis scripts)
- Local virtual environment configured via `.venv`

### Local test credentials and certificates

The SPADE runners generate per-experiment passwords and TLS material in the
ignored experiment directory before starting Docker Compose. The Prosody
certificate is signed by a short-lived local test CA; the client image trusts
that CA and verifies the server certificate. The private key and generated
Tigase config are excluded from the Docker build context. These credentials and
certificates are for isolated benchmark runs only; do not commit or publish the
generated experiment directory.

To prepare the checked-in Prosody sample directory for a manual run, execute
`python scripts/prepare_test_environment.py logs/test prosody` from the
repository root before starting its Compose file.

Tigase's bundled test certificate is not provisioned by this setup, so its
SPADE clients explicitly use `--insecure-tls`. Prefer Prosody when certificate
verification is required.

### Automated tests

After installing the project dependencies, run the automated test suite with:

```bash
python -m unittest discover -s tests -v
```

The suite checks Compose generation and parser/report behavior using small
synthetic logs. GitHub Actions runs it on pushes and pull requests.

### Typical workflow

The experiment runner is a Bash script. Run it from a Bash-compatible terminal. If you use WSL, create and activate the virtual environment inside WSL; a Windows `.venv` cannot be used by Linux Python.

The runner now resolves the repository root explicitly and passes absolute paths into the Python post-processing scripts. This avoids the `../../scripts` path breakage that happened when Bash was launched from PowerShell or from a nested logs directory.

1. Prepare an experiment configuration.
2. Generate the containerized deployment.
3. Start the benchmark environment.
4. Execute the workload.
5. Collect platform logs and Docker statistics.
6. Run the analysis scripts.
7. Export processed metrics and plots/tables.

Jason experiments can be started with the same runner, using `jason` as the
platform argument. Jason uses the JADE main container for distributed
communication:

```bash
bash scripts/run-exp.sh 2 jason inform 10 10 1024 false 3 100
```
The optional tenth argument sets the random seed; it defaults to
`213742189290` and is included in the experiment directory and log filenames:

```bash
bash scripts/run-exp.sh 2 jason inform 10 10 1024 false 3 100 42
```

For SPADE experiments, `spade-prosody` and `spade-tigase` are aliases for
`prosody` and `tigase`, respectively. Aliases are normalized in generated
paths and configuration files:

```bash
bash scripts/run-exp.sh 2 spade-prosody inform 10 10 1024 false 3 100 42
bash scripts/run-exp.sh 2 spade-tigase inform 10 10 1024 false 3 100 42
```

The workload argument accepts `CNP` (case-insensitive) as an alias for `cfp`;
generated paths and platform commands use the canonical `cfp` name:

```bash
bash scripts/run-exp.sh 2 jason CNP 10 10 1024 false 3 100 42
```

uAgents experiments use the same runner. The Docker image pins `uagents` to
version `0.26.1` on Python 3.11. Each MAS container runs a Bureau and uses a
static in-network resolver, so the benchmark does not depend on external
Almanac registration or agent-status services:

```bash
bash scripts/run-exp.sh 2 uagents query 10 10 1024 false 3 100 42
```

uAgents requires at least one agent per container. Agents in the same Bureau
use uAgents' local dispatcher; messages between containers use its HTTP
`/submit` endpoint. The workload implementations are separated into
`InformAgent`, `QueryAgent`, and `CfpAgent`, sharing common message and startup
handling. Thus the transport path depends on container placement.

The `uagents-agentverse` platform uses Agentverse Mailboxes for message
delivery. It requires an Agentverse API token in `AGENTVERSE_API_TOKEN`; the
optional `AGENTVERSE_TEAM` selects a team. The runner registers each seeded
agent as a mailbox agent at startup. Set the token in the environment rather
than saving it in the repository:

```bash
export AGENTVERSE_API_TOKEN="<your-agentverse-api-token>"
# Optional:
export AGENTVERSE_TEAM="<your-agentverse-team>"
bash scripts/run-exp.sh 10 uagents-agentverse query 10 10 1024 false 3 100 42
```

Messages between agents in different containers use Agentverse Mailboxes;
messages within the same Bureau still use uAgents' local dispatcher. Use one
agent per container if every benchmark message must traverse Agentverse. The
default `uagents` platform remains unchanged and uses its static in-network
resolver. See the [Agent Mailbox guide](https://uagents.fetch.ai/docs/agentverse/mailbox)
for details. Use different seeds for concurrently running experiments so
their Agentverse identities do not overlap.

### Example placeholder commands

```bash
# 1. Run experiment
 bash scripts/run-exp.sh <no-of-containers> <platform> <workload> <no-of-agents> <repeats> <message-size> <rebuild-docker> <group-size> <period-ms> <seed>

# 2. Analyze results
cd logs/logs_<platform>-c<containers>-n<agents>-r<repeats>-ms<size>-<workload>-g<group-size>-m1GB-cpu1-p<period>-seed<seed>/
cat stats_logs_docker-compose-<platform>-c<containers>-n<agents>-r<repeats>-ms<size>-<workload>-g<group-size>-m1GB-cpu1-p<period>-seed<seed>.yaml.log.txt
cat benchmark_results.csv

# 3. Analyze a group of experiment directories together
python3 ../../scripts/process_res_group.py ../logs_<platform>-c1-* ../logs_<platform>-c2-*

```

`process_res.py` accepts one log or multiple log paths. `process_res_group.py`
recursively finds `logs_docker-compose-*.yaml.log` in each supplied directory
(wildcard patterns are supported). Each input log is treated as one independent
run; retain separate log files for repeated runs of the same configuration.
The per-run report includes message and conversation latency in microseconds
and the current Git commit. A separate `benchmark_results.csv` contains the
requested per-run columns; its `where` value is the parent experiment-directory
name. Memory values are calculated across the run's available MAS and XMPP
Docker-stat logs: max is the maximum observed value and average is the pooled
sample mean. The CPU threshold is their pooled 95th percentile.
Message and conversation latency histograms show observation counts and mark
the median and 95th percentile; runs without successful observations get an
explicit empty histogram.
The `Shapiro-Wilk` CSV column contains the W statistic (blank when the test
cannot be computed).
For a single log the CSV is written beside that log; group analysis writes it
to the common parent directory of the input logs.
`process_res_group.py` recursively collects raw benchmark logs from the supplied
directories and wildcard patterns. In `comparison_stats.txt`, runs with the
same configuration but different seeds are aggregated as independent
replicates. For every available numeric metric, the report includes the mean,
median, sample standard deviation, and 95% Student-t confidence interval for
the mean across runs. Metrics include message and conversation latency
statistics, initialization and simulation duration, throughput, message and
conversation loss/counts, memory, and CPU.

---
## Limitations

The framework and evaluation scope have several limitations:

- the implemented platforms are JADE, SPADE, Jason, and uAgents; the SPADE variants use Prosody or Tigase, while Jason uses JADE infrastructure,
- uAgents uses its local dispatcher for agents in one Bureau and HTTP between containers, so results depend on placement,
- additional dimensions such as fault tolerance, long-running endurance, discovery-service performance, and migration-related metrics are outside the present scope.

---

## Future Work

Planned or recommended directions for further development include:

- adding more multi-agent platforms,
- extending the workload suite,
- including more failure-oriented and long-duration scenarios,
- expanding the metric set,
- improving the standardization of reproducible benchmarking artifacts.

## Recent project updates

- 2026-12-15: added case-insensitive experiment aliases `CNP` → `cfp`, `spade-prosody` → `prosody`, and `spade-tigase` → `tigase`; the aliases are normalized before generating result paths and platform configuration.
- 2026-12-15: added concise English documentation comments across all platform implementations and helper scripts, and made Jason project generation resilient to comments inside the startup plan.
- 2026-12-15: simplified the README by removing duplicated low-level statistical-method and timestamp-precision details while retaining the experiment and analysis workflow.
- 2026-12-14: excluded aggregated experiment output and Jadex/Jason Gradle metadata from version control.
- 2026-12-11: extended failed-run recovery to clean stale Docker containers, images, caches, and anonymous volumes before rerunning an experiment.
- 2026-12-10: improved experiment resource monitoring with per-service memory/CPU samplers, monitor cleanup, Compose failure detection, and validation of collected samples.
- 2026-12-09: updated batch execution to remove stale Docker state before a fresh seed batch.
- 2026-12-08: aligned SPADE completion, logging, and result processing across Inform, Query, and CNP workloads; added run-readiness and protocol-analysis fixes.
- 2026-12-07: stabilized Prosody Compose generation and experiment monitoring by using Compose service IDs, avoiding conflicting container names, and handling failed or long-running setups more safely.
- 2026-12-05: added RTT-oriented post-processing for MAS run archives and a guarded patch helper for timestamp and FIPA performative compatibility.
- 2026-11-24: changed Jason Compose generation to build and reuse one shared Jason image across agent containers.
- 2026-11-23: added `scripts/check-and-rerun.sh` for incomplete-run recovery and `scripts/analyze_mas_runs.py` for aggregating run directories and ZIP archives by configuration.
- 2026-11-20: added Agentverse Mailbox transport for uAgents, retained local in-process/HTTP transport, and documented token and team configuration.
- 2026-11-20: split uAgents workloads into shared benchmark behavior plus dedicated Inform, Query, and Cfp agent classes, with startup coordination across containers.
- 2026-11-20: expanded grouped analysis with seed-level aggregation, confidence intervals, platform significance tests, scalability efficiency, guarded OLS diagnostics, and improved batch seed-file parsing.
- 2026-11-19: added the Dockerized uAgents platform with seeded identities, readiness barriers, and benchmark-compatible logs for Inform, Query, and CNP.
- 2026-11-19: aligned Jason workload IDs, periodic messaging, run matching, and reports; propagated experiment seeds into names and configurations and exported latency metrics at microsecond precision.
- 2026-11-18: added Docker-based Jason experiments on JADE infrastructure, distributed startup coordination, configurable SPADE periods, and protocol-aware log analysis.
- 2026-11-18: made JADE periods configurable, added deterministic seeded selection, included periods in artifact names, and paired send/receive records independent of log order.
- 2026-11-17: added reproducible local environment setup (`.venv`, `requirements.txt`, and `scripts/setup-venv.sh`) and documented Bash/WSL usage.
- 2026-11-17: made benchmark runners resolve repository paths reliably, aligned monitor cleanup and post-processing paths, and introduced Jadex/Jason implementation work.

## License

**Apache-2.0**

