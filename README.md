# GridSync - Multiplayer Game State Synchronization

A multiplayer game where players compete to claim cells in a 20×20 grid, synchronized across clients using a custom UDP-based protocol.

## Quick Start

```bash
# Prerequisites
pip install psutil pandas matplotlib numpy

# Run the game with 4 clients (AUTOMATIC MODE - no clicking needed!)
python run_game.py

# Or run an automatic test with analysis (recommended)
python run_automatic_test.py --duration 30
```

**Automatic Mode:** All clients run in headless mode and play automatically with random inputs. No GUI interaction needed!

This launches:
- 1 server (port 12000)
- 4 headless clients (Players 1-4) playing automatically
- Clients send random inputs every 2-5 seconds

Press Ctrl+C to stop.

## Manual Startup (if needed)

```bash
# Terminal 1 - Start server
python -m server.main_server --hz 20 --k 2

# Terminal 2+ - Start clients
python -m client.main_client --player 1 --nogui  # automatic play
python -m client.main_client --player 2 --nogui  # automatic play

# Or with GUI (manual clicking)
python -m client.main_client --player 1         # with GUI
```

**Server options:**
- `--port 12000` - Server port (default: 12000)
- `--hz 20` - Update frequency in Hz (default: 20)
- `--k 2` - Redundancy level (default: 2)

**Client options:**
- `--player N` - Player ID (1-4)
- `--server host:port` - Server address (default: 127.0.0.1:12000)
- `--nogui` - Run headless with automatic random inputs (no manual clicking)

## Project Structure

```
server/          - Game logic and state management
client/          - Client GUI and network code
shared/          - Protocol definitions and constants
tests/           - Test suite
logs/            - Runtime logs (auto-created)
analysis/        - Position error computation (MANDATORY)
scripts/         - NetEm automation scripts (MANDATORY)
test_results/    - Test outputs (.pcap, .csv) (auto-created)
```

## Key Features

- **Custom UDP Protocol** - Low-latency message protocol
- **Checksum + MTU Guard** - CRC32 on every packet; capped at 1200 bytes
- **Redundant Snapshots** - Recovers from packet loss (K configurable)
- **Critical Events with ACKs** - Claim + game-over events are resent until acknowledged
- **Conflict Resolution** - FAFP (First-Arrived-First-Processed) policy
- **Client Smoothing** - 100 ms render-delay buffer to reduce jitter
- **Metrics Collection** - Automatic latency, jitter, loss, bandwidth, perceived error
- **GUI Client** - Tkinter-based 20×20 grid visualization
- **Headless Clients** - For automated testing

## Testing

### Quick Test (Local)
Run local baseline test (no network impairment):
```bash
python tests/run_all_tests.py
```

### NetEm Tests (Linux Only) - **MANDATORY**

Complete automated test suite with network impairments:

```bash
# Run all mandatory test scenarios (requires sudo)
sudo ./scripts/run_all_tests.sh

# Scenarios tested:
# - Baseline (no impairment)
# - 2% packet loss
# - 5% packet loss
# - 100ms delay
# - Combined: 5% loss + 100ms delay
# - Delay with jitter: 100ms ± 10ms
```

**Output:** Creates `test_results/` with .pcap captures and .csv logs for each test.

**Requirements:**
```bash
sudo apt-get install iproute2 tcpdump
```

See [scripts/README.md](scripts/README.md) for detailed usage.

### Legacy NetEm Script
```bash
sudo bash run_netem_tests.sh
```

## Metrics & Visualization

### Position Error Analysis (MANDATORY)

Compute perceived position error between server and client:

```bash
# Analyze logs from a test run
python3 analysis/compute_metrics.py --logs logs/

# Analyze specific test results
python3 analysis/compute_metrics.py --logs test_results/loss_5pct_20241224_120000/

# Custom output path
python3 analysis/compute_metrics.py --logs logs/ --output analysis/my_report.txt
```

**Computes:**
- `error(t) = || position_server(t) - position_client(t) ||`
- Mean error
- Median error
- 95th percentile
- Per-player breakdown

**Output:** Generates .txt report, .csv details, and .json summary.

See [analysis/README.md](analysis/README.md) for detailed documentation.

### Process and Plot Metrics

Process collected logs:
```bash
python process_metrics.py logs metrics_summary.json
python plot_metrics.py metrics_summary.json plots
```

## Troubleshooting

**"Address already in use"** - Kill the previous server:
```bash
pkill -f "server.main_server"
```

**"ModuleNotFoundError: No module named 'shared'"** - Use `-m` flag:
```bash
python -m server.main_server
```

**"psutil not found"** - Install dependencies:
```bash
pip install psutil pandas matplotlib numpy
```

## License

Educational use. Modify and distribute freely.
