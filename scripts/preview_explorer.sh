#!/usr/bin/env bash
# Private local preview. Does not publish, push, or change the VPS firewall.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SITE_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TUNNEL_PID=""
cleanup() {
  if [[ -n "${TUNNEL_PID}" ]]; then
    kill "${TUNNEL_PID}" 2>/dev/null || true
    wait "${TUNNEL_PID}" 2>/dev/null || true
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
PREVIEW_EXISTS=0
if curl -fsS --max-time 3 http://127.0.0.1:8082/explore/ >/dev/null 2>&1; then PREVIEW_EXISTS=1; fi
TUNNEL_EXISTS=0
if curl -sS --max-time 3 http://127.0.0.1:8090/api/v1/status >/dev/null 2>&1; then TUNNEL_EXISTS=1; fi
if [[ "${PREVIEW_EXISTS}" == 1 && "${TUNNEL_EXISTS}" == 1 ]]; then
  echo "Local explorer is already running: http://127.0.0.1:8082/explore/"
  exit 0
fi
# Reconnect after network interruptions without exposing a public API.
if [[ "${TUNNEL_EXISTS}" == 0 ]]; then
(
  trap 'exit 0' INT TERM
  while true; do
    ssh -N -o BatchMode=yes -o ExitOnForwardFailure=yes \
      -o ConnectTimeout=8 -o ServerAliveInterval=15 -o ServerAliveCountMax=2 \
      -L 127.0.0.1:8090:127.0.0.1:8090 root@74.208.219.116 &
    SSH_PID=$!
    trap 'kill "${SSH_PID}" 2>/dev/null || true; exit 0' INT TERM
    wait "${SSH_PID}" || true
    echo "Private connection interrupted; reconnecting in 3 seconds..." >&2
    sleep 3
  done
) &
TUNNEL_PID=$!
sleep 1
if ! kill -0 "${TUNNEL_PID}" 2>/dev/null; then
  echo "Could not start the private tunnel. Check SSH access and whether port 8090 is already in use." >&2
  exit 1
fi
fi
echo "Local explorer: http://127.0.0.1:8082/explore/"
echo "Stop with Ctrl+C. No website or API is published by this command."
if [[ "${PREVIEW_EXISTS}" == 1 ]]; then
  wait "${TUNNEL_PID}"
  exit 0
fi
python3 "${SITE_ROOT}/runweb.py" --port 8082 --no-open --no-auto-port
