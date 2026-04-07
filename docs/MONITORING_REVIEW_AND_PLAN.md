# GPU monitoring — review (current state) and plan (employer-grade PoW)

Audience: portfolio / interview narrative for **GPU platform, HPC, and AI infrastructure** roles (e.g. NVIDIA-class expectations).

**Update:** Phases **2** (Alertmanager + Prometheus rules) and **3** (node_exporter) are **implemented** in this repo. Step-by-step testing: [COMPREHENSIVE_MONITORING_GUIDE.md](COMPREHENSIVE_MONITORING_GUIDE.md).

---

## Part A — What is already done

### A.1 `gpu-obs-quickstart` (primary PoW stack)

| Layer | Status | Notes |
|-------|--------|--------|
| **DCGM Exporter** | Done | Pinned image; GPU via NVIDIA Container Runtime; `SYS_ADMIN` for profiling metrics (SM Active). |
| **Prometheus** | Done | Scrapes `dcgm-exporter:9400`; 15-day retention; lifecycle reload enabled. |
| **Grafana** | Done | Provisioning + datasource + dashboard on disk; pinned version. |
| **Documentation** | Strong | [README](../README.md): bring-up, verification curls, SSH port-forward, Isaac Sim tie-in. |
| **Design spec** | Strong | [dashboard-spec.md](dashboard-spec.md): per-panel questions, PromQL, alert thresholds, XID playbook, Physical AI mapping. |

**Operational narrative you can already claim:** DCGM (not raw `nvidia-smi` polling), XID visibility, util vs SM Active interpretation, VRAM % for heterogeneous fleet, thermal headroom vs throttle.

### A.2 `services/monitoring/grafana/.../dcgm-gpu-dashboard.json`

Separate dashboard JSON: util, temp, power, FB used, 24h series, SM/mem clocks, GPU + memory junction temps. **No** `$gpu` templating in that file; **Prometheus** job relabels instance to `gpu-vm`.

Useful as a second artifact; **consolidate** on one “canonical” dashboard for GitHub to avoid confusion.

### A.3 `GPU_Observability/MOCKUP` (HTML / product design)

Product-style **Unified GPU Observability** mockups and **H200 NVL solution doc** — complements the live stack; good for “design + implementation” story in interviews.

### A.4 Drift to fix

- [README](../README.md) still says **“five panels”** while [gpu-overview.json](../grafana/dashboards/gpu-overview.json) describes a **broader** multi-row layout (“Comprehensive … grouped into … rows”). **Align README + dashboard title/description** so the repo reads as intentional.

---

## Part B — Gaps vs “comprehensive” / employer-grade

What a senior reviewer often looks for beyond a first dashboard:

| Gap | Why it matters |
|-----|----------------|
| **Alerting (Alertmanager + Prometheus rules)** | Dashboards **observe**; production stacks **act**. Your spec already defines thresholds — **codify them as rules**. |
| **Host context (`node_exporter`)** | GPU OOM and XIDs correlate with **host OOM**, **disk full**, **NIC errors**. Single-plane GPU view is incomplete at scale. |
| **Recording rules** | Stable PromQL for SLO-style queries (`avg_over_time`, error budgets). |
| **ECC / retired pages** | Datacenter GPUs: **SRAM / DRAM ECC** and remapping are standard health signals (fields exist in DCGM; exporter profile may need enabling). |
| **Power & clocks vs limits** | **Power cap**, **throttle reasons** (thermal vs power limit) — distinguishes “slow job” from “bad GPU.” |
| **NVLink / PCIe** (esp. H200 NVL) | Your [dashboard-spec](dashboard-spec.md) explicitly deferred NVLink panels — **high value** for this SKU. |
| **Runbooks in-repo** | One page: “Alert XID → drain node → `nvidia-bug-report.sh` → escalation” (you already sketched XID in the spec). |
| **CI / smoke test** | Script that asserts `up{job="dcgm"} == 1` and key metrics non-empty — proves repeatability. |

---

