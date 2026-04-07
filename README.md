# GPU Observability Quickstart

30-minute GPU observability stack on a bare Linux VM — **DCGM + Prometheus + Grafana**, zero manual Grafana steps.

One command brings up three containers. The dashboard is auto-provisioned. Open your browser and the panels are already there.

Built and tested on an **NVIDIA H200 NVL** VM. Paired with [isaac-sim-pow](../isaac-sim-pow/) — the same GPU running Isaac Sim benefits directly from this stack: XID errors and memory pressure are the two most common silent killers of robot RL training jobs.

> Dashboard design rationale, panel rationale, and alert thresholds: [docs/dashboard-spec.md](docs/dashboard-spec.md)

> **Review of what’s implemented vs a phased “employer-grade” plan** (alerting, host metrics, NVLink/ECC, runbooks): [docs/MONITORING_REVIEW_AND_PLAN.md](docs/MONITORING_REVIEW_AND_PLAN.md).

---

## What you get

Five panels, each answering one operational question:

| Panel | Metric source | Question |
|-------|--------------|----------|
| GPU Utilization | `DCGM_FI_DEV_GPU_UTIL` | Is the GPU actually computing? |
| Frame Buffer Memory | `DCGM_FI_DEV_FB_USED/FREE` | Are we approaching out-of-memory? |
| Temperature | `DCGM_FI_DEV_GPU_TEMP` | Is thermal throttling imminent? |
| SM Active | `DCGM_FI_DEV_SM_ACTIVE` | Real compute, or memory-bound stalls? |
| XID Errors | `DCGM_FI_DEV_XID_ERRORS` | Any hardware or driver faults? |

**Why DCGM over `nvidia-smi` polling:** DCGM is NVIDIA's own datacenter telemetry daemon. It captures XID hardware error events, SM-level occupancy, and ECC statistics that `nvidia-smi` polling cannot surface reliably. It has lower overhead and is the standard for production GPU fleets.

---

## Prerequisites

- Docker Engine + Docker Compose v2
- **NVIDIA Container Runtime** (`nvidia-ctk`) configured as the Docker default runtime  
  → [Install guide](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)
- NVIDIA GPU with driver ≥ 525

Verify your runtime is set up:

```bash
docker run --rm --gpus all nvidia/cuda:12.0-base-ubuntu22.04 nvidia-smi
```

---

## Bring-up

```bash
# 1. Clone
git clone <this-repo-url> gpu-obs-quickstart
cd gpu-obs-quickstart

# 2. (Optional) set a Grafana admin password
cp .env.example .env
# edit .env: GF_SECURITY_ADMIN_PASSWORD=yourpassword

# 3. Up
docker compose up -d

# 4. Open
# http://localhost:3000  →  GPU Overview dashboard is already loaded
```

If you are on the GPU VM over SSH, add to your `~/.ssh/config`:

```sshconfig
Host gpu-vm
    LocalForward 3001 127.0.0.1:3002   # Grafana (VM port 3002; 3000 taken by Open WebUI)
    LocalForward 9090 127.0.0.1:9090   # Prometheus
```

Then `ssh gpu-vm` and open `http://localhost:3001` locally.

---

## Verify the stack

```bash
# All three services healthy
docker compose ps

# DCGM metrics flowing
curl -s localhost:9400/metrics | grep DCGM_FI_DEV_GPU_UTIL

# Prometheus sees dcgm-exporter as UP
curl -s 'localhost:9090/api/v1/targets' | python3 -m json.tool | grep '"health"'

# Grafana API (anonymous viewer access enabled by default)
curl -s localhost:3000/api/health | python3 -m json.tool
```

---

## Stack versions

| Service | Image |
|---------|-------|
| DCGM Exporter | `nvcr.io/nvidia/k8s/dcgm-exporter:3.3.8-3.6.0-ubuntu22.04` |
| Prometheus | `prom/prometheus:v2.52.0` |
| Grafana | `grafana/grafana:10.4.3` |

Versions are pinned. Update deliberately — DCGM exporter versions are coupled to NVIDIA driver generations.

---

## Connection to Isaac Sim / Physical AI

This stack was designed alongside the [Isaac Sim PoW](../isaac-sim-pow/) — both running on the same H200 NVL VM.

GPU observability matters for Physical AI workloads specifically because:

- **XID errors** (panel 5) can cause silent CUDA context failures mid-training. A robot policy that trained for 6 hours on a flapping GPU produces unreliable results with no obvious error message.
- **Memory pressure** (panel 2) above ~90% causes CUDA OOM on the next allocation — often deep inside a physics step where the stack trace is misleading.
- **Thermal throttling** (panel 3) above 83 °C on H100/H200 class GPUs reduces SM clock speeds, extending simulation wall-clock time non-linearly.
- **SM Active vs Utilization** (panels 1 + 4) distinguishes whether a simulation is compute-bound or memory-bandwidth-bound — actionable for tuning batch size and scene complexity.

---

## What is not included (and why)

| Omission | Reason |
|----------|--------|
| AlertManager | Adds complexity; v1 scope is bring-up + visibility. See `docs/dashboard-spec.md` §Extension Points for how to add it. |
| `node_exporter` (CPU/disk) | Deliberately GPU-focused. Add it as a fourth service if you need host metrics. |
| Multi-GPU / multi-host federation | Single-VM quickstart. The `$gpu` dashboard variable already works for multiple GPUs on one host. |
| TLS / auth hardening | Anonymous viewer access is fine for a local VM. For shared infrastructure, set `GF_AUTH_ANONYMOUS_ENABLED=false` and configure LDAP or OAuth. |

---

## License

MIT. DCGM, Prometheus, and Grafana are subject to their own licenses.
