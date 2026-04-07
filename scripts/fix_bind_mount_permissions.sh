#!/usr/bin/env bash
# Prometheus and Alertmanager containers run as non-root users that must be able to
# traverse bind-mounted directories and read config files. If dirs are mode 770,
# rules fail to load (empty /alerts) and Alertmanager crashes (permission denied).
#
# Run from repo root after clone or if you see those symptoms:
#   bash scripts/fix_bind_mount_permissions.sh

set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

chmod 755 alertmanager prometheus prometheus/rules 2>/dev/null || true
chmod 644 alertmanager/alertmanager.yml prometheus/prometheus.yml prometheus/rules/*.yml 2>/dev/null || true
echo "OK: permissions for bind mounts under $ROOT"
ls -la alertmanager alertmanager/alertmanager.yml prometheus/rules/gpu_alerts.yml
