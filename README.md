# GPU Observability Quickstart

**Quick links:** [Technical orientation](docs/REVIEWER_BRIEF.md) · [Grafana walkthrough (screenshots)](grafana_user_guide/GRAFANA_USER_GUIDE.md) · [Monitoring guide](docs/COMPREHENSIVE_MONITORING_GUIDE.md)

---

## Overview

End-to-end **GPU + host observability** on a Linux machine with Docker: **NVIDIA DCGM exporter → Prometheus (recording & alert rules) → Alertmanager → Grafana**, plus **node_exporter** for CPU, memory, disk, and network context. Dashboards and datasources are **provisioned from this repository** (Grafana-as-code), not recreated by hand in the UI.

**Validated on:** NVIDIA **H200 NVL** (single-GPU VM). This repo is **standalone**. If you keep an optional sibling checkout at `../isaac-sim-pow/`, it pairs with a Physical AI / Isaac Sim workload on the same host.

---

## Capability map

The table below maps **areas** to **where they live in this repository**.

| Area | How it shows up here |
|------|----------------------|
| **Metrics pipeline** | DCGM for datacenter GPU fields (utilization, thermal, power, XID-related signals, PCIe/NVLink where exposed); Prometheus scrape config and relabeling in `prometheus/prometheus.yml`. |
| **Host correlation** | node_exporter scrape + dashboard row so GPU charts sit next to CPU, load, disk, and network. |
| **Alerting** | PromQL rules in `prometheus/rules/gpu_alerts.yml`; Alertmanager routing in `alertmanager/alertmanager.yml`; Grafana can display the same rule groups (see docs below). |
| **Dashboards as code** | JSON under `grafana/dashboards/` + provisioning in `grafana/provisioning/`. |
| **Reproducibility** | Pinned images in `docker-compose.yml`, `scripts/verify_stack.sh` for a quick health pass, documented test scenarios in the comprehensive guide. |

---

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/COMPREHENSIVE_MONITORING_GUIDE.md](docs/COMPREHENSIVE_MONITORING_GUIDE.md) | Install, verify, how alerts flow, **test scenarios** (GPU load, thermal, VRAM, XID). |
| [docs/REVIEWER_BRIEF.md](docs/REVIEWER_BRIEF.md) | Short **technical orientation**: stack, ports, files to read first. |
| [grafana_user_guide/GRAFANA_USER_GUIDE.md](grafana_user_guide/GRAFANA_USER_GUIDE.md) | **Visual walkthrough** of Grafana (screenshots `01`–`13` in the same folder when present). |
| [docs/GRAFANA_ALERTING_CLARIFICATION.md](docs/GRAFANA_ALERTING_CLARIFICATION.md) | Why some alert UIs list Prometheus-backed rules vs Grafana-only rules. |
| [docs/dashboard-spec.md](docs/dashboard-spec.md) | Panel rationale, PromQL, thresholds. |
| [docs/MONITORING_REVIEW_AND_PLAN.md](docs/MONITORING_REVIEW_AND_PLAN.md) | Roadmap (remote_write, HA, etc.). |

---

## What you get

- **Grafana** — **GPU + Host (DCGM + node_exporter)** dashboard (`gpu-obs-overview-v1`): DCGM rows, **Host (node_exporter)** row, and a **DCGM metric catalog** text panel with Explore hints (`grafana/dashboards/gpu-overview.json`).
- **Prometheus** — scrapes DCGM + node_exporter; evaluates **alert rules** in `prometheus/rules/gpu_alerts.yml`.
- **Alertmanager** — grouped/firing alerts and routing (extend with Slack/PagerDuty in `alertmanager/alertmanager.yml` for production).
- **Alert rules** — thermal, VRAM %, XID, plus **`GPULoadDetected`** (info) to exercise the pipeline when you load the GPU.

**Why DCGM** instead of only `nvidia-smi` polling: XID events, SM Active, and lower-overhead datacenter fields — see [dashboard-spec.md](docs/dashboard-spec.md).

---

## Architecture

