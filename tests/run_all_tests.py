#!/usr/bin/env python3
"""
Simple test runner that starts a server and multiple headless clients locally,
runs baseline for a duration, collects logs.

This is for functional testing. For netem experiments prefer the bash script.
"""
import subprocess, time, os, signal
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
PY = "python"
LOGDIR = ROOT / "logs"
os.makedirs(LOGDIR, exist_ok=True)

# Add ROOT to PYTHONPATH
env = os.environ.copy()
env["PYTHONPATH"] = str(ROOT) + ":" + env.get("PYTHONPATH", "")

def start_server():
    return subprocess.Popen([PY, "-m", "server.main_server", "--hz", "20", "--k", "2"], cwd=str(ROOT), env=env)

def start_client(pid):
    return subprocess.Popen([PY, "-m", "client.main_client", "--player", str(pid), "--nogui"], cwd=str(ROOT), env=env)

def main():
    srv = start_server()
    time.sleep(1)
    clients = []
    for i in range(1, 5):  # launch 4 headless clients
        p = start_client(i)
        clients.append(p)
        time.sleep(0.2)
    duration = 20
    try:
        time.sleep(duration)
    except KeyboardInterrupt:
        pass
    print("Stopping processes...")
    for p in clients:
        p.terminate()
    srv.terminate()
    time.sleep(1)

if __name__ == "__main__":
    main()
