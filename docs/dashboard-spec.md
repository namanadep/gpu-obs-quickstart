# GPU Overview Dashboard — Design Specification

**Dashboard:** GPU Overview (`gpu-obs-overview-v1`)  
**Stack:** DCGM Exporter → Prometheus → Grafana  
**Scope:** Single GPU VM, all attached NVIDIA GPUs  
**Target workload:** Compute-intensive jobs — robot learning, synthetic data generation, LLM inference (Isaac Sim / Physical AI context)

---

## Purpose

Answer five operational questions about a GPU at a glance, without login, within 30 seconds of opening the browser. Each panel maps to one question. The dashboard is not a debugging tool — it is a health signal.

---

## Why DCGM over `nvidia-smi` polling

| Capability | DCGM Exporter | nvidia-smi textfile |
|------------|--------------|-------------------|
| XID hardware error events | ✅ native | ❌ not available |
| SM-level occupancy metrics | ✅ via profiling counters | ❌ not available |
| ECC / SRAM error counts | ✅ | ❌ |
| Per-process metrics | ✅ | partial |
| Polling overhead | Low (daemon; push model) | Higher (exec per interval) |
| NVIDIA Container Runtime req. | Yes (`SYS_ADMIN` cap) | No |

XID errors and SM Active are the two metrics that justify DCGM specifically. Everything else could be approximated with nvidia-smi.

---

## Panel specifications

### Panel 1 — GPU Utilization

| Field | Value |
|-------|-------|
| Metric | `DCGM_FI_DEV_GPU_UTIL` |
| PromQL | `DCGM_FI_DEV_GPU_UTIL{gpu=~"$gpu"}` |
| Unit | percent (0–100) |
| Type | Time series |
| **Question** | **Is the GPU actually computing?** |
| Alert threshold | > 90 % sustained for 5 min |
| Threshold rationale | Sustained 100 % with no SM Active (panel 4) = GPU stalled, not working. Sustained 90 %+ with high SM Active = healthy saturation. |

**Design note:** Utilization alone is misleading. A GPU stalled on a memory barrier reports high utilization. Always read panels 1 and 4 together.

---

### Panel 2 — Frame Buffer Memory Used %

| Field | Value |
|-------|-------|
| Metrics | `DCGM_FI_DEV_FB_USED`, `DCGM_FI_DEV_FB_FREE` |
| PromQL | `100 * FB_USED / (FB_USED + FB_FREE)` |
| Unit | percent (0–100) |
| Type | Time series |
| **Question** | **Are we approaching out-of-memory?** |
| Alert threshold | > 90 % used |
| Threshold rationale | The last 10 % of VRAM is consumed non-linearly by framework allocators (PyTorch caching allocator, USD stage buffers). At 90 % the next large tensor or scene load has a meaningful probability of triggering CUDA OOM. |

**Why not show raw MiB?** Percentage generalises across GPU models (H100 80 GB vs H200 141 GB vs future SKUs). Raw MiB panels become stale when the fleet is heterogeneous.

---

### Panel 3 — Temperature

| Field | Value |
|-------|-------|
| Metric | `DCGM_FI_DEV_GPU_TEMP` |
| PromQL | `DCGM_FI_DEV_GPU_TEMP{gpu=~"$gpu"}` |
| Unit | Celsius |
| Type | Time series with threshold line |
| **Question** | **Is thermal throttling imminent?** |
| Alert threshold | > 80 °C |
| Threshold rationale | NVIDIA H100/H200 SXM GPUs begin reducing SM clocks at approximately 83 °C (power/thermal limit). An 80 °C alert gives ~3 min lead time at typical heat ramp rates in a well-ventilated rack. |

**Threshold line in panel:** A horizontal reference line is rendered at 83 °C (the documented throttle onset for H100/H200 SXM) so operators can visually gauge margin without memorising the number.

---

### Panel 4 — SM Active

| Field | Value |
|-------|-------|
| Metric | `DCGM_FI_DEV_SM_ACTIVE` |
| PromQL | `DCGM_FI_DEV_SM_ACTIVE{gpu=~"$gpu"}` |
| Unit | percent (0–100) |
| Type | Time series |
| **Question** | **Is high utilization real compute, or memory-bound stalls?** |
| Alert threshold | None (diagnostic panel) |

**Interpretation matrix:**

| GPU Util | SM Active | Diagnosis |
|----------|-----------|-----------|
| High | High | Genuine compute saturation — expected during RL training |
| High | Low | GPU is occupied but SMs are stalled (memory bandwidth bound, or waiting on host) |
| Low | Low | GPU is idle — job not running, or very bursty workload |
| Low | High | Transient: job ramping up or winding down |

**Why this panel is the differentiator:** Utilization is the most-watched GPU metric, but it answers the wrong question for physics simulation. A scene with thousands of articulated robot bodies can saturate utilization while SMs stall on scattered memory reads. SM Active reveals this; utilization hides it.

---

### Panel 5 — XID Errors

