#!/usr/bin/env python3
"""
Generate a formatted Excel workbook documenting all metrics
monitored by the gpu-obs-quickstart stack.

Sheets:
  1. Summary          — stack overview, port map
  2. DCGM GPU Metrics — all 24 DCGM fields with live values
  3. Node Exporter    — all host metrics grouped by subsystem
  4. Alert Rules      — Prometheus alert rules in the stack
  5. Grafana Panels   — dashboard panels and their PromQL

Usage:
  python3 scripts/generate_metrics_excel.py
  # Writes: gpu-observability-metrics.xlsx
"""

from openpyxl import Workbook
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
import datetime

OUT = "gpu-observability-metrics.xlsx"

# ── Palette ────────────────────────────────────────────────────────────────────
NVIDIA_GREEN  = "76B900"
DARK_GRAY     = "1A1A1A"
MID_GRAY      = "2D2D2D"
LIGHT_GRAY    = "F5F5F5"
WHITE         = "FFFFFF"
HEADER_BLUE   = "1F3864"
ROW_ALT       = "EBF3FB"
ROW_BASE      = "FFFFFF"
ORANGE        = "E67E22"
RED           = "C0392B"
GREEN         = "27AE60"
YELLOW        = "F39C12"
TEAL          = "117A8B"
PURPLE        = "6F42C1"

def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)

def font(bold=False, color=WHITE, size=11, italic=False):
    return Font(bold=bold, color=color, size=size, italic=italic, name="Calibri")

def center():
    return Alignment(horizontal="center", vertical="center", wrap_text=True)

def left():
    return Alignment(horizontal="left", vertical="center", wrap_text=True)

def thin_border():
    s = Side(style="thin", color="CCCCCC")
    return Border(left=s, right=s, top=s, bottom=s)

def write_header_row(ws, row_num, cols, bg=HEADER_BLUE, fg=WHITE, size=10):
    for c, label in enumerate(cols, 1):
        cell = ws.cell(row=row_num, column=c, value=label)
        cell.fill = fill(bg)
        cell.font = font(bold=True, color=fg, size=size)
        cell.alignment = center()
        cell.border = thin_border()

def write_cell(ws, row, col, value, bg=None, fg=DARK_GRAY, bold=False,
               align="left", size=10, italic=False):
    cell = ws.cell(row=row, column=col, value=value)
    if bg:
        cell.fill = fill(bg)
    cell.font = Font(bold=bold, color=fg, size=size, italic=italic, name="Calibri")
    cell.alignment = left() if align == "left" else center()
    cell.border = thin_border()
    return cell

def set_col_widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

def freeze(ws, cell="A2"):
    ws.freeze_panes = cell

def sheet_title(ws, title, subtitle, ncols):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c = ws.cell(row=1, column=1, value=title)
    c.fill = fill(DARK_GRAY)
    c.font = Font(bold=True, color=NVIDIA_GREEN, size=16, name="Calibri")
    c.alignment = center()

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.fill = fill(MID_GRAY)
    c2.font = Font(bold=False, color=WHITE, size=10, italic=True, name="Calibri")
    c2.alignment = center()
    ws.row_dimensions[1].height = 32
    ws.row_dimensions[2].height = 20
    return 3   # next row

wb = Workbook()

# ══════════════════════════════════════════════════════════════════════════════
# SHEET 1 — Summary
# ══════════════════════════════════════════════════════════════════════════════
ws = wb.active
ws.title = "Summary"
ws.sheet_view.showGridLines = False

r = sheet_title(ws, "GPU Observability Quickstart — Monitoring Stack",
                f"Generated {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} UTC  |  Host: NVIDIA H200 NVL",
                ncols=5)

# Stack table
ws.row_dimensions[r].height = 6
r += 1
write_header_row(ws, r, ["Service", "Docker Image", "Host Port", "Internal Port", "Role"], HEADER_BLUE)
r += 1
services = [
    ("dcgm-exporter", "nvcr.io/nvidia/k8s/dcgm-exporter:3.3.8-3.6.0-ubuntu22.04", "— (internal)", "9400", "GPU metrics scrape target"),
    ("prometheus",    "prom/prometheus:v2.52.0",                                    "9091",           "9090", "Metrics store + alert evaluation"),
    ("alertmanager",  "prom/alertmanager:v0.27.0",                                  "9093",           "9093", "Alert routing & deduplication UI"),
    ("grafana",       "grafana/grafana:10.4.3",                                     "3002",           "3000", "Dashboards & visualisation"),
    ("node-exporter", "quay.io/prometheus/node-exporter:v1.8.2",                   "9100",           "9100", "Host CPU / memory / disk / network"),
]
palette = [TEAL, HEADER_BLUE, ORANGE, NVIDIA_GREEN, PURPLE]
for i, (svc, img, hport, iport, role) in enumerate(services):
    bg = palette[i % len(palette)]
    for c, val in enumerate([svc, img, hport, iport, role], 1):
        write_cell(ws, r, c, val, bg=bg if c == 1 else (ROW_ALT if i%2 else ROW_BASE),
                   fg=WHITE if c == 1 else DARK_GRAY,
                   bold=(c == 1), size=10)
    r += 1

