"""
Small helper to load CSV logs and compute summary metrics.
"""
import pandas as pd
from pathlib import Path

def summarize_logs(log_dir="logs"):
    p = Path(log_dir)
    for f in p.glob("*.csv"):
        try:
            df = pd.read_csv(f)
            print(f"== {f.name} rows={len(df)}")
            print(df.describe(include='all'))
        except Exception as e:
            print("Error reading", f, e)

if __name__ == "__main__":
    summarize_logs()
