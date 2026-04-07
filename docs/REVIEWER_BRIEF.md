# Technical orientation

A concise map of this repository for anyone **reviewing or operating** the stack—before a deep read of the configs.

## One sentence

A **Docker Compose** stack that exports **NVIDIA DCGM** GPU metrics and **node_exporter** host metrics into **Prometheus**, evaluates **PromQL alert rules**, routes through **Alertmanager**, and visualizes everything in **Grafana** with **dashboards and datasources stored as files in git**.

## What you can verify in the repo

- **Prometheus:** scrape configs, rule files, alert labels, `/-/reload` lifecycle hook.
- **Grafana:** dashboard JSON, provisioning (`grafana/provisioning/`), datasource wiring.
- **NVIDIA ops:** DCGM exporter container with GPU device reservation; DCGM field choices in dashboard spec.
- **Alerting:** Prometheus → Alertmanager path; Grafana UI alignment (see `docs/GRAFANA_ALERTING_CLARIFICATION.md`).
- **Bash / Python:** `scripts/verify_stack.sh`, `scripts/gpu_load_demo.py`.

## Ports (default bind on host)

| Port | Service |
|------|---------|
| 3002 | Grafana |
| 9091 | Prometheus |
| 9093 | Alertmanager |
| 9100 | node_exporter |

## Files worth reading first

1. `docker-compose.yml` — service graph and pinned versions  
2. `prometheus/prometheus.yml` — scrape targets  
3. `prometheus/rules/gpu_alerts.yml` — alert definitions  
4. `grafana/dashboards/gpu-overview.json` — dashboard-as-code  
5. `docs/COMPREHENSIVE_MONITORING_GUIDE.md` — end-to-end procedures  

## Visual walkthrough

If screenshots are committed, see [grafana_user_guide/GRAFANA_USER_GUIDE.md](../grafana_user_guide/GRAFANA_USER_GUIDE.md) (numbered `01`–`13` PNGs beside that file).

## Environment

Developed and tested on a **Linux VM with NVIDIA H200 NVL**; other GPUs need compatible drivers and a matching DCGM exporter image (see NVIDIA release notes before upgrading the exporter tag).