r += 1
write_header_row(ws, r, ["URL (via SSH tunnel)", "Purpose", "", "", ""], HEADER_BLUE)
r += 1
urls = [
    ("http://127.0.0.1:3002",          "Grafana — GPU Overview dashboard"),
    ("http://127.0.0.1:9091/alerts",   "Prometheus — firing alert rules"),
    ("http://127.0.0.1:9093",          "Alertmanager — grouped alerts"),
    ("http://127.0.0.1:9091/graph",    "Prometheus — ad-hoc PromQL explorer"),
    ("http://127.0.0.1:9100/metrics",  "node_exporter — raw host metrics"),
    ("http://127.0.0.1:9400/metrics",  "DCGM — raw GPU metrics (internal; use exec)"),
]
for i, (url, purpose) in enumerate(urls):
    bg = ROW_ALT if i % 2 else ROW_BASE
    write_cell(ws, r, 1, url, bg=bg, fg="0563C1", bold=False, size=10)
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    write_cell(ws, r, 2, purpose, bg=bg, size=10)
    r += 1

r += 1
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
note = ws.cell(row=r, column=1,
    value="SSH tunnel: ssh -L 3002:127.0.0.1:3002 -L 9091:127.0.0.1:9091 -L 9093:127.0.0.1:9093 gpu-vm")
note.fill = fill("FFF3CD")
note.font = Font(italic=True, size=9, color="856404", name="Calibri")
note.alignment = left()

set_col_widths(ws, [22, 58, 14, 14, 42])
freeze(ws, "A4")

# ══════════════════════════════════════════════════════════════════════════════
# SHEET 2 — DCGM GPU Metrics
# ══════════════════════════════════════════════════════════════════════════════
ws2 = wb.create_sheet("DCGM GPU Metrics")
ws2.sheet_view.showGridLines = False

r = sheet_title(ws2,
    "DCGM GPU Metrics  —  NVIDIA H200 NVL (GPU 0)",
    "Source: dcgm-exporter:9400/metrics  |  Scrape interval: 15s  |  24 metrics active",
    ncols=7)

write_header_row(ws2, r,
    ["#", "Metric Name", "Category", "Unit", "Description", "Live Value", "Alert Threshold"],
    HEADER_BLUE)
r += 1

# category → color
cat_colors = {
    "Compute":      "1ABC9C",
    "Memory":       "2980B9",
    "Thermal":      "E74C3C",
    "Power":        "E67E22",
    "Clock":        "8E44AD",
    "PCIe":         "16A085",
    "NVLink":       "D35400",
    "ECC / Errors": "C0392B",
    "vGPU":         "7F8C8D",
    "Profiling":    "27AE60",
}

