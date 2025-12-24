#!/usr/bin/env python3
"""
Plot basic metrics from summary JSON produced by process_metrics.py.
Usage:
    python plot_metrics.py <summary_json> <output_dir>
"""
import json
import sys
from pathlib import Path
import matplotlib.pyplot as plt

PLOTS = [
    "latency_ms",
    "jitter_ms",
    "perceived_position_error",
    "bandwidth_kbps",
    "packet_loss_percent",
]


def plot_metric(summary: dict, metric: str, outdir: Path):
    labels = []
    means = []
    p95s = []
    for name, stats in summary.items():
        if name == "all_clients":
            continue
        mstats = stats.get(metric)
        if not mstats:
            continue
        labels.append(name.replace("client_", "").replace("_log.csv", ""))
        means.append(mstats.get("mean", 0))
        p95s.append(mstats.get("p95", 0))
    if not labels:
        return
    x = range(len(labels))
    width = 0.35
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar([i - width/2 for i in x], means, width, label="mean")
    ax.bar([i + width/2 for i in x], p95s, width, label="p95")
    ax.set_title(metric)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=20)
    ax.set_ylabel(metric)
    ax.legend()
    outpath = outdir / f"{metric}.png"
    fig.tight_layout()
    fig.savefig(outpath)
    plt.close(fig)


def main(summary_json: str, output_dir: str):
    data = json.loads(Path(summary_json).read_text())
    outdir = Path(output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    for metric in PLOTS:
        plot_metric(data, metric, outdir)
    print(f"Plots written to {outdir}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python plot_metrics.py <summary_json> <output_dir>")
        raise SystemExit(1)
    main(sys.argv[1], sys.argv[2])
