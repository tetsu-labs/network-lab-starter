#!/usr/bin/env bash
set -euo pipefail

OUT="status_$(hostname)_$(date +%Y%m%d_%H%M%S).log"

{
  echo "# Basic Status Collection"
  echo "## Host"
  hostname
  date
  whoami

  echo "\n## OS"
  cat /etc/os-release || true
  uname -a

  echo "\n## Uptime"
  uptime

  echo "\n## Disk"
  df -h

  echo "\n## Memory"
  free -h

  echo "\n## CPU / Load"
  top -b -n 1 | head -n 20

  echo "\n## Network"
  ip a || true
  ip r || true
  ss -tulnp || true

  echo "\n## Services"
  systemctl --failed || true
} | tee "${OUT}"

echo "[INFO] Saved: ${OUT}"