dcgm_metrics = [
    # (metric_name, category, unit, description, live_value, alert_threshold)
    ("DCGM_FI_DEV_GPU_UTIL",                "Compute",      "%",       "GPU compute utilization — % of time ≥1 kernel was executing",                   "0",         "> 90% for 5 min"),
    ("DCGM_FI_PROF_GR_ENGINE_ACTIVE",       "Profiling",    "ratio",   "Fraction of time graphics/compute engine active (more precise than GPU_UTIL)",  "0.000",     "—"),
    ("DCGM_FI_PROF_PIPE_TENSOR_ACTIVE",     "Profiling",    "ratio",   "Fraction of cycles Tensor Cores (HMMA) were active — key for RL training",      "0.000",     "—"),
    ("DCGM_FI_PROF_DRAM_ACTIVE",            "Profiling",    "ratio",   "Fraction of cycles HBM interface was active (sending or receiving data)",        "0.000004",  "—"),
    ("DCGM_FI_DEV_ENC_UTIL",                "Compute",      "%",       "NVENC hardware video encoder utilization",                                       "0",         "—"),
    ("DCGM_FI_DEV_DEC_UTIL",                "Compute",      "%",       "NVDEC hardware video decoder utilization",                                       "0",         "—"),
    ("DCGM_FI_DEV_MEM_COPY_UTIL",           "Compute",      "%",       "Memory copy engine (DMA) utilization",                                          "0",         "—"),

    ("DCGM_FI_DEV_FB_USED",                 "Memory",       "MiB",     "Frame buffer (VRAM/HBM) currently used",                                        "0",         "Derived: >90% of total"),
    ("DCGM_FI_DEV_FB_FREE",                 "Memory",       "MiB",     "Frame buffer (VRAM/HBM) currently free — H200 NVL total ≈ 143,182 MiB",        "143182",    "Derived: <10% free"),

    ("DCGM_FI_DEV_GPU_TEMP",                "Thermal",      "°C",      "GPU die temperature — H200 throttles at ~83 °C",                                "40",        "> 80 °C"),
    ("DCGM_FI_DEV_MEMORY_TEMP",             "Thermal",      "°C",      "HBM memory module temperature",                                                 "41",        "> 95 °C"),

    ("DCGM_FI_DEV_POWER_USAGE",             "Power",        "W",       "Instantaneous board power draw — H200 NVL TDP: 700 W",                         "75.0",      "> 630 W (90% TDP)"),
    ("DCGM_FI_DEV_TOTAL_ENERGY_CONSUMPTION","Power",        "mJ",      "Cumulative energy since driver load; use rate() for avg watts",                 "4.17e11",   "—"),

    ("DCGM_FI_DEV_SM_CLOCK",                "Clock",        "MHz",     "Current streaming multiprocessor clock — drop = throttle event",                "345",       "—"),
    ("DCGM_FI_DEV_MEM_CLOCK",               "Clock",        "MHz",     "Current HBM memory clock",                                                      "3201",      "—"),

    ("DCGM_FI_PROF_PCIE_TX_BYTES",          "PCIe",         "B/s",     "PCIe transmit rate (GPU→host) including protocol headers",                     "614228",    "—"),
    ("DCGM_FI_PROF_PCIE_RX_BYTES",          "PCIe",         "B/s",     "PCIe receive rate (host→GPU) including protocol headers",                      "18315",     "—"),
    ("DCGM_FI_DEV_PCIE_REPLAY_COUNTER",     "PCIe",         "count",   "Cumulative PCIe replay events — non-zero = link instability",                  "0",         "> 0"),

    ("DCGM_FI_DEV_NVLINK_BANDWIDTH_TOTAL",  "NVLink",       "count",   "Total NVLink bandwidth counters across all lanes",                              "0",         "—"),

    ("DCGM_FI_DEV_XID_ERRORS",              "ECC / Errors", "code",    "Last XID error code — 0 = no error. Common: 45 (reset), 48 (DBE), 79 (stall)", "0",         "Any > 0"),
    ("DCGM_FI_DEV_ROW_REMAP_FAILURE",       "ECC / Errors", "bool",    "1 = ECC row remapping failed — permanent memory fault, GPU should be replaced", "0",         "> 0"),
    ("DCGM_FI_DEV_CORRECTABLE_REMAPPED_ROWS","ECC / Errors","count",   "Rows remapped for single-bit correctable ECC errors (some is normal)",         "0",         "Rapid increase"),
    ("DCGM_FI_DEV_UNCORRECTABLE_REMAPPED_ROWS","ECC / Errors","count", "Rows remapped for double-bit uncorrectable ECC errors — escalate immediately", "0",         "> 0"),

    ("DCGM_FI_DEV_VGPU_LICENSE_STATUS",     "vGPU",         "bool",    "vGPU license status: 0 = unlicensed, 1 = licensed",                            "0",         "—"),
]

for i, (name, cat, unit, desc, val, thresh) in enumerate(dcgm_metrics):
    bg = ROW_ALT if i % 2 else ROW_BASE
    cat_bg = cat_colors.get(cat, "95A5A6")
    for c, v in enumerate([str(i+1), name, cat, unit, desc, val, thresh], 1):
        cell_bg = cat_bg if c == 3 else bg
        cell_fg = WHITE if c == 3 else DARK_GRAY
        bold = c in (2, 3)
        write_cell(ws2, r, c, v, bg=cell_bg, fg=cell_fg, bold=bold, size=9,
                   align="center" if c in (1, 3, 4, 6, 7) else "left")
    r += 1

set_col_widths(ws2, [4, 40, 14, 8, 62, 14, 22])
freeze(ws2, "A4")

# ══════════════════════════════════════════════════════════════════════════════
# SHEET 3 — Node Exporter Metrics
# ══════════════════════════════════════════════════════════════════════════════
ws3 = wb.create_sheet("Node Exporter Metrics")
ws3.sheet_view.showGridLines = False

r = sheet_title(ws3,
    "Node Exporter Host Metrics",
    "Source: node-exporter:9100/metrics  |  Scrape interval: 15s  |  Collector: default set",
    ncols=5)

write_header_row(ws3, r,
    ["#", "Metric Name", "Subsystem", "Description", "Notes / Use Case"],
    HEADER_BLUE)
r += 1

subsystem_colors = {
    "CPU":          "1ABC9C",
    "Memory":       "2980B9",
    "Disk I/O":     "E67E22",
    "Filesystem":   "8E44AD",
    "Network":      "16A085",
    "System":       "2C3E50",
    "Pressure":     "E74C3C",
    "InfiniBand":   "D35400",
    "VM / Kernel":  "7F8C8D",
    "XFS":          "27AE60",
    "NFS":          "F39C12",
}

