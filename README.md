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

<img width="1672" height="941" alt="MAS-Benchmark framework overview" src="https://github.com/user-attachments/assets/3b6b7dba-5ef4-43a0-8555-d1f244fed84d" />

MAS-BENCHMARK is an open-source, Docker-based framework for systematically evaluating the performance of multi-agent platforms. It addresses differences in workload design, infrastructure, measurement procedures, and runtime configuration by combining protocol-driven workloads, containerized execution, standardized logging, and automated analysis.

The framework supports three FIPA-inspired workloads (**Inform**, **Query**, and **Contract Net Protocol**) and provides communication, lifecycle, and resource-efficiency metrics.

## Table of contents

- [Overview](#overview)
- [Supported platforms and workloads](#supported-platforms-and-workloads)
- [Architecture and experiment configuration](#architecture-and-experiment-configuration)
- [Getting started](#getting-started)
- [Running experiments](#running-experiments)
- [Adding a new platform](#adding-a-new-platform)
- [Analyzing results](#analyzing-results)
- [Measurement methodology](#measurement-methodology)
- [Reproducibility](#reproducibility)
- [Limitations and future work](#limitations-and-future-work)
- [Recent project updates](#recent-project-updates)
- [License](#license)

## Overview

### Design goals

- **Comparability** - platforms are evaluated using shared workloads, measurement points, and reporting formats.
- **Practical usability** - experiments are executed through a unified runner workflow.
- **Reproducibility** - experiments are defined through containerized deployment and explicit parameterization.
- **Measurement validity** - repeated interactions, standardized logging, and consistent post-processing support systematic evaluation.
- **Extensibility** - new platforms, transports, and metrics can be added with limited changes.

### Technology stack

- **Python** — workload implementations, analysis, and reporting.
- **Java** — Java-based agent platforms and workload implementations.
- **Bash** — experiment and batch execution.
- **Docker and Docker Compose** — containerized environments and multi-container deployments.
- **Gradle** — Java builds.
- **YAML** — deployment configuration and experiment logs.

## Supported platforms and workloads

### Supported platforms

| Platform / configuration | Communication infrastructure | Runner argument |
|---|---|---|
| JADE | JADE infrastructure | `jade` |
| SPADE + Prosody | XMPP (Prosody) | `prosody` / `spade-prosody` |
| SPADE + Tigase | XMPP (Tigase) | `tigase` / `spade-tigase` |
| Jason | JADE infrastructure | `jason` |
| uAgents | Local dispatcher / HTTP | `uagents` |
| uAgents with Agentverse | Local dispatcher / Agentverse Mailboxes | `uagents-agentverse` |

The optional Agentverse configuration requires external service access and is distinct from the default, self-contained uAgents configuration.

### Evaluated workloads

| Workload | Runner argument | Purpose |
|---|---|---|
| Inform | `inform` | One-way notification pattern stressing message dispatch, delivery latency, and sustained communication throughput. |
| Query | `query` | Request-response pattern used to assess conversational overhead, end-to-end responsiveness, and round-trip behavior. |
| Contract Net Protocol (CNP) | `cfp` / `CNP` | Coordination and negotiation workload stressing multi-party interactions, message fan-out, and selection logic. |

Together, these workloads cover a subset of communication patterns commonly encountered in multi-agent systems.

## Architecture and experiment configuration

### Framework components

The framework consists of the following components:

- **Experiment runner** - orchestrates the full benchmark workflow.
- **Experiment generator** - prepares experiment-specific artifacts and configuration files.
- **Docker configuration generator** - creates the containerized deployment setup.
- **Data collector** - gathers application logs and Docker resource measurements.
- **Logs analyzer** - parses raw logs and computes quantitative metrics.

### Experiment parameters

The experiment model is parameterized by:

- platform under test,
- transport/backend configuration,
- workload type,
- number of agents,
- number of agent containers,
- number of repetitions,
- message size,
- CNP group size,
- message generation period,
- random seed.

### Experiment workflow

1. Prepare an experiment configuration.
2. Generate the containerized deployment.
3. Start the benchmark environment.
4. Execute the workload.
5. Collect platform logs and Docker statistics.
6. Run the analysis scripts.
7. Export processed metrics and plots/tables.

## Getting started

### Prerequisites

- Docker and Docker Compose.
- Python 3 for the runner helpers and analysis scripts.
- A Bash-compatible terminal (e.g., Linux, macOS, or WSL).

### Python virtual environment

Create and activate a local virtual environment.

On Linux/macOS (or WSL):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Alternatively, use the helper script:

```bash
bash scripts/setup-venv.sh
```

When running experiments through WSL, create and activate the virtual environment within WSL; a Windows virtual environment cannot be used by Linux Python.

### Automated tests

After installing the project dependencies, run the automated test suite with:

```bash
python -m unittest discover -s tests -v
```

The suite checks Compose generation and parser/report behavior using small
synthetic logs. GitHub Actions runs it on pushes and pull requests.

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

## Running experiments

The experiment runner is implemented as a Bash script and resolves the repository root explicitly, passing absolute paths to Python post-processing scripts. Run it from a Bash-compatible terminal.

### Command syntax

```bash
bash scripts/run-exp.sh <no-of-containers> <platform> <workload> <no-of-agents> <repeats> <message-size> <rebuild-docker> <group-size> <period-ms> [seed]
```

The optional tenth argument sets the random seed (default: `213742189290`). The seed is included in experiment directory and log filenames.

SPADE, JADE, Jason, and uAgents derive each workload agent's random seed as
`experiment_seed * 1_000_003 + agent_index`. This gives nearby agents distinct
seeds and avoids the immediate overlap between adjacent experiment seeds and
agent indices caused by simple addition. Java uses signed 64-bit arithmetic for the derived seed and
`java.util.Random` uses 48 bits of state; Jason reads the experiment seed as a
floating-point number, so integers above `2^53` may lose precision. Random
generators differ between platforms, and asynchronous message ordering can
change the sequence of random draws. uAgents identity seeds and message UUIDs
are separate from the workload generator.

### Platform-specific examples

#### JADE

```bash
bash scripts/run-exp.sh 2 jade inform 10 10 1024 false 3 100 42
```

#### Jason

Jason experiments can be started with the same runner, using `jason` as the
platform argument. Jason uses the JADE main container for distributed
communication:

```bash
bash scripts/run-exp.sh 2 jason inform 10 10 1024 false 3 100
```

To set an explicit seed:

```bash
bash scripts/run-exp.sh 2 jason inform 10 10 1024 false 3 100 42
```

#### SPADE

For SPADE experiments, `spade-prosody` and `spade-tigase` are aliases for
`prosody` and `tigase`, respectively. Aliases are normalized in generated
paths and configuration files:

```bash
bash scripts/run-exp.sh 2 spade-prosody inform 10 10 1024 false 3 100 42
bash scripts/run-exp.sh 2 spade-tigase inform 10 10 1024 false 3 100 42
```

#### Contract Net Protocol alias

The workload argument accepts `CNP` (case-insensitive) as an alias for `cfp`;
generated paths and platform commands use the canonical `cfp` name:

```bash
bash scripts/run-exp.sh 2 jason CNP 10 10 1024 false 3 100 42
```

#### uAgents (local dispatcher and HTTP)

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

#### uAgents with Agentverse Mailboxes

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

## Adding a new platform

To integrate a new multi-agent platform into MAS-Benchmark, follow these steps:

1. **Implement the agents.** Create a platform-specific directory under `src/`, using [`src/uagents/`](src/uagents/) as a reference. Implement the Inform, Query, and Contract Net (`cfp`) workloads and support the common experiment parameters, including the random seed.
2. **Standardize logging.** Record initialization, message transmission, and reception events according to the [measurement conventions](#measurement-conventions). Use consistent message and conversation identifiers so that the parser can match corresponding send and receive events and reconstruct conversations. Preserve the expected timestamp format.
3. **Containerize the platform.** Add a Dockerfile under `dockers/` and define the platform-specific runtime and dependencies. Use [`dockers/Dockerfile.uagents`](dockers/Dockerfile.uagents) as an example.
4. **Extend Compose generation.** Update [`scripts/gen_compose.py`](scripts/gen_compose.py) to recognize the platform identifier and generate its services, agent distribution, workload arguments, resource limits, and communication backend, if required.
5. **Integrate the experiment runner.** Update [`scripts/run-exp.sh`](scripts/run-exp.sh) to recognize the platform, copy its implementation and build files into the experiment directory, and monitor all relevant services. Adjust the readiness and monitoring logic if the platform does not use a `serverhello` service.
6. **Verify result processing.** Check that [`scripts/process_res.py`](scripts/process_res.py) and [`scripts/process_res_group.py`](scripts/process_res_group.py) recognize the platform and correctly parse logs, compute supported metrics, and aggregate independent runs. Update other analysis or batch utilities if platform-specific changes are required.
7. **Validate the integration.** Add automated Compose generation and log-parsing tests under `tests/`. Run the test suite and execute small-scale experiments for all three workloads, using both single-container and multi-container configurations. Check initialization, message matching, conversation completion, resource monitoring, and generated reports.
8. **Document and compare.** Add the platform identifier to the supported-platforms table and document its dependencies, invocation, transport configuration, and comparability limitations. Use the same workload parameters, resource limits, deployment configurations, and set of random seeds as for the other platforms.

An integration should preserve workload semantics and measurement conventions rather than require identical internal messaging or scheduling mechanisms across platforms.

## Analyzing results

### Experiment outputs

Each experiment is stored in a separate directory under `logs/`, whose name encodes the configuration and seed.

```text
logs/logs_<platform>-c<containers>-n<agents>-r<repeats>-ms<size>-<workload>-g<group-size>-m1GB-cpu1-p<period>-seed<seed>/
```

Inspect the generated report and CSV (replace the placeholders with actual configuration values):

```bash
cd logs/logs_<platform>-c<containers>-n<agents>-r<repeats>-ms<size>-<workload>-g<group-size>-m1GB-cpu1-p<period>-seed<seed>/
cat stats_logs_docker-compose-<platform>-c<containers>-n<agents>-r<repeats>-ms<size>-<workload>-g<group-size>-m1GB-cpu1-p<period>-seed<seed>.yaml.log.txt
cat benchmark_results.csv
```

### Per-run analysis

`process_res.py` accepts one or multiple log paths. The per-run report includes message and conversation latency in microseconds and the current Git commit.

The analysis generates:

- `benchmark_results.csv` — per-run metrics; the `where` column identifies the parent experiment directory. For a single log the CSV is written beside that log; group analysis writes it to the common parent directory of the input logs.
- Message and conversation latency histograms — observation counts, median and 95th percentile. Runs without successful observations receive an explicit empty histogram.
- The `Shapiro-Wilk` CSV column — the W statistic, blank when the test cannot be computed.

Resource metrics are calculated from the available container-stat logs. Their precise definitions and limitations are specified in the [measurement methodology](#measurement-methodology).

### Grouped analysis

From the repository root, for example:

```bash
python3 scripts/process_res_group.py logs/logs_prosody-c1-* logs/logs_prosody-c2-*
```

Replace `prosody` with the desired platform name. `process_res_group.py` recursively finds `logs_docker-compose-*.yaml.log` in the supplied directories and wildcard patterns. Each input log is treated as an independent run; retain separate log files for repeated runs of the same configuration.

In `comparison_stats.txt`, runs with the same configuration but different seeds are aggregated as independent replicates. For every available numeric metric, the report includes the mean, median, sample standard deviation, and 95% Student-t confidence interval for the mean across runs. Metrics include message and conversation latency statistics, initialization and simulation duration, throughput, message and conversation loss/counts, memory, and CPU.

See [run-level aggregation](#run-level-aggregation) for the calculation and statistical analysis conventions.

## Measurement methodology

### Measurement conventions

Let timestamps be expressed in seconds; numeric application timestamps are interpreted as epoch microseconds by the primary parser.

For each run, the communication log fields are:

```text
sender;receiver;performative;mid;cid;direction;timestamp
```

Let $\mathcal{S}$ contain unique keys $(sender,receiver,p,mid,cid)$ with an observed send event, and $\mathcal{V}\subseteq\mathcal{S}$ contain keys with both send ($S$) and receive ($R$) records and $t_R\geq t_S$.

Define:

$$
M_s=\lvert\mathcal{S}\rvert, \qquad
M=\lvert\mathcal{V}\rvert
$$

$$
\ell_i=10^3(t_{R,i}-t_{S,i}), \qquad i\in\mathcal{V}
$$

where $\ell_i$ is expressed in milliseconds (ms).

Performative labels are lowercased and underscores replaced by hyphens. The first occurrence of each direction per key is retained; subsequent duplicates, invalid agent identifiers, missing identifiers and invalid directions are discarded. Receive-only keys do not count as sends.

Let

$$
\Delta t=\max(t_S,t_R)-\min(t_S)
$$

over all retained message events, including unmatched events, provided that at least one send exists.

Initialization records have the form:

```text
init;state;agent;timestamp
```

Resource records have the form:

```text
timestamp;container;MemUsage;CPUPerc
```

Let:

- $B$ be the configured payload size in bytes.
- $N$ be the configured agent count.
- $C$ be the number of agent containers.
- $K_s$ be the count of observed initiated conversations.
- $K_c$ be the count of valid completed conversations.
- $K$ be the number of valid RTT pairs.

Quantiles $Q_q$ use linear interpolation at zero-based index $(n-1)q$ in sorted samples.

### Performance metrics

Operational definitions, units, source fields, and inclusion/exclusion rules of benchmark performance metrics are presented below.

#### Communication metrics

| Metric | Formula and unit | Log fields / configuration | Inclusion and exclusion rules |
|---|---|---|---|
| **Mean message latency** | $L=M^{-1}\sum_{i\in\mathcal{V}}\ell_i$; ms | Communication key, direction, timestamp; `latency [μs]` divided by $10^3$ | All matched workload message types; exclude missing or negative pairs; undefined if $M=0$. |
| **Latency distribution summaries** | $Q_q(\{\ell_i\})$; ms ($q=0.5,0.9,0.95,0.99$); $\sqrt{J}$; ms | Same as mean latency; message percentile and standard deviation fields | Same valid pairs as latency; percentiles and population SD undefined if $M=0$. Median is $Q_{0.5}$. |
| **Jitter** | $J=M^{-1}\sum_{i\in\mathcal{V}}(\ell_i-L)^2$; ms² | Same as mean latency; squared population `Stddev [μs]` after conversion to ms | Same as latency; $J=0$ for $M=1$; undefined for $M=0$. Not sample variance or successive-delay jitter. |
| **Message throughput** | $T=M/\Delta t$; msg/s | `Messages successful`, `Simulation time [s]` | All valid delivered messages; window first send to last send or receive. Undefined if $\Delta t\leq0$ or absent. |
| **Payload throughput** | $T_B=BT$; B/s; $T_b=8BT/10^6$; Mb/s | Message throughput; configured `message size` | Nominal payload only; excludes protocol headers, envelopes, retransmission and other network overhead; same validity as $T$. |
| **Mean RTT** | $\overline{R}=K^{-1}\sum_{j=1}^{K}10^3(t_{R,j}^{ans}-t_{S,j}^{req})$; ms | `cid`, endpoints, performative, direction, timestamp | Query: QUERY/QUERY-IF/QUERY-REF send to corresponding INFORM receive. Optional CFP: CFP to PROPOSE/REFUSE per recipient. Earliest events per endpoint pair; exclude missing/negative pairs. Undefined for $K=0$ or unsupported workload; article reports Query only. |
| **RTT response rate** | $100K/K_{req}$; % | Observed unique RTT request keys and valid RTT pairs, `rtt_requests`, `rtt_count` | Only Query/CFP when RTT parsing enabled; $K_{req}$ counts observed request keys; undefined if zero. RTT median and p95/p99 use $Q_{0.5},Q_{0.95},Q_{0.99}$ on the same valid RTT values. |
| **Observed sends, valid deliveries, lost messages** | $M_s$, $M$, $M_{lost}=M_s-M$; messages | Communication key, direction, timestamp; `Messages successful`, `Messages lost` | Count unique observed sends, not planned transmissions. Unmatched or negative-duration sends count as lost; receive-only keys excluded. |
| **Message-loss rate / reliability** | $100(M_s-M)/M_s$; $100M/M_s$; % | `Messages lost`, `Messages successful`, observed send count | Undefined if $M_s=0$; loss is relative to observed log evidence, not proof of network loss. Across runs pool counts, not percentages. |

#### Agent and platform lifecycle metrics

| Metric | Formula and unit | Log fields / configuration | Inclusion and exclusion rules |
|---|---|---|---|
| **Platform readiness time** | $t_{ready}=\max_j t_j-\min_j t_j$; s | Initialization `state`, `timestamp`; `Initialization time [s]` | Include all observed initializing/running timestamps. No initialization records: parser error. No check that all $N$ agents reached running; excludes unlogged startup. |
| **Amortized agent initialization time** | $10^3t_{ready}/N$; ms/agent | Readiness time; configured `agents` | Require $N>0$. Normalization of overall elapsed time, not measured individual agent creation time. |

#### Resource-efficiency metrics

| Metric | Formula and unit | Log fields / configuration | Inclusion and exclusion rules |
|---|---|---|---|
| **CPU utilization (p95)** | $Q_{0.95}(\{u_k\})$; % | Resource `CPUPerc`; `CPU in top 5% [threshold %]` | Pool numeric samples over all monitored MAS and available server containers; no time alignment, phase filtering or host-core normalization; no valid samples: undefined. |
| **Peak per-container memory** | $M_{peak}=\max_k m_k$; MiB [^1] | Used component of `MemUsage`; `Max memory [MiB]` | Maximum over individual container samples (MAS and available server); not concurrent total or sum of maxima; exclude unparseable samples; no samples: undefined. |
| **Mean per-container memory** | $\overline{m}=n_m^{-1}\sum_k m_k$; MiB [^1] | Same as peak; `Avg memory [MiB]` | Sample-weighted mean over pooled valid container observations, not time-weighted; no samples: undefined. |
| **Peak memory per agent (proxy)** [^2] | $M_{peak}/(N/C)$; MiB/agent | Peak memory; configured `agents`, `containers` | Proposed normalization for uniform agent placement, $N,C>0$; not a measured agent allocation or total stack memory. Historical plot formula unverified. |

#### Conversation and scalability metrics

| Metric | Formula and unit | Log fields / configuration | Inclusion and exclusion rules |
|---|---|---|---|
| **Conversation duration / completion** | $d_j=10^3(t^{end}_j-t^{start}_j)$; ms; $100K_c/K_s$; % | Communication keys grouped by `cid`; request, reply, decision events | Start: earliest request send. Inform: all requests delivered. Query: each delivered request has exactly one valid INFORM reply. CFP: exactly group-size requests, one PROPOSE/REFUSE each, one ACCEPT/REJECT per proposal and exactly one acceptance if proposals exist. End: latest required receive. Incomplete conversations excluded from durations, counted against observed starts. |
| **Conversation throughput** | $K_c/\Delta t$; conversations/s | Valid completed and initiated conversation counts, communication window | Same completion rules; positive communication window required. |
| **Throughput speedup / efficiency** | $S_C=\overline{T}_C/\overline{T}_1$; $E_C=100S_C/C$; dimensionless, % | Run-level message throughput, container count | Fixed platform and workload/configuration dimensions other than containers and seed. Require matching positive one-container baseline and valid throughput at $C$. |

[^1]: The current resource parser extracts the numeric prefix of used memory without converting Docker unit suffixes. The MiB label is valid only when all included samples are expressed in MiB; otherwise normalize the units and reprocess the affected runs before reporting values.

[^2]: The proposed proxy should only be reported after confirming the historical plotting formula and that the peak corresponds to an agent container; server-dominated peaks invalidate its per-agent interpretation.

### Run-level aggregation

#### Descriptive statistics

For a metric with $n$ finite, available run-level values $x_r$, the reported mean is:

$$
\bar{x}=\frac{1}{n}\sum_r x_r
$$

For $n\geq2$, the sample standard deviation is:

$$
s_x=\sqrt{\frac{\sum_r(x_r-\bar{x})^2}{n-1}}
$$

The two-sided 95% confidence interval is:

$$
\bar{x}\pm t_{0.975,n-1}\frac{s_x}{\sqrt{n}},
\qquad n\geq2
$$

Missing metrics are excluded independently; the interval is undefined for $n<2$.

#### Pooled message-loss rate

The pooled message-loss rate is:

$$
100\frac{\sum_r(M_{s,r}-M_r)}
{\sum_r M_{s,r}}
$$

provided the summed denominator is positive.

The corresponding pooled delivery and conversation completion rates use summed successful and initiated counts.

#### Statistical significance and effect size

For the separate matched-seed comparative study, the Friedman statistic is computed across complete configuration–seed blocks containing valid data for all $k=4$ platforms.

Kendall's coefficient of concordance is:

$$
W=\frac{\chi_F^2}{n(k-1)}
$$

where $n$ is the number of complete blocks.

This is separate from the repository's unpaired Kruskal–Wallis and Holm-adjusted Mann–Whitney tests.

#### Experimental grouping and interpretation

The grouping unit is the experimental configuration with seed treated as a replicate identifier, not individual messages.

A quiescent log is not proof that all scheduled interactions were initiated or completed.

## Reproducibility

The framework is intended to support artifact-oriented experimentation by packaging execution environments, communication services, and measurement tooling into Docker-based deployments.

For reproducible studies, record the exact software revision, configuration, seed, and execution environment. The following artifacts should be version-controlled or archived together, as appropriate:

- container build files,
- deployment descriptors,
- workload source code,
- experiment configuration files,
- runner scripts,
- log parsers,
- metric calculation scripts,
- raw or sample output datasets,
- documentation of the execution environment.

Generated credentials and private keys must not be committed. Archive experimental results separately from sensitive generated configuration. See [local test credentials and certificates](#local-test-credentials-and-certificates).

## Limitations and future work

### Limitations

The framework and evaluation scope have several limitations:

- the implemented platforms are JADE, SPADE, Jason, and uAgents; the SPADE variants use Prosody or Tigase, while Jason uses JADE infrastructure,
- uAgents uses its local dispatcher for agents in one Bureau and HTTP between containers, so results depend on placement,
- additional dimensions such as fault tolerance, long-running endurance, discovery-service performance, and migration-related metrics are outside the present scope.

### Future work

Planned or recommended directions for further development include:

- adding more multi-agent platforms,
- extending the workload suite,
- including more failure-oriented and long-duration scenarios,
- expanding the metric set,
- improving the standardization of reproducible benchmarking artifacts.

## Recent project updates

- 2026-12-22: derived independent deterministic workload random seeds per agent across SPADE, JADE, Jason, and uAgents; routed Jason CFP group shuffling through the seeded generator and added reproducibility tests.
- 2026-12-21: documented metric formulas, units, log sources, inclusion rules, aggregation methods, and interpretation limits.
- 2026-12-21: prepared the v1.0.2 citation metadata and updated the example experiment logs and reports.
- 2026-12-21: improved Prosody test-certificate generation compatibility with older `cryptography` versions.
- 2026-12-18: added the `sqlalchemy[asyncio]` dependency so SPADE's asynchronous SQLAlchemy support installs `greenlet`.
- 2026-12-17: replaced checked-in test certificates with per-experiment credentials and TLS material; Prosody verifies a local test CA, while Tigase's test setup still requires insecure TLS.
- 2026-12-17: added automated parser and Compose smoke tests with GitHub Actions, including a scenario with 10 agents across three containers.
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
