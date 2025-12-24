"""
Constants and small utilities.
"""
import os, time
from pathlib import Path
ROOT = Path(".").resolve()
LOG_DIR = ROOT / "logs"
GRID_N = 20
SERVER_PORT = 12000

def ensure_logdir():
    os.makedirs(LOG_DIR, exist_ok=True)

def timestamp_ms():
    return int(time.time() * 1000)

# Simple CSV logger used by server & client
import csv, threading
class CSVLogger:
    def __init__(self, path, fieldnames):
        self.path = str(path)
        self.fieldnames = fieldnames
        self.lock = threading.Lock()
        # write header if file missing
        if not os.path.exists(self.path):
            with open(self.path, "w", newline='') as f:
                w = csv.DictWriter(f, fieldnames=self.fieldnames)
                w.writeheader()

    def log(self, row: dict):
        with self.lock:
            with open(self.path, "a", newline='') as f:
                w = csv.DictWriter(f, fieldnames=self.fieldnames)
                w.writerow(row)