node_metrics = [
    # CPU
    ("node_cpu_seconds_total",             "CPU",        "CPU time by mode (user, system, idle, iowait, irq, softirq, steal, guest)", "Primary CPU utilisation source; use rate()"),
    ("node_cpu_guest_seconds_total",       "CPU",        "CPU time spent in guest (VM) mode",                                         "Relevant when running nested virtualisation"),
    ("node_load1",                         "CPU",        "1-minute load average",                                                      "Runnable + uninterruptible processes; compare to nCPU"),
    ("node_load5",                         "CPU",        "5-minute load average",                                                      "Sustained load signal"),
    ("node_load15",                        "CPU",        "15-minute load average",                                                     "Long-trend load"),
    ("node_context_switches_total",        "CPU",        "Total context switches",                                                     "High rate can indicate scheduling contention"),
    ("node_procs_running",                 "CPU",        "Number of runnable processes",                                               "Spike = sudden burst of work"),
    ("node_procs_blocked",                 "CPU",        "Processes blocked on I/O",                                                   "High = storage or network bottleneck"),
    ("node_schedstat_running_seconds_total","CPU",       "Seconds CPU spent running processes",                                        "Per-CPU breakdown of actual execution time"),
    ("node_schedstat_waiting_seconds_total","CPU",       "Seconds processes waited for this CPU",                                      "Scheduler queue depth indicator"),
    ("node_forks_total",                   "CPU",        "Total process forks",                                                        "Useful for detecting runaway spawn loops"),

    # Memory
    ("node_memory_MemTotal_bytes",         "Memory",     "Total installed RAM",                                                        "Constant; baseline for all % calculations"),
    ("node_memory_MemFree_bytes",          "Memory",     "Unused RAM (not including buffers/cache)",                                   "Use MemAvailable for true free estimate"),
    ("node_memory_MemAvailable_bytes",     "Memory",     "RAM available to applications without swapping",                             "Best signal for memory pressure"),
    ("node_memory_Buffers_bytes",          "Memory",     "Kernel I/O buffer cache",                                                    "Can be reclaimed; part of 'available'"),
    ("node_memory_Cached_bytes",           "Memory",     "Page cache (file-backed pages)",                                             "Large cache = good for I/O-heavy workloads"),
    ("node_memory_SwapTotal_bytes",        "Memory",     "Total swap space",                                                           "Swap use on a GPU training node indicates OOM risk"),
    ("node_memory_SwapFree_bytes",         "Memory",     "Free swap",                                                                  "SwapTotal - SwapFree = swap in use; alert if > 0"),
    ("node_memory_Dirty_bytes",            "Memory",     "Memory waiting to be written to disk",                                       "Spike = heavy write workload; flush stall risk"),
    ("node_memory_HugePages_Total",        "Memory",     "Total huge pages configured",                                                "Huge pages can improve GPU workload TLB hit rate"),
    ("node_memory_AnonPages_bytes",        "Memory",     "Anonymous (heap/stack) pages in use",                                        "Growing unboundedly = memory leak"),
    ("node_pressure_memory_stalled_seconds_total","Memory","Time no process could progress due to memory congestion",                  "PSI metric — best signal for memory saturation"),
    ("node_pressure_memory_waiting_seconds_total","Memory","Time processes waited for memory",                                         "PSI metric — early warning before stall"),

    # Disk I/O
    ("node_disk_reads_completed_total",    "Disk I/O",   "Disk reads completed",                                                       "Rate = IOPS read"),
    ("node_disk_writes_completed_total",   "Disk I/O",   "Disk writes completed",                                                      "Rate = IOPS write"),
    ("node_disk_read_bytes_total",         "Disk I/O",   "Bytes read from disk",                                                       "Rate = read throughput MB/s"),
    ("node_disk_written_bytes_total",      "Disk I/O",   "Bytes written to disk",                                                      "Rate = write throughput MB/s"),
    ("node_disk_io_time_seconds_total",    "Disk I/O",   "Time disk was busy doing I/O",                                               "Rate ≈ % utilisation of disk"),
    ("node_disk_io_time_weighted_seconds_total","Disk I/O","Weighted I/O time (approximates queue depth)",                             "High value = disk saturation"),
    ("node_disk_read_time_seconds_total",  "Disk I/O",   "Total time for read requests",                                               "Divide by reads = avg read latency"),
    ("node_disk_write_time_seconds_total", "Disk I/O",   "Total time for write requests",                                              "Divide by writes = avg write latency"),
    ("node_disk_io_now",                   "Disk I/O",   "I/O operations currently in flight",                                         "Instantaneous queue depth"),
    ("node_pressure_io_waiting_seconds_total","Disk I/O","Time processes waited due to I/O congestion",                                "PSI I/O pressure — rising = bottleneck"),
    ("node_pressure_io_stalled_seconds_total","Disk I/O","Time no process could progress due to I/O",                                  "PSI I/O stall — critical signal"),

    # Filesystem
    ("node_filesystem_size_bytes",         "Filesystem", "Total filesystem size",                                                       "Per mountpoint; constant"),
    ("node_filesystem_free_bytes",         "Filesystem", "Free filesystem space",                                                       "Rate of change indicates fill speed"),
    ("node_filesystem_avail_bytes",        "Filesystem", "Space available to non-root users",                                           "Alert: <10% avail on /data (Isaac Sim assets)"),
    ("node_filesystem_files",              "Filesystem", "Total inodes",                                                                "Inode exhaustion can break installs"),
    ("node_filesystem_files_free",         "Filesystem", "Free inodes",                                                                 "Alert if approaching 0"),

    # Network
    ("node_network_receive_bytes_total",   "Network",    "Bytes received per interface",                                                "Rate = RX throughput; watch eth0 / ens3"),
    ("node_network_transmit_bytes_total",  "Network",    "Bytes transmitted per interface",                                             "Rate = TX throughput"),
    ("node_network_receive_packets_total", "Network",    "Packets received",                                                            "Rate — compare to bytes for avg packet size"),
    ("node_network_transmit_packets_total","Network",    "Packets transmitted",                                                         "Rate"),
    ("node_network_receive_errs_total",    "Network",    "Receive errors",                                                              "Non-zero rate = NIC or cable issue"),
    ("node_network_transmit_errs_total",   "Network",    "Transmit errors",                                                             "Non-zero rate = NIC or network switch issue"),
    ("node_network_receive_drop_total",    "Network",    "Receive drops",                                                               "Drops = ring buffer overflow or congestion"),
    ("node_network_transmit_drop_total",   "Network",    "Transmit drops",                                                              "Drops = egress congestion"),
    ("node_network_up",                    "Network",    "1 if interface operstate is 'up'",                                            "Alert if primary NIC goes down"),
    ("node_netstat_Tcp_CurrEstab",         "Network",    "Current established TCP connections",                                         "Sudden drop = connectivity event"),
    ("node_netstat_TcpExt_TCPSynRetrans",  "Network",    "TCP SYN retransmissions",                                                    "Non-zero = network congestion or packet loss"),

    # System
    ("node_boot_time_seconds",             "System",     "Epoch timestamp of last boot",                                                "Unexpected decrease = unplanned reboot"),
    ("node_time_seconds",                  "System",     "Current system time",                                                         "Use for clock drift detection"),
    ("node_uname_info",                    "System",     "Kernel version, hostname, arch labels",                                       "Informational; stable label source"),
    ("node_os_info",                       "System",     "OS name, version, variant labels",                                            "Informational"),
    ("node_filefd_allocated",              "System",     "Open file descriptors",                                                       "Alert near /proc/sys/fs/file-max"),
    ("node_entropy_available_bits",        "System",     "Available entropy bits",                                                      "Low entropy can block crypto operations"),

    # Pressure (PSI)
    ("node_pressure_cpu_waiting_seconds_total","Pressure","Time processes waited for CPU",                                              "PSI CPU pressure — rising = CPU saturation"),

    # InfiniBand
    ("node_infiniband_port_data_received_bytes_total","InfiniBand","IB port data received",                                            "Relevant for RDMA / NVLink over IB topologies"),
    ("node_infiniband_port_data_transmitted_bytes_total","InfiniBand","IB port data transmitted",                                      "Multi-node GPU cluster interconnect traffic"),
    ("node_infiniband_port_errors_received_total","InfiniBand","IB receive errors",                                                    "Non-zero = link or cable issues"),
    ("node_infiniband_link_downed_total",  "InfiniBand", "Times IB link went down",                                                    "Alert immediately — impacts NCCL comms"),

    # VM / Kernel
    ("node_vmstat_oom_kill",               "VM / Kernel","OOM killer invocations",                                                     "Non-zero = process killed for memory; check dmesg"),
    ("node_vmstat_pgpgin",                 "VM / Kernel","Pages paged in from disk",                                                   "Rate = page fault read pressure"),
    ("node_vmstat_pgpgout",                "VM / Kernel","Pages paged out to disk",                                                    "Rate = swap write pressure"),
    ("node_vmstat_pswpin",                 "VM / Kernel","Pages swapped in",                                                           "Non-zero rate = active swapping"),
    ("node_vmstat_pswpout",                "VM / Kernel","Pages swapped out",                                                          "Non-zero rate = memory pressure causing swap"),
    ("node_vmstat_pgfault",                "VM / Kernel","Total page faults (minor + major)",                                          "Background noise; watch for spikes"),
    ("node_vmstat_pgmajfault",             "VM / Kernel","Major page faults (disk fetch required)",                                    "High rate = working set larger than RAM"),

    # XFS
    ("node_xfs_read_calls_total",          "XFS",        "XFS read system calls",                                                      "Rate = XFS read IOPS"),
    ("node_xfs_write_calls_total",         "XFS",        "XFS write system calls",                                                     "Rate = XFS write IOPS; /data is XFS"),
    ("node_xfs_extent_allocation_extents_allocated_total","XFS","Extents allocated",                                                   "Fragmentation indicator over time"),

    # NFS
    ("node_nfsd_packets_total",            "NFS",        "NFSd network packets",                                                       "If NFS server active on VM"),
    ("node_nfsd_disk_bytes_read_total",    "NFS",        "Bytes read via NFSd",                                                        "NFS read throughput"),
    ("node_nfsd_disk_bytes_written_total", "NFS",        "Bytes written via NFSd",                                                     "NFS write throughput"),
]

