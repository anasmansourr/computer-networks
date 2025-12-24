"""
Quick start script: launches server + 4 GUI clients for local demo.
"""
import subprocess, time, sys, os
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
PY = "python3" if sys.platform != "win32" else "python"

# Add ROOT to PYTHONPATH so imports work correctly
env = os.environ.copy()
env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")

def start_server():
    return subprocess.Popen([PY, "-m", "server.main_server", "--hz", "20", "--k", "2"], 
                           cwd=str(ROOT), env=env)

def start_client(pid):
    return subprocess.Popen([PY, "-m", "client.main_client", "--player", str(pid), "--nogui"], 
                           cwd=str(ROOT), env=env)

def main():
    print("=" * 60)
    print("Starting GridSync Game with 4 Clients (AUTOMATIC MODE)")
    print("=" * 60)
    print("\nClients will play automatically with random inputs.")
    print("No GUI interaction needed - fully automated!")
    print("")
    
    print("\n[1/5] Starting server...")
    srv = start_server()
    time.sleep(2)  # Give server time to start
    
    clients = []
    print("[2/5] Starting client 1 (headless)...")
    clients.append(start_client(1))
    time.sleep(0.5)
    
    print("[3/5] Starting client 2 (headless)...")
    clients.append(start_client(2))
    time.sleep(0.5)
    
    print("[4/5] Starting client 3 (headless)...")
    clients.append(start_client(3))
    time.sleep(0.5)
    
    print("[5/5] Starting client 4 (headless)...")
    clients.append(start_client(4))
    
    print("\n" + "=" * 60)
    print("Game Started Successfully - AUTOMATIC MODE!")
    print("=" * 60)
    print("\nServer and 4 headless clients are running.")
    print("Clients are automatically sending random inputs.")
    print("No manual clicking required!")
    print("\nTo stop:")
    print("  - Press Ctrl+C in this terminal")
    print("=" * 60 + "\n")
    
    try:
        # Wait for all clients to finish
        for i, client in enumerate(clients, 1):
            try:
                client.wait()
                print(f"Client {i} closed.")
            except KeyboardInterrupt:
                break
    except KeyboardInterrupt:
        print("\n\nStopping all processes...")
    finally:
        print("Terminating clients...")
        for client in clients:
            try:
                client.terminate()
            except:
                pass
        
        print("Terminating server...")
        try:
            srv.terminate()
        except:
            pass
        
        print("All processes stopped.")

if __name__ == "__main__":
    main()


