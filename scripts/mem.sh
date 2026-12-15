#!/usr/bin/env bash

CONTAINER=${1:-mas-benchmark-mas0-1}
OUTFILE=${2:-mem.log}
COMPOSE_FILE=${3:-}

echo "Logging memory and CPU usage of container $CONTAINER to $OUTFILE"

# Resolve either a Compose service or a directly named container to an ID.
find_running_container() {
  if [ -n "$COMPOSE_FILE" ]; then
    docker compose -f "$COMPOSE_FILE" ps --status running -q "$CONTAINER"
  elif [ "$(docker inspect --type container --format '{{.State.Running}}' "$CONTAINER" 2>/dev/null)" = true ]; then
    printf '%s\n' "$CONTAINER"
  fi
}

while [ "$SECONDS" -lt 900 ]; do
  CONTAINER_ID=$(find_running_container)
  [ -n "$CONTAINER_ID" ] && break
  sleep 1
done

if [ -z "$CONTAINER_ID" ]; then
  echo "Timed out waiting for container $CONTAINER" >&2
  exit 1
fi

while [ "$(docker inspect --type container --format '{{.State.Running}}' "$CONTAINER_ID" 2>/dev/null)" = true ]; do
  # Prefix each Docker sample with epoch seconds and milliseconds.
  ts=$(date +%s.%3N)
  docker stats --no-stream --format "$ts;{{.Container}};{{.MemUsage}};{{.CPUPerc}}" "$CONTAINER_ID" >> "$OUTFILE"
  sleep 0.1
done
