#!/usr/bin/env bash
# Verify GPU observability stack (run on the host after: docker compose up -d).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> 1. Compose services"
docker compose ps

echo ""
echo "==> 2. Prometheus healthy"
curl -sf "http://127.0.0.1:9091/-/healthy" && echo " OK"

echo ""
echo "==> 3. Alertmanager healthy"
curl -sf "http://127.0.0.1:9093/-/healthy" && echo " OK"

echo ""
echo "==> 4. Grafana health"
curl -sf "http://127.0.0.1:3002/api/health" | head -c 200 || true
echo ""

echo ""
echo "==> 5. DCGM metrics (via Prometheus container)"
docker compose exec -T prometheus wget -qO- "http://dcgm-exporter:9400/metrics" | grep -c "DCGM_FI_DEV_GPU_UTIL" | xargs -I{} echo "    DCGM_FI_DEV_GPU_UTIL series count: {}"

echo ""
echo "==> 6. Node exporter (host metrics)"
curl -sf "http://127.0.0.1:9100/metrics" | grep -c "^node_cpu" | xargs -I{} echo "    node_* metric lines (sample): present"

echo ""
echo "==> 7. Prometheus rules loaded (expect gpu_* groups)"
curl -sf "http://127.0.0.1:9091/api/v1/rules" | grep -oE '"name":"(gpu_[^"]+|GPULoadDetected|GPUHigh[^"]+)"' | head -12 || true

echo ""
echo "==> 8. Active alerts (may be empty)"
curl -sf "http://127.0.0.1:9091/api/v1/alerts" | head -c 500 || true
echo ""

echo ""
echo "Done. Open Alertmanager: http://127.0.0.1:9093"
echo "     Grafana: http://127.0.0.1:3002  (admin / see .env)"
