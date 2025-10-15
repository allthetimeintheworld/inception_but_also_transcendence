#!/usr/bin/env bash
# Simple wait-for-it implementation
set -e

HOST=$1
PORT=$2
shift 2

if [ -z "$HOST" ] || [ -z "$PORT" ]; then
  echo "Usage: $0 host port [-- command args]"
  exit 2
fi

TIMEOUT=60
INTERVAL=2

echo "Waiting for $HOST:$PORT..."

start_ts=$(date +%s)
while true; do
  if nc -z "$HOST" "$PORT" 2>/dev/null; then
    echo "$HOST:$PORT is available"
    break
  fi
  now=$(date +%s)
  if [ $((now - start_ts)) -ge $TIMEOUT ]; then
    echo "Timed out waiting for $HOST:$PORT"
    exit 1
  fi
  sleep $INTERVAL
done

# Execute remaining args if provided
if [ $# -gt 0 ]; then
  exec "$@"
fi