| Service | Image | Host port | Role |
|---------|-------|-----------|------|
| dcgm-exporter | `nvcr.io/nvidia/k8s/dcgm-exporter:3.3.8-3.6.0-ubuntu22.04` | — | GPU metrics (`:9400` internal) |
| prometheus | `prom/prometheus:v2.52.0` | **9091** | Scrape + rules + `/-/reload` |
| alertmanager | `prom/alertmanager:v0.27.0` | **9093** | Alert UI + routing |
| grafana | `grafana/grafana:10.4.3` | **3002** | Dashboards + datasources |
| node-exporter | `quay.io/prometheus/node-exporter:v1.8.2` | **9100** | Host metrics |

---

## Prerequisites

- Docker Engine + Docker Compose v2  
- **NVIDIA Container Toolkit** — [install guide](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)  
- NVIDIA GPU + driver ≥ 525  

```bash
docker run --rm --gpus all nvcr.io/nvidia/cuda:12.0-base-ubuntu22.04 nvidia-smi
```

---

## Bring-up

```bash
git clone <YOUR_FORK_OR_URL> gpu-obs-quickstart
cd gpu-obs-quickstart
cp -n .env.example .env    # set GF_SECURITY_ADMIN_PASSWORD for anything beyond local dev
docker compose up -d
```

Replace `<YOUR_FORK_OR_URL>` with your fork or the canonical remote you use.

### SSH port-forward (from your laptop)

```sshconfig
Host gpu-vm
    LocalForward 3002 127.0.0.1:3002    # Grafana
    LocalForward 9091 127.0.0.1:9091    # Prometheus
    LocalForward 9093 127.0.0.1:9093    # Alertmanager
    LocalForward 9100 127.0.0.1:9100    # node_exporter (optional)
```

| URL | Use |
|-----|-----|
| http://127.0.0.1:3002 | Grafana (`admin` / password from `.env` or default `admin`) |
| http://127.0.0.1:9091 | Prometheus (**Status → Rules**, **Alerts**) |
| http://127.0.0.1:9093 | Alertmanager — grouped alerts |

**Security:** Anonymous Grafana viewing is enabled for convenience (`GF_AUTH_ANONYMOUS_ENABLED=true`). For shared or internet-facing hosts, disable anonymous access, set a strong admin password, and put Grafana behind TLS and SSO or a reverse proxy — see [What is not included](#what-is-not-included-yet).

---

## Verify + alert demo

```bash
chmod +x scripts/verify_stack.sh
./scripts/verify_stack.sh
```

**Trigger the “load detected” alert** (requires PyTorch CUDA on the host):

```bash
python3 scripts/gpu_load_demo.py --seconds 90
```

After ~45s of load, check **Prometheus → Alerts** and **Alertmanager** for **`GPULoadDetected`**. Full scenarios: [docs/COMPREHENSIVE_MONITORING_GUIDE.md](docs/COMPREHENSIVE_MONITORING_GUIDE.md).

---

## Quick curl checks (from host)

```bash
docker compose ps
curl -s http://127.0.0.1:9091/-/healthy
curl -s http://127.0.0.1:9093/-/healthy
curl -s http://127.0.0.1:3002/api/health
docker compose exec -T prometheus wget -qO- http://dcgm-exporter:9400/metrics | grep -c DCGM_FI_DEV_GPU_UTIL
```

---

## Connection to Isaac Sim / Physical AI

- **XID** and **VRAM pressure** are common failure modes during long robot RL runs.
- **Thermal** headroom maps to sustained sim throughput on H100/H200-class GPUs.
- **SM Active vs utilization** on the dashboard helps separate memory-bound from compute-bound scenes.

---

## What is not included (yet)

| Item | Note |
|------|------|
| Slack / PagerDuty | Add `receivers` in `alertmanager/alertmanager.yml` |
| Long-term HA TSDB | 15d local retention; add `remote_write` / Thanos if needed |
| TLS / SSO | Set `GF_AUTH_ANONYMOUS_ENABLED=false` behind a reverse proxy for shared infra |

---

## Repository layout (quick map)

```
prometheus/          # prometheus.yml, rules/gpu_alerts.yml
alertmanager/        # alertmanager.yml
grafana/
  dashboards/        # gpu-overview.json, etc.
  provisioning/      # datasources, dashboard providers
scripts/             # verify_stack.sh, gpu_load_demo.py, …
docs/                # guides + reviewer brief
grafana_user_guide/  # GRAFANA_USER_GUIDE.md + optional screenshots
```

---

## License

[MIT](LICENSE). DCGM, Prometheus, Grafana, and Alertmanager are subject to their respective upstream licenses.
