#!/usr/bin/env bash

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

CONTAINERS=${1:-"1"}
XMPP=${2:-"prosody"} # prosody | tigase | jade | jason | uagents | uagents-agentverse
# Normalize SPADE transport aliases to the canonical server names.
case "${XMPP,,}" in
    spade-prosody) XMPP="prosody" ;;
    spade-tigase) XMPP="tigase" ;;
esac
COMM_TYPE=${3:-"inform"} # inform | query | cfp
# Normalize the CNP alias to the canonical CFP workload name.
[[ "$COMM_TYPE" =~ ^([Cc][Nn][Pp])$ ]] && COMM_TYPE="cfp"
NUM_AGENTS=${4:-"100"}
REPEATS=${5:-"100"}
MESSAGE_SIZE=${6:-$((1024))}
RECOMPILE=${7:-"false"} # true | false
GROUP_SIZE=${8:-"10"}
PERIOD=${9:-"100"} # in milliseconds
SEED=${10:-"213742189290"}

if [ "$XMPP" == "uagents-agentverse" ] && [ -z "${AGENTVERSE_API_TOKEN:-}" ]; then
    echo "Set AGENTVERSE_API_TOKEN to run uAgents with Agentverse transport." >&2
    exit 1
fi

MEMSIZE="1GB"
CPUS="1"

# Keep each run in a deterministic, parameterized log directory.
mkdir -p "$ROOT_DIR/logs" || exit 1
cd "$ROOT_DIR/logs" || exit 1

LOGDIR="logs_$XMPP-c$CONTAINERS-n$NUM_AGENTS-r$REPEATS-ms$MESSAGE_SIZE-$COMM_TYPE-g$GROUP_SIZE-m$MEMSIZE-cpu$CPUS-p$PERIOD-seed$SEED"

mkdir -p "$LOGDIR" || exit 1

