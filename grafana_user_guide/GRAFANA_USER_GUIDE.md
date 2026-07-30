# GPU + Host Observability: Grafana User Guide

**Purpose:** I wrote this as a **step-by-step visual walkthrough** of what I see in Grafana when I use a production-style GPU observability stack: **NVIDIA DCGM** metrics on-GPU, **node_exporter** for host context, and **Prometheus-evaluated alert rules** surfaced in Grafana. I use it myself as a map from login through dashboards to alerting, and I share it with anyone writing runbooks on the same stack.

**Stack reference:** I deployed the setup that produced these screenshots using **DCGM exporter → Prometheus (rules) → Alertmanager + Grafana**, with **node_exporter** for CPU, memory, disk, and network context. I provision the dashboard and datasources from repository configuration rather than one-off UI setup. For install, ports, and verification commands, I keep the details in this repository’s [README](../README.md).

**Environment notes:** I captured these screenshots from my live deployment (Grafana dark theme, **Last 1 hour** time range). What I see in each panel reflects the workload and hardware state at capture time. For example, some specialized DCGM panels show “No data” when the GPU is idle; I still use thermal and power panels to confirm the pipeline is healthy.

---

## Table of contents

1. [I open Grafana and land on Home](#1-i-open-grafana-and-land-on-home)
2. [I use the navigation sidebar](#2-i-use-the-navigation-sidebar)
3. [I find the GPU + Host dashboard](#3-i-find-the-gpu--host-dashboard)
4. [I review compute and memory](#4-i-review-compute-and-memory)
5. [I review thermal, power, and clocks](#5-i-review-thermal-power-and-clocks)
6. [I review PCIe, NVLink, and ECC / errors](#6-i-review-pcie-nvlink-and-ecc--errors)
7. [I review host metrics (node_exporter)](#7-i-review-host-metrics-node_exporter)
8. [I open Alerting: overview](#8-i-open-alerting-overview)
9. [I open Alert rules (GPU groups from Prometheus)](#9-i-open-alert-rules-gpu-groups-from-prometheus)
10. [I inspect a critical GPU rule (example)](#10-i-inspect-a-critical-gpu-rule-example)
11. [I open Contact points](#11-i-open-contact-points)
12. [I open Notification policies (default routing)](#12-i-open-notification-policies-default-routing)
13. [I open Mute timings](#13-i-open-mute-timings)

---

## 1. I open Grafana and land on Home

After I sign in, Grafana **Home** shows **Welcome to Grafana** and quick access to recently used dashboards. I see the provisioned dashboard **GPU + Host (DCGM + node_exporter)** under **Recently viewed dashboards**, which tells me the dashboard is registered and I can open it without creating it in the UI first.

![Grafana Home welcome screen with GPU + Host dashboard in Recently viewed](./01-grafana-home-welcome.png)

**What I take away:** I did not have to create the dashboard manually during this session; it already appears in my recent list.

---

## 2. I use the navigation sidebar

I use the left sidebar as my main entry to **Dashboards**, **Alerting**, and the rest. It matches what I expect from Grafana Cloud and enterprise Grafana, so my runbook steps stay familiar.

![Grafana Home with left sidebar navigation highlighted](./02-grafana-home-sidebar-navigation.png)

**What I take away:** I can point others to the same menu paths (Home, Dashboards, Alerting) when I document procedures.

---

## 3. I find the GPU + Host dashboard

I open **Dashboards** from the sidebar to see the **browse** list. I find **GPU + Host (DCGM + node_exporter)** with tags (for example **gpu**, **dcgm**, **node-exporter**, **nvidia**), which I use to search and filter when I have many dashboards.

![Dashboards list with GPU + Host dashboard and tags](./03-dashboards-list-select-gpu-host.png)

**What I take away:** I can rely on tags to narrow the list instead of scrolling by name alone.

---

## 4. I review compute and memory

When I open the dashboard, I start with the **Compute** and **Memory** rows: GPU utilization, engine activity where exposed, encoder/decoder, framebuffer usage, and related DCGM-backed series. This is my first check for whether the GPU is doing work and how VRAM is being used.

![GPU + Host dashboard: Compute and Memory rows](./04-dashboard-compute-memory-rows.png)

**What I take away:** I get DCGM-backed detail beyond a single utilization percentage wherever the metrics exist.

---

## 5. I review thermal, power, and clocks

I scroll to **Thermal & Power** and **Clocks**: temperature, power draw, energy-style views where configured, and SM/memory clock behavior. I use these when I care about reliability, thermal headroom, and power envelope, not only raw utilization.

![GPU + Host dashboard: Thermal, Power, and Clocks](./05-dashboard-thermal-power-clocks.png)

**What I take away:** I pair utilization with thermal, power, and clock context in one place.

---

## 6. I review PCIe, NVLink, and ECC / errors

I look at **PCIe & NVLink** for link throughput and related counters where applicable, and **ECC & Errors** for health signals such as XID-oriented views and remapping indicators depending on what my scrape exposes. Together they help me separate “GPU busy” from “I/O or hardware health issues.”

![GPU + Host dashboard: PCIe, NVLink, ECC and errors](./06-dashboard-pcie-ecc-errors.png)

**What I take away:** I see bus/link behavior and error-class signals next to utilization, not buried in a separate tool.

---

## 7. I review host metrics (node_exporter)

The **Host (node_exporter)** row puts GPU metrics next to **system context**: CPU time by mode, memory available vs total, load average, network throughput, disk I/O by device, and filesystem free space. I use it to answer whether the host is starving the GPU or whether disk or network looks like the bottleneck.

![GPU + Host dashboard: Host node_exporter row](./07-dashboard-host-node-exporter.png)

**What I take away:** I can relate GPU activity to CPU, memory, I/O, and network on the same machine in one dashboard.

---

## 8. I open Alerting: overview

I open **Alerting** when I need a single place to see how rules, notification policies, and contact points fit together. The built-in **How it works** diagram reminds me of the path from query to notification.

![Grafana Alerting overview page](./08-alerting-overview.png)

**What I take away:** I know where to start when I configure or audit alerting inside Grafana.

---

## 9. I open Alert rules (GPU groups from Prometheus)

In **Alert rules** I see what the metrics backend evaluates. In my deployment, GPU-oriented groups from Prometheus rule files (paths referencing `gpu_alerts.yml`) show **Normal** when nothing is firing, which tells me my rules are loaded and visible here.

![Alert rules: GPU alert groups from Prometheus](./09-alert-rules-gpu-prometheus-groups.png)

**What I take away:** I distinguish these Prometheus-defined groups from alert rules I would create only inside Grafana’s rule editor.

---

## 10. I inspect a critical GPU rule (example)

When I expand a rule, for example **GPUXIDHardwareError**, I read the **evaluation query**, **labels** (e.g. severity), and **annotations** for runbook-style text. I treat this as my place to verify hardware-oriented alerts tied to the DCGM/Prometheus metrics path.

![Alert rule detail: GPUXIDHardwareError expanded](./10-alert-rule-gpuxid-hardware-error-detail.png)

**What I take away:** I can inspect PromQL, labels, and annotation text without leaving the Grafana UI.

---

## 11. I open Contact points

**Contact points** are where I decide *where* notifications go (email, Slack, webhooks, and so on). My screenshot shows the **Contact points** page and a default email-style entry. This is my usual starting point before I wire production routing.

![Alerting: Contact points](./11-contact-points-default-email.png)

**What I take away:** I attach email, chat, webhooks, and other destinations here.

---

## 12. I open Notification policies (default routing)

**Notification policies** define *how* alerts route to contact points. In the **Default policy** section I see my delivery target, grouping keys, and timing (batching and repeat behavior), which I tune when I care about noise and how often I get reminded.

![Alerting: Notification policies default routing](./12-notification-policies-default-routing.png)

**What I take away:** I configure routing separately from the rule definitions themselves.

---

## 13. I open Mute timings

Under the same Alerting area, **Mute timings** let me schedule suppression (for maintenance or noisy periods) without deleting my rules.

![Alerting: Notification policies Mute Timings tab](./13-notification-policies-mute-timings.png)

**What I take away:** I can silence notifications on a schedule and keep the underlying alert rules.

---

## Summary

Here is what I cover in this walkthrough:

| Area | What I walk through |
|------|---------------------|
| **Grafana navigation** | Home → Dashboards → live dashboard |
| **GPU metrics** | DCGM-backed rows: compute/memory, thermal/power/clocks, PCIe/NVLink, ECC/errors |
| **Host metrics** | node_exporter row for CPU, memory, load, network, disk, filesystem |
| **Alerting** | Overview, alert rules (including an example GPU rule), contact points, notification policies, mute timings |
| **Configuration** | How I provision the dashboard and tags; Prometheus-sourced rule files; more detail in the repo docs |

For **commands**, **ports**, **architecture**, and **alert test scenarios**, I use the [README](../README.md) and [Comprehensive monitoring guide](../docs/COMPREHENSIVE_MONITORING_GUIDE.md).

---

*Document version: 1.0 · Screenshots: numbered `01`–`13` in this directory · Stack I use: DCGM + Prometheus + Grafana + node_exporter*
