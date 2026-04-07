# GPU Observability Quickstart

Production-style GPU observability on a bare Linux VM: **DCGM exporter → Prometheus (alert rules) → Alertmanager + Grafana**, plus **node_exporter** for host CPU/memory/disk context. Dashboards and datasources are **provisioned from git** — no manual click-ops.

Built and tested on an **NVIDIA H200 NVL** VM. Pairs with [isaac-sim-pow](../isaac-sim-pow/) on the same host.

| Doc | Purpose |
|-----|---------|
| [docs/COMPREHENSIVE_MONITORING_GUIDE.md](docs/COMPREHENSIVE_MONITORING_GUIDE.md) | **Step-by-step:** install, verify, **how alerts work**, **test scenarios** (load GPU, thermal, VRAM, XID) |
| [docs/GRAFANA_ALERTING_CLARIFICATION.md](docs/GRAFANA_ALERTING_CLARIFICATION.md) | **Why Grafana → Alert rules is empty** (rules live in Prometheus, not Grafana UI) |
| [docs/dashboard-spec.md](docs/dashboard-spec.md) | Panel rationale, PromQL, threshold reasoning |
| [docs/MONITORING_REVIEW_AND_PLAN.md](docs/MONITORING_REVIEW_AND_PLAN.md) | Roadmap (NVLink/ECC, remote_write, etc.) |

---

## What you get

- **Grafana** — **GPU + Host (DCGM + node_exporter)** dashboard (`gpu-obs-overview-v1`): DCGM rows plus **Host (node_exporter)** (CPU, memory, load, network, disk I/O, filesystem) and a **Browse every DCGM metric name** panel with API/Explore hints (`grafana/dashboards/gpu-overview.json`).
- **Prometheus** — scrapes DCGM + node_exporter; evaluates **alert rules** in `prometheus/rules/gpu_alerts.yml`.
- **Alertmanager** — UI for **firing / grouped** alerts (no PagerDuty in PoW; add webhooks in `alertmanager/alertmanager.yml` for production).
- **Alert rules** — thermal, VRAM %, XID, plus **`GPULoadDetected`** (info) to demo the pipeline when you load the GPU.

**Why DCGM** over polling `nvidia-smi`: XID events, SM Active, and datacenter-grade fields with lower overhead — see [dashboard-spec.md](docs/dashboard-spec.md).

---

## Architecture

| Service | Image | Host port | Role |
|---------|-------|-----------|------|
| dcgm-exporter | `nvcr.io/nvidia/k8s/dcgm-exporter:3.3.8-3.6.0-ubuntu22.04` | — | GPU metrics (`:9400` internal) |
| prometheus | `prom/prometheus:v2.52.0` | **9091** | Scrape + rules + `/-/reload` |
| alertmanager | `prom/alertmanager:v0.27.0` | **9093** | Alert UI + routing |
| grafana | `grafana/grafana:10.4.3` | **3002** | Dashboards + Prometheus + Alertmanager datasources |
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
git clone <this-repo-url> gpu-obs-quickstart
cd gpu-obs-quickstart
cp -n .env.example .env    # optional: GF_SECURITY_ADMIN_PASSWORD
docker compose up -d
```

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
| http://127.0.0.1:3002 | Grafana (admin / `.env` password) |
| http://127.0.0.1:9091 | Prometheus (**Alerts** tab) |
| http://127.0.0.1:9093 | **Alertmanager** — see firing alerts |

---

## Verify + alert demo

```bash
chmod +x scripts/verify_stack.sh
./scripts/verify_stack.sh
```

**Trigger the “load detected” alert** (needs PyTorch CUDA on the host):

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

- **XID** and **VRAM pressure** are the most common “silent” failure modes during long robot RL runs.
- **Thermal** headroom maps directly to sustained sim throughput on H100/H200-class GPUs.
- **SM Active vs utilization** (dashboard) separates memory-bound from compute-bound scenes.

---

## What is not included (yet)

| Item | Note |
|------|------|
| Slack / PagerDuty | Add `receivers` in `alertmanager/alertmanager.yml` |
| Long-term HA TSDB | 15d local retention; add `remote_write` / Thanos if needed |
| TLS / SSO | Set `GF_AUTH_ANONYMOUS_ENABLED=false` behind a reverse proxy for shared infra |

---

## License

MIT. DCGM, Prometheus, Grafana, and Alertmanager are subject to their own licenses.
