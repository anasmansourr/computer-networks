#!/usr/bin/env python3
"""
Process client/server CSV logs and emit summary statistics (mean, median, p95)
for latency, jitter, perceived position error, bandwidth, and loss.
Usage:
    python process_metrics.py <log_dir> <output_json>
"""
import json
import sys
from pathlib import Path
import pandas as pd

METRIC_FIELDS = [
    "latency_ms",
    "jitter_ms",
    "perceived_position_error",
    "bandwidth_kbps",
    "packet_loss_percent",
]


def summarize_df(df: pd.DataFrame):
    summary = {}
    for field in METRIC_FIELDS:
        if field not in df.columns:
            continue
        series = df[field].dropna()
        summary[field] = {
            "mean": float(series.mean()),
            "median": float(series.median()),
            "p95": float(series.quantile(0.95))
        }
    return summary


def main(log_dir: str, output_json: str):
    p = Path(log_dir)
    results = {}
    if not p.exists():
        raise SystemExit(f"Log directory not found: {p}")

    for csv in sorted(p.glob("client_*_log.csv")):
        try:
            df = pd.read_csv(csv)
            results[csv.name] = summarize_df(df)
        except Exception as e:
            results[csv.name] = {"error": str(e)}

    # aggregate across all clients if possible
    frames = []
    for csv in p.glob("client_*_log.csv"):
        try:
            frames.append(pd.read_csv(csv))
        except Exception:
            continue
    if frames:
        combo = pd.concat(frames, ignore_index=True)
        results["all_clients"] = summarize_df(combo)

    Path(output_json).write_text(json.dumps(results, indent=2))
    print(f"Wrote metrics summary to {output_json}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python process_metrics.py <log_dir> <output_json>")
        raise SystemExit(1)
    main(sys.argv[1], sys.argv[2])
