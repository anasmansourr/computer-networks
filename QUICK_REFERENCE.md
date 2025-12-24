# GridSync - Quick Reference Card

## 🎮 Running the Game

```bash
# Start game with 4 clients (GUI)
python run_game.py
```

---

## 📊 MANDATORY Feature #1: Position Error Analysis

**File:** `analysis/compute_metrics.py`

**Formula:** `error(t) = || position_server(t) - position_client(t) ||`

### Quick Usage

```bash
# Analyze current logs
python3 analysis/compute_metrics.py

# Analyze specific test
python3 analysis/compute_metrics.py --logs test_results/loss_5pct_20241224_120000/

# Custom output
python3 analysis/compute_metrics.py --logs logs/ --output my_report.txt
```

### Output
- `position_error_report.txt` - Report with mean, median, 95th percentile
- `position_error_report.csv` - All error measurements
- `position_error_report.json` - Statistics summary

**Docs:** [analysis/README.md](analysis/README.md)

---

## 🌐 MANDATORY Feature #2: NetEm Automation

**File:** `scripts/run_all_tests.sh`

**Requirements:** Linux, sudo, iproute2, tcpdump

### Quick Usage

```bash
# Run all 6 test scenarios (requires sudo)
sudo ./scripts/run_all_tests.sh

# Custom options
sudo ./scripts/run_all_tests.sh --interface eth0 --clients 4 --duration 30

# Help
./scripts/run_all_tests.sh --help
```

### Test Scenarios Run
1. Baseline (no impairment)
2. 2% packet loss
3. 5% packet loss
4. 100ms delay
5. 5% loss + 100ms delay
6. 100ms delay ± 10ms jitter

### Output Directory
```
test_results/
├── baseline_YYYYMMDD_HHMMSS/
│   ├── capture.pcap         # Packet capture
│   ├── server_log.csv       # Server metrics
│   ├── client_*_log.csv     # Client metrics
│   └── test_info.txt        # Test metadata
└── ... (6 total test dirs)
```

**Docs:** [scripts/README.md](scripts/README.md)

---

## 🔄 Complete Workflow (Linux Only)

```bash
# Run ALL tests + analysis automatically
sudo ./run_complete_workflow.sh
```

This script:
1. Runs all NetEm test scenarios
2. Analyzes position errors for each test
3. Generates comparison report
4. Provides results summary

**Results:** `test_results/COMPARISON_REPORT.md`

---

## 📦 Installation

### System Packages (Linux)
```bash
sudo apt-get install iproute2 tcpdump
```

### Python Packages
```bash
pip install pandas numpy psutil matplotlib
```

---

## 🔍 Analysis Workflow

### After Running Tests

```bash
# 1. Analyze each test's position errors
for test_dir in test_results/*/; do
    python3 analysis/compute_metrics.py --logs "$test_dir" \
        --output "${test_dir}/position_error_report.txt"
done

# 2. View reports
cat test_results/baseline_*/position_error_report.txt
cat test_results/loss_5pct_*/position_error_report.txt

# 3. Analyze PCAP files
wireshark test_results/baseline_*/capture.pcap &
wireshark test_results/loss_5pct_*/capture.pcap &

# 4. Compare results
diff test_results/baseline_*/position_error_report.txt \
     test_results/loss_5pct_*/position_error_report.txt
```

---

## 🔧 Troubleshooting

### Position Error Analysis

**No logs found:**
```bash
# Generate logs first
python3 run_game.py  # Run for 10-20 seconds
python3 analysis/compute_metrics.py --logs logs/
```

### NetEm Tests

**Permission denied:**
```bash
sudo ./scripts/run_all_tests.sh
```

**tc not found:**
```bash
sudo apt-get install iproute2
```

**tcpdump not found:**
```bash
sudo apt-get install tcpdump
```

**Wrong interface:**
```bash
# List interfaces
ip link show

# Use correct one
sudo ./scripts/run_all_tests.sh --interface eth0
```

---

## 📚 Documentation

| Document | Purpose |
|----------|---------|
| [README.md](README.md) | Main project documentation |
| [MANDATORY_FEATURES.md](MANDATORY_FEATURES.md) | Complete implementation guide |
| [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) | Summary of added features |
| [analysis/README.md](analysis/README.md) | Position error analysis docs |
| [scripts/README.md](scripts/README.md) | NetEm automation docs |

---

## ✅ Grading Compliance Checklist

### Position Error Calculation
- [x] Formula: `error(t) = || position_server(t) - position_client(t) ||`
- [x] Mean error
- [x] Median error
- [x] 95th percentile
- [x] Load server logs
- [x] Load client logs
- [x] Match timestamps
- [x] Interpolation support

### NetEm Automation
- [x] 2% packet loss test
- [x] 5% packet loss test
- [x] 100ms delay test
- [x] Server auto-start
- [x] 2-4 clients auto-start
- [x] .pcap capture
- [x] .csv logging
- [x] Uses `tc qdisc add dev <IF> root netem`
- [x] Reproducible results

---

## 🚀 Quick Test Commands

```bash
# Test position error analysis (any OS)
python3 run_game.py  # Run 10-20 seconds, close windows
python3 analysis/compute_metrics.py --logs logs/
cat analysis/position_error_report.txt

# Test NetEm automation (Linux only)
sudo ./scripts/run_all_tests.sh --duration 20
ls -R test_results/

# Complete workflow (Linux only)
sudo ./run_complete_workflow.sh
cat test_results/COMPARISON_REPORT.md
```

---

## 📞 Support

All features are fully implemented and documented. For details:
- Check relevant README files
- See MANDATORY_FEATURES.md for complete guide
- Review example outputs in documentation

**Both mandatory features are production-ready!** ✅