# Stage only the assets required by the selected agent platform.
if [ "$XMPP" == "prosody" ] || [ "$XMPP" == "tigase" ]; then
    mkdir -p "$LOGDIR/prosody"
    mkdir -p "$LOGDIR/tigase"
    cp "$ROOT_DIR"/src/spade/prosody/* "$LOGDIR/prosody"/. -r
    cp "$ROOT_DIR"/src/spade/tigase/* "$LOGDIR/tigase"/. -r
    cp "$ROOT_DIR/dockers/Dockerfile.spade" "$LOGDIR"/Dockerfile
    cp "$ROOT_DIR/.dockerignore" "$LOGDIR"/.dockerignore
    cp "$ROOT_DIR"/src/spade/*.py "$LOGDIR"/. -r
    python3 "$ROOT_DIR/scripts/prepare_test_environment.py" "$LOGDIR" "$XMPP" || exit 1
fi

if [ "$XMPP" == "jade" ]; then
    mkdir -p "$LOGDIR/lib"
    mkdir -p "$LOGDIR/jade"
    cp "$ROOT_DIR"/src/jade/* "$LOGDIR"/jade/. -r
    cp "$ROOT_DIR/lib/jade.jar" "$LOGDIR"/lib/. -r
    cp "$ROOT_DIR/dockers/Dockerfile.jade" "$LOGDIR"/Dockerfile
fi

if [ "$XMPP" == "jason" ]; then
    mkdir -p "$LOGDIR/lib"
    mkdir -p "$LOGDIR/jade"
    cp "$ROOT_DIR"/src/jade/* "$LOGDIR"/jade/. -r
    cp "$ROOT_DIR/lib/jade.jar" "$LOGDIR"/lib/. -r
    cp "$ROOT_DIR/dockers/Dockerfile.jade" "$LOGDIR"/Dockerfile.jade
    cp "$ROOT_DIR/dockers/Dockerfile.jason" "$LOGDIR"/Dockerfile.jason
fi

if [ "$XMPP" == "uagents" ] || [ "$XMPP" == "uagents-agentverse" ]; then
    cp "$ROOT_DIR"/src/uagents/*.py "$LOGDIR"/.
    cp "$ROOT_DIR/src/uagents/requirements.txt" "$LOGDIR"/requirements.txt
    cp "$ROOT_DIR/dockers/Dockerfile.uagents" "$LOGDIR"/Dockerfile.uagents
fi

cd "$LOGDIR" || exit 1
# Reset run-local readiness markers; never reuse an old barrier.
rm -rf ready
mkdir -p ready
# Record the exact source revision and whether the checkout was modified.
python3 - "$ROOT_DIR" <<'META'
import json, subprocess, sys, datetime
from pathlib import Path
def git(*args):
    p = subprocess.run(['git', '-C', sys.argv[1], *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None
status = git('status', '--porcelain')
Path('experiment_metadata.json').write_text(json.dumps({'experiment_git_commit': git('rev-parse', 'HEAD'), 'experiment_git_dirty': bool(status) if status is not None else None, 'started_at': datetime.datetime.now(datetime.timezone.utc).isoformat()}, indent=2))
META

DOCKER_COMPOSE_NAME="docker-compose-$XMPP-c$CONTAINERS-n$NUM_AGENTS-r$REPEATS-ms$MESSAGE_SIZE-$COMM_TYPE-g$GROUP_SIZE-m$MEMSIZE-cpu$CPUS-p$PERIOD-seed$SEED.yaml"
OUTPUT_LOG="$ROOT_DIR/logs/$LOGDIR/logs_$DOCKER_COMPOSE_NAME.log"

echo "Generating docker compose file: $DOCKER_COMPOSE_NAME"
python3 "$ROOT_DIR/scripts/gen_compose.py" "$DOCKER_COMPOSE_NAME" "$XMPP" "$CONTAINERS" "$NUM_AGENTS" "$REPEATS" "$MESSAGE_SIZE" "$COMM_TYPE" "$GROUP_SIZE" "$MEMSIZE" "$CPUS" "$PERIOD" "$SEED" || exit 1

BUILD_OPTIONS=()
# A requested recompile bypasses Docker's layer cache.
if [ "$RECOMPILE" == "true" ]; then
    BUILD_OPTIONS+=(--no-cache)
fi

UP_BUILD_OPTION=--build
# Prebuild only when required, then keep Compose from rebuilding at startup.
if [ "$XMPP" == "prosody" ] || [ "$XMPP" == "tigase" ] || [ "$RECOMPILE" == "true" ]; then
    echo "Building Docker images. See $OUTPUT_LOG"
    if ! docker compose -f "$DOCKER_COMPOSE_NAME" build "${BUILD_OPTIONS[@]}" > "$OUTPUT_LOG" 2>&1; then
        echo "Docker Compose build failed. See $OUTPUT_LOG" >&2
        exit 1
    fi
    UP_BUILD_OPTION=--no-build
else
    : > "$OUTPUT_LOG" || exit 1
fi

MONITOR_PIDS=()
MONITOR_LOGS=()
# Launch one background sampler per service and retain it for cleanup and validation.
start_monitor() {
    local service="$1" logfile="$2"
    : > "$logfile" || return 1
    bash "$ROOT_DIR/scripts/mem.sh" "$service" "$logfile" "$DOCKER_COMPOSE_NAME" &
    MONITOR_PIDS+=("$!")
    MONITOR_LOGS+=("$logfile")
}

stop_monitors() {
    if [ "${#MONITOR_PIDS[@]}" -gt 0 ]; then
        kill "${MONITOR_PIDS[@]}" 2>/dev/null
        wait "${MONITOR_PIDS[@]}" 2>/dev/null
        MONITOR_PIDS=()
    fi
}
trap stop_monitors EXIT

# Start samplers before Compose so they can capture early container activity.
for ((i=0; i<CONTAINERS; i++)); do
    CNT="mas$i"
    echo "Starting container $CNT"
    start_monitor "$CNT" "mem_$DOCKER_COMPOSE_NAME-$CNT.log" || exit 1
    echo "Process ID for container $CNT: $!" >> "process_ids.log"
    echo "Running container $CNT"
done

if [ "$XMPP" != "uagents" ] && [ "$XMPP" != "uagents-agentverse" ]; then
    start_monitor serverhello "mem_$DOCKER_COMPOSE_NAME-xmpp.log" || exit 1
fi

docker compose -f "$DOCKER_COMPOSE_NAME" up "$UP_BUILD_OPTION" >> "$OUTPUT_LOG" 2>&1 &
COMPOSE_PID=$!

# Treat several consecutive unchanged log sizes as evidence that the run is quiescent.
LAST_SIZE=0
STABLE_COUNT=0
RUN_STATUS=QUIESCENT_UNVERIFIED
DEADLINE=$((SECONDS + ${MAS_RUN_TIMEOUT:-1800}))
while [ $STABLE_COUNT -lt 3 ]; do
    if (( SECONDS >= DEADLINE )); then
        RUN_STATUS=TIMEOUT
        break
    fi
    sleep 10
    if ! kill -0 "$COMPOSE_PID" 2>/dev/null; then
        wait "$COMPOSE_PID"
        COMPOSE_STATUS=$?
        if [ "$COMPOSE_STATUS" -ne 0 ]; then
            echo "Docker Compose failed. See $OUTPUT_LOG" >&2
            docker compose -f "$DOCKER_COMPOSE_NAME" down
            exit "$COMPOSE_STATUS"
        fi
        break
    fi
    CURRENT_SIZE=$(stat -f%z "$OUTPUT_LOG" 2>/dev/null || stat -c%s "$OUTPUT_LOG" 2>/dev/null)
    if [ "$CURRENT_SIZE" -eq "$LAST_SIZE" ]; then
        ((STABLE_COUNT++))
    else
        STABLE_COUNT=0
    fi
    LAST_SIZE="$CURRENT_SIZE"
done
sleep 5
printf '%s\n' "$RUN_STATUS" > run_status.txt

docker compose -f "$DOCKER_COMPOSE_NAME" down

stop_monitors

# Convert raw experiment and resource logs into their final reports.
python3 "$ROOT_DIR/scripts/process_res.py" "$OUTPUT_LOG" || exit 1
METRICS_STATUS=0
for logfile in "${MONITOR_LOGS[@]}"; do
    if [ ! -s "$logfile" ]; then
        echo "No memory or CPU samples collected in $logfile" >&2
        METRICS_STATUS=1
        continue
    fi
    python3 "$ROOT_DIR/scripts/process_mem.py" "$logfile" || METRICS_STATUS=1
done

exit "$METRICS_STATUS"

