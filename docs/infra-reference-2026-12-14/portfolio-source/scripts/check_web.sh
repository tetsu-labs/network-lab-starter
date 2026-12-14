#!/usr/bin/env bash
set -euo pipefail

URL="${1:-http://localhost}"

echo "[INFO] Checking URL: ${URL}"

HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "${URL}" || true)

echo "[INFO] HTTP status code: ${HTTP_CODE}"

if [[ "${HTTP_CODE}" == "200" ]]; then
  echo "[OK] Web service is healthy"
  exit 0
else
  echo "[NG] Web service may have a problem"
  exit 1
fi
