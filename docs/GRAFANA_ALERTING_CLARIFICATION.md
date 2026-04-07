# Why Grafana shows “No rules” under Alerting → Alert rules

Grafana’s **Alerting → Alert rules** page lists **Grafana-managed** alert rules — definitions stored in Grafana’s database (or provisioned via Grafana’s own alerting API).

This repository uses **Prometheus-native alerting** instead:

| Component | Role |
|-----------|------|
| `prometheus/rules/gpu_alerts.yml` | **Rule definitions** (PromQL + `for` + labels) |
| **Prometheus** | Evaluates rules every `evaluation_interval` and sends firing alerts to Alertmanager |
| **Alertmanager** | Groups, deduplicates, and displays **active** alerts |

So it is **expected** that **Alerting → Alert rules** is empty: you did not create Grafana-managed rules, and we did **not** duplicate the same logic in Grafana’s UI (avoids two sources of truth).

---

## Where to look instead

| UI | URL (default port-forwards) | What you see |
|----|-------------------------------|--------------|
| **Prometheus → Alerts** | http://127.0.0.1:9091/alerts | Each rule + **Pending** / **Firing** |
| **Prometheus → Rules** | http://127.0.0.1:9091/rules | Raw rule groups |
| **Alertmanager** | http://127.0.0.1:9093/#/alerts | Firing alerts after routing |

There is also a Grafana dashboard **“GPU — Alerts & rule locations”** (`gpu-obs-alerts-hub`) with the same links in-app.

---

## Optional: Grafana-managed rules later

If you need rules to appear under **Alerting → Alert rules** (e.g. for a single UI demo), you can:

1. **Provision Grafana Unified Alerting** rules that mirror the same PromQL (duplicated maintenance), or  
2. Use **Grafana Mimir** / remote ruler API (out of scope for this quickstart).

For portfolio / PoW, **Prometheus + Alertmanager** is the standard datacenter pattern and is sufficient.
