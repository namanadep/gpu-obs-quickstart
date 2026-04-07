# GPU monitoring — current state and roadmap

**Status:** Phases **2** (Alertmanager + Prometheus rules) and **3** (node_exporter) are **implemented** in this repo. Step-by-step testing: [COMPREHENSIVE_MONITORING_GUIDE.md](COMPREHENSIVE_MONITORING_GUIDE.md).

---

## Part A — What is already done

### A.1 `gpu-obs-quickstart` (primary stack)

| Layer | Status | Notes |
|-------|--------|-------|
| **DCGM Exporter** | Done | Pinned image; GPU via NVIDIA Container Runtime; `SYS_ADMIN` for profiling metrics (SM Active). |
| **Prometheus** | Done | Scrapes `dcgm-exporter:9400`; 15-day retention; lifecycle reload enabled. |
| **Grafana** | Done | Provisioning + datasource + dashboard on disk; pinned version. |
| **Documentation** | Strong | [README](../README.md): bring-up, verification curls, SSH port-forward, Isaac Sim tie-in. |
| **Design spec** | Strong | [dashboard-spec.md](dashboard-spec.md): per-panel questions, PromQL, alert thresholds, XID playbook, Physical AI mapping. |

**Already covered:** DCGM (not raw `nvidia-smi` polling), XID visibility, util vs SM Active interpretation, VRAM % for heterogeneous fleet, thermal headroom vs throttle.

### A.2 `services/monitoring/grafana/.../dcgm-gpu-dashboard.json`

Separate dashboard JSON: util, temp, power, FB used, 24h series, SM/mem clocks, GPU + memory junction temps. **No** `$gpu` templating in that file; **Prometheus** job relabels instance to `gpu-vm`.

Useful as a second artifact; **consolidate** on one canonical dashboard in git to avoid confusion.

### A.3 `GPU_Observability/MOCKUP` (HTML / product design)

Product-style **Unified GPU Observability** mockups and **H200 NVL solution doc** — complements the live stack alongside implementation artifacts.

### A.4 Drift to fix

- [README](../README.md) still says **“five panels”** while [gpu-overview.json](../grafana/dashboards/gpu-overview.json) describes a **broader** multi-row layout (“Comprehensive … grouped into … rows”). **Align README + dashboard title/description** so documentation matches the JSON.

---

## Part B — Gaps vs production-style comprehensive monitoring

Common next steps beyond a first dashboard:

| Gap | Why it matters |
|-----|----------------|
| **Alerting (Alertmanager + Prometheus rules)** | Dashboards **observe**; production stacks **act**. Thresholds in the spec are **codified as rules** (done in this repo). |
| **Host context (`node_exporter`)** | GPU OOM and XIDs correlate with **host OOM**, **disk full**, **NIC errors**. Single-plane GPU view is incomplete at scale (node_exporter row added here). |
| **Recording rules** | Stable PromQL for SLO-style queries (`avg_over_time`, error budgets). |
| **ECC / retired pages** | Datacenter GPUs: **SRAM / DRAM ECC** and remapping are standard health signals (fields exist in DCGM; exporter profile may need enabling). |
| **Power & clocks vs limits** | **Power cap**, **throttle reasons** (thermal vs power limit) — distinguishes “slow job” from “bad GPU.” |
| **NVLink / PCIe** (esp. H200 NVL) | [dashboard-spec](dashboard-spec.md) may defer NVLink panels — **high value** for this SKU. |
| **Runbooks in-repo** | One page: “Alert XID → drain node → `nvidia-bug-report.sh` → escalation” (XID sketched in the spec). |
| **CI / smoke test** | Script that asserts `up{job="dcgm"} == 1` and key metrics non-empty — repeatability gate. |

---

## Part C — Phased implementation plan

### Phase 1 — Documentation alignment (low effort, high clarity)

1. **Reconcile README** with the actual **gpu-overview.json** (panel count, row structure, screenshot optional).
2. Add **`results/`** or **`docs/screenshots/`**: one Grafana screenshot + one `curl` snippet proving metrics (redact hostnames if needed).
3. **Pin** `dcgm-exporter` field profile in Compose if you add custom `DCGM_EXPORTER_COLLECTORS` / CSV — document **why** (e.g. ECC, NVLink).

**Outcome:** One coherent primary dashboard story, not multiple divergent JSON files.

### Phase 2 — Alerting (implemented)

1. **Alertmanager** in [docker-compose.yml](../docker-compose.yml).  
2. `prometheus/rules/*.yml` with rules from [dashboard-spec.md](dashboard-spec.md): high temp, high VRAM %, **any XID increase**, optional sustained util (tune carefully).  
3. `alerting:` + `rule_files:` in [prometheus.yml](../prometheus/prometheus.yml).  
4. Silence / test alert flow documented in [COMPREHENSIVE_MONITORING_GUIDE.md](COMPREHENSIVE_MONITORING_GUIDE.md).

**Outcome:** Graphs plus **encoded thresholds**; PagerDuty/Slack can be wired later.

### Phase 3 — Host + GPU correlation (implemented)

1. **`node_exporter`** on the compose network.  
2. Grafana row: **CPU load**, **memory**, **disk**, **network** — minimal panels.  
3. Optional: **relabel** or **recording rule** aligning `instance` for GPU and node.

**Outcome:** **Full-node** debugging alongside GPU series.

### Phase 4 — Datacenter GPU depth (H200 NVL)

1. **NVLink throughput** panels (`DCGM_FI_DEV_NVLINK_*` as available for your exporter version) — multi-GPU if applicable.  
2. **PCIe replay / link width** if exposed — useful for “GPU starved by host” cases.  
3. **ECC**: aggregate **correctable** / **uncorrectable** (per exporter capabilities).  
4. **Power**: `POWER_USAGE` vs **power limit** / throttle flags if available.

**Outcome:** Depth beyond generic “GPU util” dashboards; aligns with **NVIDIA datacenter** field vocabulary.

### Phase 5 — Automation and polish

1. **`scripts/verify_stack.sh`**: `docker compose ps`, Prometheus targets UP, sample PromQL returns data.  
2. **GitHub Actions** (optional): lint JSON dashboards, validate Prometheus rules with `promtool`.  
3. Short **`docs/RUNBOOK.md`**: XID non-zero, thermal alert, VRAM alert — **three bullets each** (detect → confirm → mitigate).

**Outcome:** Repeatable checks and runbook-style responses, not only charts.

---

## Part D — What *not* to over-scope (yet)

| Item | Reason to defer |
|------|------------------|
| Thanos / long-term HA TSDB | High ops cost; not required for this VM-scoped quickstart. |
| Loki / full logging | Valuable; separate increment once metrics+alerts are stable. |
| Kubernetes | This repo targets **bare VM + Compose**; Kubernetes is a different deployment shape. |
| Multi-cluster federation | Add after single-site Alertmanager is solid. |

---

## Summary (technical)

Stack pattern: **DCGM → Prometheus → Alertmanager + Grafana**, with **node_exporter** for host context, **spec-driven** dashboard JSON, and **Prometheus-native** alert rules — the same architectural pattern used in many DCGM-based fleet deployments.

---

## References (internal to this workspace)

- [README](../README.md) — quickstart  
- [dashboard-spec.md](dashboard-spec.md) — panel + threshold rationale  
- [isaac-sim-pow](../../isaac-sim-pow/README.md) — workload context  

---

*Planning artifact; update as phases complete.*