## Part C — Phased implementation plan

### Phase 1 — Solidify the story (low effort, high clarity)

1. **Reconcile README** with the actual **gpu-overview.json** (panel count, row structure, screenshot optional).
2. Add **`results/`** or **`docs/screenshots/`**: one Grafana screenshot + one `curl` snippet proving metrics (redacts hostnames if needed).
3. **Pin** `dcgm-exporter` field profile in Compose if you add custom `DCGM_EXPORTER_COLLECTORS` / CSV — document **why** (e.g. ECC, NVLink).

**Outcome:** Reviewers see one coherent artifact, not three divergent dashboards.

### Phase 2 — Alerting (medium effort, high signal)

1. Add **Alertmanager** service to [docker-compose.yml](../docker-compose.yml).
2. Add `prometheus/rules/*.yml` with rules already specified in [dashboard-spec.md](dashboard-spec.md): high temp, high VRAM %, **any XID increase**, optional sustained util without work (needs careful tuning).
3. Wire `alerting:` + `rule_files:` in [prometheus.yml](../prometheus/prometheus.yml).
4. Document **silence** / **test alert** flow in `docs/alerting.md`.

**Outcome:** “We don’t only graph — we **encode SRE thresholds** and can hook PagerDuty/Slack later.”

### Phase 3 — Host + GPU correlation (medium effort)

1. Add **`node_exporter`** (or Grafana Alloy / node exporter in same compose network).
2. Second Grafana row or linked dashboard: **CPU load**, **memory**, **disk free on `/data`**, **network** — minimal panels.
3. Optional: **Relabel** or **recording rule** combining `instance` for GPU and node.

**Outcome:** Demonstrates **full-node** debugging — expected for production GPU fleets.

### Phase 4 — Datacenter GPU depth (H200 NVL–specific PoW)

1. **NVLink throughput** panels (`DCGM_FI_DEV_NVLINK_*` as available for your exporter version) — multi-GPU if applicable.
2. **PCIe replay / link width** if exposed — useful for “GPU starved by host” cases.
3. **ECC**: aggregate **correctable** / **uncorrectable** (per exporter capabilities).
4. **Power**: `POWER_USAGE` vs **power limit** / throttle flags if available.

**Outcome:** Differentiates from generic “GPU util” repos; matches **NVIDIA datacenter** vocabulary.

### Phase 5 — Automation & portfolio polish

1. **`scripts/verify_stack.sh`**: `docker compose ps`, Prometheus targets UP, sample PromQL returns data.
2. **GitHub Actions** (optional): lint JSON dashboards, validate Prometheus rules with `promtool`.
3. Short **`docs/RUNBOOK.md`**: XID non-zero, thermal alert, VRAM alert — **three bullets each** (detect → confirm → mitigate).

**Outcome:** Hiring manager sees **operational maturity**, not only charts.

---

## Part D — What *not* to over-scope (yet)

| Item | Reason to defer |
|------|------------------|
| Thanos / long-term HA TSDB | High ops cost; not needed for PoW. |
| Loki / full logging | Valuable; second project once metrics+alerts are tight. |
| Kubernetes | Your story is strong on **bare VM + Compose**; K8s is a separate repo. |
| Multi-cluster federation | Add after single-site Alertmanager is done. |

---

## Part E — Suggested “employer one-liner”

> *“I shipped DCGM → Prometheus → Grafana on an H200 NVL VM with a spec-driven dashboard (util vs SM Active, VRAM %, thermal, XID), tied to Isaac Sim failure modes, and I’m extending it with Prometheus alert rules, Alertmanager, and host correlation — the same pattern NVIDIA uses in DCGM-based fleet monitoring.”*

---

## References (internal to this workspace)

- [README](../README.md) — quickstart  
- [dashboard-spec.md](dashboard-spec.md) — panel + threshold rationale  
- [isaac-sim-pow](../../isaac-sim-pow/README.md) — workload context  

---

*Document generated as a planning artifact; update checkboxes in-repo as phases complete.*
