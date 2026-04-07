# Comprehensive monitoring — implementation and test scenarios

This guide walks through **installing** the stack, **verifying** each component, **understanding alerts**, and **running scenarios** to see alerts fire (especially after you load the GPU).

**Stack:** `dcgm-exporter` → **Prometheus** (rules) → **Alertmanager** + **Grafana**; **node_exporter** for host CPU/memory/disk context.

---

## 0. Port conflicts with older Docker stacks on the same VM

If you previously ran **another** Prometheus on **9090**, Grafana on **3030**, or **node_exporter** on **9100**, those can clash with monitoring expectations or confuse which UI you are using.

Stop legacy containers **without** touching the `gpu-obs-*` compose stack:

```bash
cd /path/to/gpu-obs-quickstart
sudo bash scripts/stop_research_containers.sh
```

That script stops only the **named** research containers (exact names: `prometheus`, `grafana`, `node_exporter`, Jupyter, vLLM, Open WebUI, etc.). It does **not** stop `gpu-obs-prometheus-1` or other `gpu-obs-*` containers.

---

## 1. Prerequisites

| Requirement | Check |
|-------------|--------|
| Linux host with NVIDIA GPU + driver | `nvidia-smi` |
| Docker Engine + Compose v2 | `docker compose version` |
| NVIDIA Container Toolkit | `docker run --rm --gpus all nvcr.io/nvidia/cuda:12.0-base-ubuntu22.04 nvidia-smi` |
| Optional: PyTorch CUDA (for load demo) | `python3 -c "import torch; print(torch.cuda.is_available())"` |

---

## 2. Install and start (step by step)

### 2.1 Clone and configure

```bash
cd ~/gpu-obs-quickstart    # or your clone path
cp -n .env.example .env    # optional: set GF_SECURITY_ADMIN_PASSWORD
```

### 2.2 Start all services

```bash
docker compose up -d
```

Services:

| Service | Purpose |
|---------|---------|
| `dcgm-exporter` | NVIDIA DCGM metrics (`/metrics` on port 9400 inside network) |
| `prometheus` | Scrapes DCGM + node_exporter; evaluates **alert rules** |
| `alertmanager` | Receives firing alerts from Prometheus; UI on **9093** |
| `grafana` | Dashboards + **Alertmanager** datasource (port **3002** on host) |
| `node-exporter` | Host metrics (CPU, memory, disk, net) on **9100** |

### 2.3 First-time verification

```bash
chmod +x scripts/verify_stack.sh
./scripts/verify_stack.sh
```

Or manually:

```bash
docker compose ps
curl -s http://127.0.0.1:9091/-/healthy
curl -s http://127.0.0.1:9093/-/healthy
curl -s http://127.0.0.1:3002/api/health
curl -s http://127.0.0.1:9100/metrics | head
```

---

## 3. Access UIs (local or SSH port-forward)

If you use SSH from your laptop:

```sshconfig
Host gpu-vm
    LocalForward 3002 127.0.0.1:3002
    LocalForward 9091 127.0.0.1:9091
    LocalForward 9093 127.0.0.1:9093
    LocalForward 9100 127.0.0.1:9100
```

| URL | What to look at |
|-----|-----------------|
| http://127.0.0.1:3002 | Grafana — **GPU Overview** dashboard, Explore → Prometheus |
| http://127.0.0.1:9091 | Prometheus — **Graph**, **Alerts** (rules state) |
| http://127.0.0.1:9093 | **Alertmanager** — **Alerts** (firing / silenced) |
| http://127.0.0.1:9100/metrics | Raw node_exporter (optional) |

Default Grafana login: `admin` / `admin` (or value from `.env`).

---

## 4. How alerting works (data path)

1. **DCGM** exposes metrics (e.g. `DCGM_FI_DEV_GPU_UTIL`, `DCGM_FI_DEV_GPU_TEMP`).
2. **Prometheus** scrapes every **15s** and evaluates **rules** in `prometheus/rules/gpu_alerts.yml`.
3. When a rule condition is true for the **`for`** duration, Prometheus sends the alert to **Alertmanager**.
4. **Alertmanager** groups, deduplicates, and displays alerts (this stack uses the default **receiver** with no external webhook).

### 4.1 Why Grafana → Alerting → Alert rules says “No rules”

That page lists **Grafana-managed** rules only. This stack stores rules in **Prometheus** (`gpu_alerts.yml`), so the Grafana rule list stays empty — **this is expected**. See [GRAFANA_ALERTING_CLARIFICATION.md](GRAFANA_ALERTING_CLARIFICATION.md) and the Grafana dashboard **“GPU — Alerts & rule locations”** (`gpu-obs-alerts-hub`) for quick links.

**See firing alerts:**