for i, (name, subsys, desc, notes) in enumerate(node_metrics):
    bg = ROW_ALT if i % 2 else ROW_BASE
    sub_bg = subsystem_colors.get(subsys, "95A5A6")
    for c, v in enumerate([str(i+1), name, subsys, desc, notes], 1):
        cell_bg = sub_bg if c == 3 else bg
        cell_fg = WHITE if c == 3 else DARK_GRAY
        bold = c in (2, 3)
        write_cell(ws3, r, c, v, bg=cell_bg, fg=cell_fg, bold=bold, size=9,
                   align="center" if c in (1, 3) else "left")
    r += 1

set_col_widths(ws3, [4, 46, 14, 56, 48])
freeze(ws3, "A4")

# ══════════════════════════════════════════════════════════════════════════════
# SHEET 4 — Alert Rules
# ══════════════════════════════════════════════════════════════════════════════
ws4 = wb.create_sheet("Alert Rules")
ws4.sheet_view.showGridLines = False

r = sheet_title(ws4,
    "Prometheus Alert Rules  —  prometheus/rules/gpu_alerts.yml",
    "Alerts evaluated every 15s  |  Routed to Alertmanager (port 9093)",
    ncols=6)

write_header_row(ws4, r,
    ["Alert Name", "Severity", "Condition (PromQL)", "For", "Threshold Rationale", "Action"],
    HEADER_BLUE)
