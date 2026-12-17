#!/usr/bin/env bash

CONTAINERS=${1:-"1"}
XMPP=${2:-"prosody"} # prosody | tigase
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
MEMSIZE=${7:-"512mb"} # Keep lowercase because Docker image naming uses this value.
CPUS=${8:-"1"}
GROUP_SIZE=${9:-"30"}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

mkdir -p "$ROOT_DIR/logs" || exit 1
cd "$ROOT_DIR/logs" || exit 1

LOGDIR="logs_$XMPP-c$CONTAINERS-n$NUM_AGENTS-r$REPEATS-ms$MESSAGE_SIZE-$COMM_TYPE-g$GROUP_SIZE-m$MEMSIZE-cpu$CPUS"

# Copy SPADE sources and transport-specific configuration into the build context.
mkdir -p "$LOGDIR" || exit 1
mkdir -p "$LOGDIR/prosody"
mkdir -p "$LOGDIR/tigase"
cp "$ROOT_DIR"/src/spade/prosody/* "$LOGDIR/prosody"/. -r
cp "$ROOT_DIR"/src/spade/tigase/* "$LOGDIR/tigase"/. -r
cp "$ROOT_DIR"/dockers/Dockerfile.spade "$LOGDIR"/Dockerfile
cp "$ROOT_DIR/.dockerignore" "$LOGDIR"/.dockerignore
cp "$ROOT_DIR"/src/spade/*.py "$LOGDIR"/. -r
python3 "$ROOT_DIR/scripts/prepare_test_environment.py" "$LOGDIR" "$XMPP" || exit 1

cd "$LOGDIR" || exit 1

DOCKER_COMPOSE_NAME="docker-compose-$XMPP-c$CONTAINERS-n$NUM_AGENTS-r$REPEATS-ms$MESSAGE_SIZE-$COMM_TYPE-g$GROUP_SIZE-m$MEMSIZE-cpu$CPUS.yaml"

echo "Generating docker compose file: $DOCKER_COMPOSE_NAME"
python3 "$ROOT_DIR/scripts/gen_compose.py" "$DOCKER_COMPOSE_NAME" "$XMPP" "$CONTAINERS" "$NUM_AGENTS" "$REPEATS" "$MESSAGE_SIZE" "$COMM_TYPE" "$GROUP_SIZE" "$MEMSIZE" "$CPUS" "100" || exit 1

docker compose -f "$DOCKER_COMPOSE_NAME" up --build