- **Prometheus** → **Alerts** (http://127.0.0.1:9091/alerts): pending / firing per rule.
- **Alertmanager** → **/#/alerts**: grouped alerts, **Silence** for testing.

---

## 5. Alert rules (reference)

| Alert | Severity | Condition | Purpose |
|-------|----------|-----------|---------|
| `GPULoadDetected` | info | `GPU_UTIL > 20%` for **45s** | **Load demo** — fires when you run the GPU load script |
| `GPUHighTemperature` | warning | `GPU_TEMP > 80°C` for **2m** | Thermal risk |
| `GPUHighFrameBufferUse` | warning | VRAM **> 90%** for **2m** | OOM risk |
| `GPUXIDHardwareError` | critical | XID **increase** in 5m **> 0** | Driver / hardware fault |

Edit rules in `prometheus/rules/gpu_alerts.yml`, then reload Prometheus:

```bash
docker compose exec prometheus wget -qO- --post-data= http://127.0.0.1:9090/-/reload
```

---

## 6. Test scenarios

### Scenario A — Exercise the alert pipeline (recommended first)

1. Open **Alertmanager** (http://127.0.0.1:9093) — should show **no** alerts (or only idle state).
2. On the **GPU host** (with PyTorch CUDA installed), run:

   ```bash
   python3 scripts/gpu_load_demo.py --seconds 90
   ```

3. After **~45–60 seconds** of sustained load, open:
   - Prometheus → **Alerts** — `GPULoadDetected` should go to **Firing**.
   - Alertmanager — same alert appears under **Grouped alerts**.

4. Stop the script; within **1–2 scrape intervals**, the alert returns to **inactive** (resolved).

**If nothing fires:** lower the threshold temporarily in `gpu_alerts.yml` (e.g. `> 10` instead of `> 20`) and reload Prometheus.

### Scenario B — Watch metrics while loading

1. Grafana → **Explore** → datasource **Prometheus**.
2. Query: `DCGM_FI_DEV_GPU_UTIL`
3. Run **Scenario A** load in parallel — graph should rise.

### Scenario C — Thermal warning (optional)

Requires sustained heavy load and cooling conditions. If **GPU temp** stays above **80°C** for **2 minutes**, `GPUHighTemperature` fires.  
**Caution:** do not thermal-throttle production shared systems without approval.

### Scenario D — VRAM pressure (optional)

Run a workload that allocates most of VRAM (large tensors, or Isaac Sim / training). When **used / (used+free) > 90%** for 2 minutes, `GPUHighFrameBufferUse` fires.

### Scenario E — XID errors (not artificially recommended)

`GPUXIDHardwareError` fires on **non-zero XID** increase. Normally **should stay silent**. If it fires, treat as real hardware/driver investigation (`dmesg`, `nvidia-bug-report`).

### Scenario F — Host metrics (node_exporter)

In Grafana Explore, try:

```promql
100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[2m])) * 100)
```

Confirms **host** CPU load alongside **GPU** metrics.

---

## 7. Troubleshooting

| Symptom | Check |
|---------|--------|
| No DCGM metrics | `docker compose logs dcgm-exporter` — GPU visible? `nvidia-ctk` configured? |
| **Prometheus /alerts and /rules are completely blank** | See **§7.1** below — usually wrong process on :9091, bad rule file, or need reload. |
| Alerts never reach Alertmanager | Prometheus **Status → Configuration** — `alertmanagers` block; Alertmanager healthy on 9093 |
| Grafana has no Alertmanager datasource | **Connections → Data sources** — import from `grafana/provisioning/datasources/alertmanager.yml` |
| `GPULoadDetected` never fires | Increase duration or lower threshold; confirm DCGM shows util > 20%: Explore `DCGM_FI_DEV_GPU_UTIL` |

### 7.1 Prometheus Alerts / Rules pages are empty

1. **Confirm you are hitting the `gpu-obs` Prometheus container** (not another Prometheus on the host):

   ```bash
   curl -s http://127.0.0.1:9091/api/v1/status/buildinfo
   docker compose ps prometheus
   ```

   If something else owns port **9091**, stop it or change the published port in `docker-compose.yml`.

2. **Confirm rules are mounted inside the container:**

   ```bash
   docker compose exec prometheus ls -la /etc/prometheus/rules/
   docker compose exec prometheus cat /etc/prometheus/rules/gpu_alerts.yml | head
   ```

3. **Check Prometheus logs for rule-load errors:**

   ```bash
   docker compose logs prometheus 2>&1 | tail -50
   ```

   Invalid YAML, bad `for:` duration (e.g. `for: 0m`), or glob issues can prevent **any** rules from loading.

4. **Permission denied inside the container** — Prometheus and Alertmanager run as non-root. If host directories `prometheus/rules/` or `alertmanager/` are mode `770`, the container cannot **traverse** the directory and rules stay empty; Alertmanager may **restart in a loop**. Fix from the repo root:

   ```bash
   bash scripts/fix_bind_mount_permissions.sh
   docker compose restart prometheus alertmanager
   ```

5. **Reload config after fixing files:**

   ```bash
   docker compose exec prometheus wget -qO- --post-data= http://127.0.0.1:9090/-/reload
   ```

6. **API check** — should list non-empty `groups`:

   ```bash
   curl -s http://127.0.0.1:9091/api/v1/rules | head -c 800
   ```

---

## 8. Files to read next

- [dashboard-spec.md](dashboard-spec.md) — panel and threshold **rationale**
- [MONITORING_REVIEW_AND_PLAN.md](MONITORING_REVIEW_AND_PLAN.md) — roadmap (Thanos, TLS, etc.)
- [../README.md](../README.md) — ports and image versions

---

## 9. Safety and production notes

- Default Grafana allows **anonymous Viewer** — fine for a lab VM; **disable** for shared clusters.
- This stack **does not** ship Slack/PagerDuty by default; add `receivers` in `alertmanager/alertmanager.yml` for real on-call.
- **15-day** Prometheus retention — increase or add `remote_write` for long-term SLOs.