r += 1

severity_colors = {"critical": "C0392B", "warning": "E67E22", "info": "2980B9"}

alerts = [
    ("GPUHighTemperature",   "warning",  "DCGM_FI_DEV_GPU_TEMP > 80",
     "2m",
     "H200 NVL throttles SM clocks at ~83 °C. 80 °C alert gives ~3 min headroom at typical ramp rate.",
     "Check cooling / rack airflow. Reduce workload if sustained."),
    ("GPUCriticalTemperature","critical","DCGM_FI_DEV_GPU_TEMP > 83",
     "1m",
     "At or above documented throttle onset — clocks are being reduced right now.",
     "Immediately reduce load. Escalate to datacenter ops."),
    ("GPUHighMemoryUsage",   "warning",  "100 * DCGM_FI_DEV_FB_USED / (DCGM_FI_DEV_FB_USED + DCGM_FI_DEV_FB_FREE) > 90",
     "2m",
     "Last 10% of HBM consumed non-linearly by allocators. At 90% the next large tensor/scene has high OOM probability.",
     "Reduce batch size, decrease scene complexity, or free caches."),
    ("GPUXIDError",          "critical", "increase(DCGM_FI_DEV_XID_ERRORS[5m]) > 0",
     "0m",
     "Any XID event = hardware or driver fault. XID 79 (stall), 48 (double-bit ECC), 45 (channel reset) are most common.",
     "Run nvidia-bug-report.sh, check dmesg | grep NVRM, file with NVIDIA support."),
    ("GPUPCIeReplays",       "warning",  "increase(DCGM_FI_DEV_PCIE_REPLAY_COUNTER[10m]) > 0",
     "5m",
     "PCIe replay events indicate link errors or marginal hardware. Increasing counter = degrading link.",
     "Check PCIe slot seating, reseat GPU or switch PCIe slot."),
    ("GPURowRemapFailure",   "critical", "DCGM_FI_DEV_ROW_REMAP_FAILURE > 0",
     "0m",
     "Permanent memory fault — ECC remapping table exhausted. GPU cannot self-repair.",
     "Replace GPU. Do not use for production workloads."),
    ("GPUPowerHigh",         "warning",  "DCGM_FI_DEV_POWER_USAGE > 630",
     "3m",
     "90% of H200 NVL 700 W TDP. Sustained near TDP risks thermal + power throttle.",
     "Check workload efficiency (SM Active vs Util). Review power capping if needed."),
    ("GPULoadDetected",      "info",     "DCGM_FI_DEV_GPU_UTIL > 10",
     "45s",
     "Demo/info rule — fires when GPU becomes active. Proves the alert pipeline end-to-end.",
     "Informational only. Verify pipeline: Prometheus → Alertmanager."),
    ("HostMemoryPressure",   "warning",  "node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes < 0.10",
     "3m",
     "< 10% host RAM available — risk of OOM kill or swap, which can interrupt GPU workloads.",
     "Identify large processes (docker stats). Increase VM memory or reduce concurrent jobs."),
    ("HostDiskFull",         "warning",  "node_filesystem_avail_bytes{mountpoint='/data'} / node_filesystem_size_bytes < 0.10",
     "5m",
     "/data holds Isaac Sim assets and pip cache. < 10% triggers install failures.",
     "Clear old pip cache, remove unused venv copies, check logs."),
    ("HostOOMKill",          "critical", "increase(node_vmstat_oom_kill[5m]) > 0",
     "0m",
     "OOM killer fired — a process was killed. May have been a GPU training job.",
     "Check dmesg for killed process. Reduce memory usage or add swap as last resort."),
    ("HostHighLoad",         "warning",  "node_load1 > (count(node_cpu_seconds_total{mode='idle'}) by (instance)) * 2",
     "5m",
     "Load > 2× CPU count = severe CPU saturation. Unusual for GPU-primary workloads.",
     "Identify top processes. May indicate runaway data pipeline or preprocessing."),
]

