#!/usr/bin/env python3
"""
Raise NVIDIA GPU utilization for ~90 seconds to trigger the load-demo alert:
  GPULoadDetected — DCGM_FI_DEV_GPU_UTIL > 20% for 45s

Requires PyTorch with CUDA (same as typical Isaac Sim / ML envs):
  pip install torch --index-url https://download.pytorch.org/whl/cu128

Run on the GPU host (not inside a CPU-only container).
"""
from __future__ import annotations

import argparse
import sys
import time


def main() -> None:
    parser = argparse.ArgumentParser(description="Sustained GPU matmul load for GPULoadDetected demo")
    parser.add_argument("--seconds", type=float, default=90.0, help="Duration (default 90)")
    args = parser.parse_args()

    try:
        import torch
    except ImportError:
        print("ERROR: PyTorch not found. Install CUDA build, e.g.:", file=sys.stderr)
        print("  pip install torch --index-url https://download.pytorch.org/whl/cu128", file=sys.stderr)
        sys.exit(1)

    if not torch.cuda.is_available():
        print("ERROR: CUDA not available to PyTorch.", file=sys.stderr)
        sys.exit(1)

    dev = torch.device("cuda")
    print(f"Device: {torch.cuda.get_device_name(0)}")
    print(f"Running large matmuls for ~{args.seconds:.0f}s — watch Alertmanager / Grafana for GPULoadDetected ...")
    deadline = time.time() + args.seconds
    n = 0
    while time.time() < deadline:
        a = torch.randn(4096, 4096, device=dev, dtype=torch.float32)
        b = torch.randn(4096, 4096, device=dev, dtype=torch.float32)
        torch.matmul(a, b)
        n += 1
        if n % 50 == 0:
            print(f"  ... {n} iterations")
    print("Done.")


if __name__ == "__main__":
    main()
