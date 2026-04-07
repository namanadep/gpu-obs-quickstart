#!/usr/bin/env bash
# Stop Docker containers from past research stacks — NOT the gpu-obs compose stack.
# Run on the GPU VM as root or a user in the docker group:
#   sudo bash scripts/stop_research_containers.sh
#
# Stops only containers with these **exact** names (legacy stack).
# Does not touch names like gpu-obs-prometheus-1.

set -euo pipefail

LEGACY=(
  prometheus
  grafana
  node_exporter
  influxdb
  qdrant
  postgres
  jupyterlab
  rabbitmq
  mlflow
  chroma
  redis
  minio
  n8n
  n8n-postgres
  vllm
  langflow
  langflow-postgres
  open-webui
  ollama
)

echo "Stopping legacy containers (exact names only) ..."
for c in "${LEGACY[@]}"; do
  if docker stop "$c" 2>/dev/null; then
    echo "  stopped: $c"
  else
    echo "  (skip) $c — not running or unknown name"
  fi
done

echo ""
echo "Still running:"
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'

echo ""
echo "gpu-obs compose stack should include: gpu-obs-prometheus-1, gpu-obs-grafana-1, gpu-obs-dcgm-exporter-1,"
echo "  and if compose is complete: gpu-obs-alertmanager-1, gpu-obs-node-exporter-1"
echo "From repo: docker compose up -d"