for i, (name, sev, expr, for_dur, rationale, action) in enumerate(alerts):
    bg = ROW_ALT if i % 2 else ROW_BASE
    sev_bg = severity_colors.get(sev, "7F8C8D")
    for c, v in enumerate([name, sev, expr, for_dur, rationale, action], 1):
        cell_bg = sev_bg if c == 2 else bg
        cell_fg = WHITE if c == 2 else DARK_GRAY
        bold = c in (1, 2)
        write_cell(ws4, r, c, v, bg=cell_bg, fg=cell_fg, bold=bold, size=9,
                   align="center" if c == 2 else "left")
    r += 1

set_col_widths(ws4, [26, 10, 62, 6, 54, 46])
freeze(ws4, "A4")

# ══════════════════════════════════════════════════════════════════════════════
# SHEET 5 — Grafana Panels
# ══════════════════════════════════════════════════════════════════════════════
ws5 = wb.create_sheet("Grafana Panels")
ws5.sheet_view.showGridLines = False

r = sheet_title(ws5,
    "Grafana Dashboard Panels  —  GPU Overview  (uid: gpu-obs-overview-v1)",
    "Dashboard: http://127.0.0.1:3002/d/gpu-obs-overview-v1  |  Refresh: 15s  |  24 panels across 6 rows",
    ncols=6)

write_header_row(ws5, r,
    ["Row / Group", "Panel Title", "Type", "DCGM / Node Metric(s)", "PromQL Expression", "Alert Threshold"],
    HEADER_BLUE)
r += 1

row_colors = {
    "Compute":        "1ABC9C",
    "Memory":         "2980B9",
    "Thermal & Power":"E74C3C",
    "Clocks":         "8E44AD",
    "PCIe & NVLink":  "16A085",
    "ECC & Errors":   "C0392B",
}

