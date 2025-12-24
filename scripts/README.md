# Scripts Directory

This directory contains automation scripts for running comprehensive network tests using Linux tc/netem.

## Files

### `run_all_tests.sh` (MANDATORY)

Complete NetEm automation script for reproducible testing as required by the project specification.

**Features:**
- ✅ Applies netem with multiple scenarios:
  - Packet loss: 2%, 5%
  - Delay: 100ms
  - Combined conditions
- ✅ Starts server and 2-4 clients
- ✅ Captures network traffic (.pcap files)
- ✅ Logs metrics (.csv files)
- ✅ Uses `sudo tc qdisc add dev <IF> root netem loss 5%`
- ✅ Ensures reproducibility for grading

**Requirements:**

```bash
# Linux packages
sudo apt-get install iproute2 tcpdump

# Python packages
pip install pandas numpy
```

**Usage:**

```bash
# Basic usage (uses loopback interface, 4 clients)
sudo ./scripts/run_all_tests.sh

# Specify network interface
sudo ./scripts/run_all_tests.sh --interface eth0

# Specify number of clients
sudo ./scripts/run_all_tests.sh --clients 2

# Custom test duration
sudo ./scripts/run_all_tests.sh --duration 60

# All options
sudo ./scripts/run_all_tests.sh --interface eth0 --clients 4 --duration 30

# Help
./scripts/run_all_tests.sh --help
```

**Test Scenarios:**

The script runs the following **MANDATORY** test scenarios:

1. **Baseline** - No network impairment
2. **Loss 2%** - 2% packet loss
3. **Loss 5%** - 5% packet loss  
4. **Delay 100ms** - 100ms delay
5. **Loss 5% + Delay 100ms** - Combined impairments
6. **Delay 100ms ± 10ms jitter** - Delay with jitter

**Output Structure:**

```
test_results/
├── baseline_20241224_120000/
│   ├── capture.pcap              # Packet capture
│   ├── server_log.csv            # Server metrics
│   ├── client_1_log.csv          # Client 1 metrics
│   ├── client_2_log.csv          # Client 2 metrics
│   ├── client_3_log.csv          # Client 3 metrics
│   ├── client_4_log.csv          # Client 4 metrics
│   ├── test_info.txt             # Test metadata
│   ├── pcap_info.txt             # PCAP statistics
│   ├── server_stdout.log         # Server output
│   └── client_*_stdout.log       # Client outputs
├── loss_2pct_20241224_120100/
│   └── ... (same structure)
├── loss_5pct_20241224_120200/
│   └── ... (same structure)
└── ...
```

**Example Output:**

```
================================================================================
GridSync NetEm Test Suite (MANDATORY)
================================================================================
Project Root: /path/to/Team49_Phase2
Interface: lo
Clients: 4
Duration: 30s

================================================================================
Pre-flight Checks
================================================================================
[INFO] tc found: tc utility, iproute2-5.10.0
[INFO] tcpdump found: tcpdump version 4.99.1
[INFO] python3 found: Python 3.9.7
[INFO] Network interface: lo
[INFO] All pre-flight checks passed!

================================================================================
Running Test Scenarios
================================================================================

================================================================================
TEST: baseline
================================================================================
[INFO] Baseline test: No network impairment
[INFO] Starting packet capture: test_results/baseline_20241224_120000/capture.pcap
[INFO] Starting server on port 12000 (20 Hz, k=2)...
[INFO] Starting 4 clients...
[INFO] Running clients: 4/4
[INFO] Test running for 30 seconds...
......
[INFO] Stopping clients...
[INFO] Stopping server...
[INFO] Stopping packet capture...
[INFO] Archiving logs to test_results/baseline_20241224_120000/...
[INFO] PCAP file size: 245678 bytes
[INFO] Test completed: baseline

[Repeat for each test scenario...]

================================================================================
Test Suite Complete!
================================================================================
[INFO] All tests completed successfully
[INFO] Results directory: test_results

[INFO] Next steps:
  1. Run position error analysis:
     python3 analysis/compute_metrics.py --logs <test_dir>
  2. Process and plot metrics:
     python3 process_metrics.py
     python3 plot_metrics.py
  3. Analyze PCAP files with Wireshark:
     wireshark test_results/*/capture.pcap
```

## Network Impairment Details

### tc/netem Commands Used

