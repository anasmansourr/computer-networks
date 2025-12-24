"""
Very small acceptance test: checks server+client logs exist after running.
This is not a substitute for the full netem tests — it's a sanity check.
"""
import time, subprocess, os
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
SERVER = ROOT / "server" / "main_server.py"
CLIENT = ROOT / "client" / "main_client.py"

def run_once():
    srv = subprocess.Popen(["python3", str(SERVER)], cwd=str(ROOT))
    time.sleep(0.8)
    cl = subprocess.Popen(["python3", str(CLIENT), "--player", "1", "--nogui"], cwd=str(ROOT))
    time.sleep(5)
    cl.terminate()
    srv.terminate()
    time.sleep(0.5)
    logs = list((ROOT / "logs").glob("*.csv"))
    print("Logs produced:", [p.name for p in logs])
    return len(logs) > 0

if __name__ == "__main__":
    ok = run_once()
    print("Acceptance test:", "PASS" if ok else "FAIL")