panels = [
    ("Compute", "GPU Utilization %",              "Time series", "DCGM_FI_DEV_GPU_UTIL",
     "DCGM_FI_DEV_GPU_UTIL{gpu=~\"$gpu\"}",
     "> 90 % for 5 min"),
    ("Compute", "GR Engine Active %",             "Time series", "DCGM_FI_PROF_GR_ENGINE_ACTIVE",
     "DCGM_FI_PROF_GR_ENGINE_ACTIVE{gpu=~\"$gpu\"}",
     "—"),
    ("Compute", "Tensor Core Active %",           "Time series", "DCGM_FI_PROF_PIPE_TENSOR_ACTIVE",
     "DCGM_FI_PROF_PIPE_TENSOR_ACTIVE{gpu=~\"$gpu\"}",
     "—"),
    ("Compute", "Encoder Utilization %",          "Time series", "DCGM_FI_DEV_ENC_UTIL",
     "DCGM_FI_DEV_ENC_UTIL{gpu=~\"$gpu\"}",
     "—"),
    ("Compute", "Decoder Utilization %",          "Time series", "DCGM_FI_DEV_DEC_UTIL",
     "DCGM_FI_DEV_DEC_UTIL{gpu=~\"$gpu\"}",
     "—"),
    ("Compute", "DRAM Active %",                  "Time series", "DCGM_FI_PROF_DRAM_ACTIVE",
     "DCGM_FI_PROF_DRAM_ACTIVE{gpu=~\"$gpu\"}",
     "—"),

    ("Memory", "Frame Buffer Memory Used %",      "Time series", "DCGM_FI_DEV_FB_USED, FB_FREE",
     "100 * DCGM_FI_DEV_FB_USED{gpu=~\"$gpu\"} / (DCGM_FI_DEV_FB_USED{gpu=~\"$gpu\"} + DCGM_FI_DEV_FB_FREE{gpu=~\"$gpu\"})",
     "> 90 %"),
    ("Memory", "Frame Buffer Used (MiB)",         "Time series", "DCGM_FI_DEV_FB_USED, FB_FREE",
     "DCGM_FI_DEV_FB_USED{gpu=~\"$gpu\"}  /  DCGM_FI_DEV_FB_FREE{gpu=~\"$gpu\"}",
     "—"),
    ("Memory", "Memory Copy Utilization %",       "Time series", "DCGM_FI_DEV_MEM_COPY_UTIL",
     "DCGM_FI_DEV_MEM_COPY_UTIL{gpu=~\"$gpu\"}",
     "—"),

    ("Thermal & Power", "GPU Temperature (°C)",   "Time series", "DCGM_FI_DEV_GPU_TEMP",
     "DCGM_FI_DEV_GPU_TEMP{gpu=~\"$gpu\"}",
     "> 80 °C (threshold line at 83 °C)"),
    ("Thermal & Power", "Memory Temperature (°C)","Time series", "DCGM_FI_DEV_MEMORY_TEMP",
     "DCGM_FI_DEV_MEMORY_TEMP{gpu=~\"$gpu\"}",
     "> 95 °C"),
    ("Thermal & Power", "Power Usage (W)",        "Time series", "DCGM_FI_DEV_POWER_USAGE",
     "DCGM_FI_DEV_POWER_USAGE{gpu=~\"$gpu\"}",
     "> 630 W (90% TDP)"),
    ("Thermal & Power", "Energy Rate (W avg)",    "Time series", "DCGM_FI_DEV_TOTAL_ENERGY_CONSUMPTION",
     "rate(DCGM_FI_DEV_TOTAL_ENERGY_CONSUMPTION{gpu=~\"$gpu\"}[1m])",
     "—"),
    ("Thermal & Power", "vGPU License Status",    "Stat",        "DCGM_FI_DEV_VGPU_LICENSE_STATUS",
     "DCGM_FI_DEV_VGPU_LICENSE_STATUS{gpu=~\"$gpu\"}",
     "—"),

    ("Clocks", "SM Clock (MHz)",                  "Time series", "DCGM_FI_DEV_SM_CLOCK",
     "DCGM_FI_DEV_SM_CLOCK{gpu=~\"$gpu\"}",
     "Drop below boost = throttle"),
    ("Clocks", "Memory Clock (MHz)",              "Time series", "DCGM_FI_DEV_MEM_CLOCK",
     "DCGM_FI_DEV_MEM_CLOCK{gpu=~\"$gpu\"}",
     "—"),

    ("PCIe & NVLink", "PCIe TX Throughput (MB/s)","Time series", "DCGM_FI_PROF_PCIE_TX_BYTES",
     "DCGM_FI_PROF_PCIE_TX_BYTES{gpu=~\"$gpu\"} / 1e6",
     "—"),
    ("PCIe & NVLink", "PCIe RX Throughput (MB/s)","Time series", "DCGM_FI_PROF_PCIE_RX_BYTES",
     "DCGM_FI_PROF_PCIE_RX_BYTES{gpu=~\"$gpu\"} / 1e6",
     "—"),
    ("PCIe & NVLink", "NVLink Bandwidth (MB/s)",  "Time series", "DCGM_FI_DEV_NVLINK_BANDWIDTH_TOTAL",
     "DCGM_FI_DEV_NVLINK_BANDWIDTH_TOTAL{gpu=~\"$gpu\"} / 1e6",
     "—"),
    ("PCIe & NVLink", "PCIe Replay Counter",      "Time series", "DCGM_FI_DEV_PCIE_REPLAY_COUNTER",
     "DCGM_FI_DEV_PCIE_REPLAY_COUNTER{gpu=~\"$gpu\"}",
     "> 0"),

    ("ECC & Errors", "XID Errors (5 min rate)",   "Stat",        "DCGM_FI_DEV_XID_ERRORS",
     "increase(DCGM_FI_DEV_XID_ERRORS{gpu=~\"$gpu\"}[5m])",
     "Any > 0 → red"),
    ("ECC & Errors", "Row Remap Failure",          "Stat",        "DCGM_FI_DEV_ROW_REMAP_FAILURE",
     "DCGM_FI_DEV_ROW_REMAP_FAILURE{gpu=~\"$gpu\"}",
     "> 0 → red"),
    ("ECC & Errors", "Correctable Remapped Rows",  "Time series", "DCGM_FI_DEV_CORRECTABLE_REMAPPED_ROWS",
     "DCGM_FI_DEV_CORRECTABLE_REMAPPED_ROWS{gpu=~\"$gpu\"}",
     "Rapid increase"),
    ("ECC & Errors", "Uncorrectable Remapped Rows","Time series", "DCGM_FI_DEV_UNCORRECTABLE_REMAPPED_ROWS",
     "DCGM_FI_DEV_UNCORRECTABLE_REMAPPED_ROWS{gpu=~\"$gpu\"}",
     "> 0 → red"),
]

prev_row_group = None
for i, (row_group, title, ptype, metrics, promql, thresh) in enumerate(panels):
    bg = ROW_ALT if i % 2 else ROW_BASE
    row_bg = row_colors.get(row_group, "95A5A6")
    for c, v in enumerate([row_group, title, ptype, metrics, promql, thresh], 1):
        if c == 1:
            cell_bg = row_bg
            cell_fg = WHITE
            bold = True
        else:
            cell_bg = bg
            cell_fg = DARK_GRAY
            bold = (c == 2)
        write_cell(ws5, r, c, v, bg=cell_bg, fg=cell_fg, bold=bold, size=9,
                   align="center" if c in (1, 3) else "left")
    r += 1

set_col_widths(ws5, [18, 28, 12, 38, 70, 28])
freeze(ws5, "A4")

# ── Save ───────────────────────────────────────────────────────────────────────
wb.save(OUT)
print(f"Written: {OUT}")
print(f"Sheets: {[s.title for s in wb.worksheets]}")
print(f"DCGM metrics: {len(dcgm_metrics)}")
print(f"Node exporter metrics: {len(node_metrics)}")
print(f"Alert rules: {len(alerts)}")
print(f"Grafana panels: {len(panels)}")