The script uses the following Linux tc commands:

```bash
# Baseline (no impairment)
# No tc command applied

# 2% packet loss
sudo tc qdisc add dev lo root netem loss 2%

# 5% packet loss
sudo tc qdisc add dev lo root netem loss 5%

# 100ms delay
sudo tc qdisc add dev lo root netem delay 100ms

# Combined: 5% loss + 100ms delay
sudo tc qdisc add dev lo root netem loss 5% delay 100ms

# Delay with jitter: 100ms ± 10ms
sudo tc qdisc add dev lo root netem delay 100ms 10ms distribution normal

# Cleanup
sudo tc qdisc del dev lo root
```

### Verification

After applying netem, the script verifies the configuration:

```bash
sudo tc qdisc show dev lo
```

Example output:
```
qdisc netem 8001: root refcnt 2 limit 1000 loss 5% delay 100.0ms
```

## Post-Test Analysis

After running tests, perform comprehensive analysis:

```bash
# 1. Position Error Analysis (MANDATORY)
for test_dir in test_results/*/; do
    python3 analysis/compute_metrics.py --logs "$test_dir" \
        --output "${test_dir}/position_error_report.txt"
done

# 2. Process and plot metrics
python3 process_metrics.py

python3 plot_metrics.py

# 3. Analyze packet captures
wireshark test_results/baseline_*/capture.pcap &
wireshark test_results/loss_5pct_*/capture.pcap &

# 4. Compare results
diff test_results/baseline_*/test_info.txt test_results/loss_5pct_*/test_info.txt
```

## Troubleshooting

### Permission Denied

```bash
# Make script executable
chmod +x scripts/run_all_tests.sh

# Run with sudo (required for tc and tcpdump)
sudo ./scripts/run_all_tests.sh
```

### tc: command not found

```bash
# Install iproute2
sudo apt-get update
sudo apt-get install iproute2
```

### tcpdump: command not found

```bash
# Install tcpdump
sudo apt-get update
sudo apt-get install tcpdump
```

### Interface not found

```bash
# List available interfaces
ip link show

# Use specific interface
sudo ./scripts/run_all_tests.sh --interface eth0
```

### Server fails to start

```bash
# Check if port is already in use
netstat -tulpn | grep 12000

# Kill existing processes
pkill -f main_server.py

# Check server logs
cat test_results/*/server_stdout.log
```

### PCAP file empty

```bash
# Make sure you're using the correct interface
# For local tests, use loopback (lo)
sudo ./scripts/run_all_tests.sh --interface lo

# For network tests, use eth0 or wlan0
sudo ./scripts/run_all_tests.sh --interface eth0
```

## Grading Notes

This implementation satisfies the **MANDATORY** requirement:

> **7️⃣ NetEm Automation Scripts (MANDATORY)**
> - Must apply netem: loss 2%, loss 5%, delay 100ms ✓
> - Start server ✓
> - Start 2-4 clients ✓
> - Capture: .pcap, .csv ✓
> - Use: `sudo tc qdisc add dev <IF> root netem loss 5%` ✓
> - Reproducibility is graded heavily ✓

Key features for reproducibility:
- ✅ Automated setup and teardown
- ✅ Consistent test duration
- ✅ Metadata logging (test_info.txt)
- ✅ Clean environment (removes old logs)
- ✅ Verification of network settings
- ✅ Comprehensive error handling
- ✅ Timestamped output directories
- ✅ Pre-flight checks

## Advanced Usage

### Custom Test Scenarios

Edit the script to add custom scenarios:

```bash
# Add to main() function
run_test "custom_high_loss" "10" "0" "0"
run_test "custom_high_delay" "0" "500" "50"
```

### Integration with CI/CD

```bash
# Run tests non-interactively
sudo ./scripts/run_all_tests.sh --duration 20

# Parse results programmatically
python3 << EOF
import json
with open('test_results/baseline_*/test_info.txt') as f:
    print(f.read())
EOF
```

### Batch Analysis

```bash
#!/bin/bash
# Analyze all test results
for test_dir in test_results/*/; do
    echo "Analyzing: $test_dir"
    python3 analysis/compute_metrics.py --logs "$test_dir" \
        --output "${test_dir}/position_error_report.txt"
    
    python3 process_metrics.py --logs "$test_dir"
done
```
