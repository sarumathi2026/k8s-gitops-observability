#!/usr/bin/env bash
# Sends traffic to the app so the Grafana dashboard has data.
# Usage: ./scripts/generate-traffic.sh [URL] [errors]
#   URL     defaults to http://localhost:8080 (use kubectl port-forward first)
#   errors  pass the word "errors" to also send failing requests (triggers the alert)
URL="${1:-http://localhost:8080}"
MODE="${2:-normal}"
echo "Sending traffic to $URL (Ctrl+C to stop)"
while true; do
  curl -s -o /dev/null "$URL/"
  curl -s -o /dev/null "$URL/health"
  [ $((RANDOM % 4)) -eq 0 ] && curl -s -o /dev/null "$URL/slow"
  if [ "$MODE" = "errors" ]; then
    curl -s -o /dev/null "$URL/error"
    curl -s -o /dev/null "$URL/error"
  fi
  sleep 0.3
done