| Field | Value |
|-------|-------|
| Metric | `DCGM_FI_DEV_XID_ERRORS` |
| PromQL | `increase(DCGM_FI_DEV_XID_ERRORS{gpu=~"$gpu"}[5m])` |
| Unit | count (integer) |
| Type | Stat (colour: green = 0, red ≥ 1) |
| **Question** | **Any hardware or driver faults?** |
| Alert threshold | ≥ 1 event (any non-zero = page-on-call) |

**Common XID codes and meaning:**

| XID | Common cause | Severity |
|-----|-------------|----------|
| 13 | Graphics engine exception | High — usually precedes crash |
| 45 | Pre-emptive channel reset | Medium — driver recovered; check for recurrence |
| 48 | DBE (double bit ECC error) | High — memory cell failure; escalate |
| 63 | Row remapping failure | High — ECC remapping table exhausted |
| 79 | GPU engine stall | High — unrecoverable; reboot required |

**Why stat, not time series:** XID events should be zero. A time series of zeros is noise. A stat panel that turns red on any event is immediately actionable — no need to scan a chart for anomalies.

**Operational procedure on non-zero:** run `nvidia-bug-report.sh`, capture `dmesg | grep NVRM`, and file with NVIDIA enterprise support including the XID code.

---

## Physical AI connection

These five metrics directly map to failure modes in Isaac Sim robot learning workloads:

| Failure mode | Panel | Signal |
|-------------|-------|--------|
| Silent training divergence from hardware fault | XID Errors | Non-zero → suspect hardware, not policy |
| CUDA OOM mid-episode (crashes env reset) | Memory % | Approaching 90 % before OOM |
| Thermal throttle slowing sim wall-clock | Temperature | Approaching 80 °C |
| Memory-bandwidth-bound scene not compute-limited | SM Active vs Util | High util, low SM active |
| Idle GPU wasting reservation cost | Utilization | Sustained low during "training" |

---

## What is deliberately excluded

| Omission | Rationale | Where to add if needed |
|----------|-----------|----------------------|
| **AlertManager** | Increases bring-up time; out of 30-min scope | Add `alertmanager` service to compose; add `rule_files:` to `prometheus.yml`; see §Extension Points |
| **`node_exporter`** | CPU, disk, network are host-level concerns; this dashboard is GPU-focused | Add as a fourth Compose service; add a second job to `prometheus.yml` |
| **Multi-host federation** | Single-VM quickstart | See §Extension Points: Prometheus federation or remote_write to a central instance |
| **NVLink / NVSwitch metrics** | H200 NVL has NVLink; multi-GPU topology metrics require separate DCGM field IDs | Add `DCGM_FI_DEV_NVLINK_BANDWIDTH_TX/RX` to a sixth panel |
| **TLS / auth hardening** | Local VM bring-up; anon viewer is acceptable | Set `GF_AUTH_ANONYMOUS_ENABLED=false`; configure reverse proxy with TLS termination |
| **Persistence (long-term TSDB)** | 15-day retention is enough for a development VM | Add Thanos or Prometheus remote_write to object storage for multi-month retention |

---

## Extension points

### Add AlertManager (recommended next step)

```yaml
# docker-compose.yml addition
alertmanager:
  image: prom/alertmanager:v0.27.0
  volumes:
    - ./alertmanager/alertmanager.yml:/etc/alertmanager/alertmanager.yml:ro
  ports:
    - "9093:9093"
  networks:
    - obs-net
```

```yaml
# prometheus.yml additions
alerting:
  alertmanagers:
    - static_configs:
        - targets: ['alertmanager:9093']

rule_files:
  - /etc/prometheus/rules/*.yml
```

Example rule matching this dashboard's thresholds:

```yaml
# prometheus/rules/gpu.yml
groups:
  - name: gpu
    rules:
      - alert: GPUHighTemperature
        expr: DCGM_FI_DEV_GPU_TEMP > 80
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "GPU {{ $labels.gpu }} temperature {{ $value }}°C approaching throttle"

      - alert: GPUXIDError
        expr: increase(DCGM_FI_DEV_XID_ERRORS[5m]) > 0
        for: 0m
        labels:
          severity: critical
        annotations:
          summary: "GPU {{ $labels.gpu }} XID error detected"
```

### Add NVLink bandwidth (for H200 NVL multi-GPU)

Add to `gpu-overview.json` panels array — requires DCGM profiling counters enabled:

```
DCGM_FI_DEV_NVLINK_BANDWIDTH_TX  (field ID 409)
DCGM_FI_DEV_NVLINK_BANDWIDTH_RX  (field ID 410)
```

### Scale to multiple hosts

Add a second scrape job in `prometheus.yml`:

```yaml
- job_name: dcgm-host2
  static_configs:
    - targets: ['<host2-ip>:9400']
  relabel_configs:
    - source_labels: [__address__]
      target_label: instance
      replacement: 'host2'
```

The `$gpu` template variable will automatically populate with GPUs from all hosts.

---

## References

- [DCGM Exporter — NVIDIA docs](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-exporter.html)
- [DCGM field IDs reference](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html)
- [Prometheus data model](https://prometheus.io/docs/concepts/data_model/)
- [Grafana provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/)
- [NVIDIA XID error reference](https://docs.nvidia.com/deploy/xid-errors/index.html)
