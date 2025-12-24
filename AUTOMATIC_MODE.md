# Automatic Testing Guide

## 🎯 Overview

The GridSync game now runs **completely automatically** with no manual interaction needed. All clients run in headless mode and play automatically with random inputs.

---

## 🚀 Quick Start - Automatic Mode

### Method 1: Simple Automatic Game

```bash
# Start game in automatic mode (runs until you press Ctrl+C)
python run_game.py
```

**What happens:**
- Server starts on port 12000
- 4 headless clients start automatically
- Each client sends random inputs every 2-5 seconds
- No GUI windows, no clicking needed!
- Press Ctrl+C to stop

### Method 2: Automatic Test with Duration & Analysis

```bash
# Run 30-second test with automatic position error analysis
python run_automatic_test.py --duration 30

# Run 60-second test
python run_automatic_test.py --duration 60

# Run test without analysis
python run_automatic_test.py --duration 30 --no-analyze
```

**What happens:**
1. Clears old logs
2. Starts automatic game
3. Runs for specified duration
4. Stops game automatically
5. Analyzes position errors
6. Shows results summary

---

## 📋 What's Different?

### Before (Manual Mode)
```bash
python run_game.py
# Result: 4 GUI windows pop up, you must click cells manually
```

### After (Automatic Mode) ✅
```bash
python run_game.py
# Result: No GUI windows, clients play automatically, no clicking needed!
```

---

## 🔍 How It Works

### Automatic Client Behavior

When clients run in headless mode (`--nogui` flag):

```python
# From client/main_client.py
if args.nogui:
    print("[Client] Running headless. Sending random inputs.")
    while True:
        time.sleep(2 + random.random()*3)  # Wait 2-5 seconds
        cell = random.randint(0, 399)       # Pick random cell (20x20 grid)
        net.send_input(cell)                # Send to server
```

Each client:
- Waits 2-5 seconds (random)
- Picks a random grid cell (0-399)
- Sends input to server
- Repeats forever (until stopped)

---

## 📊 Complete Workflow Examples

### Example 1: Quick Test

```bash
# Run 20-second automatic test
python run_automatic_test.py --duration 20

# Output:
# - Runs game automatically
# - Generates logs/
# - Analyzes position errors
# - Shows mean, median, 95th percentile
```

### Example 2: Multiple Tests

```bash
# Run 3 tests in sequence
python run_automatic_test.py --duration 30
python run_automatic_test.py --duration 30
python run_automatic_test.py --duration 30

# Compare results
cat analysis/automatic_test_report.txt
```

### Example 3: Manual Control

```bash
# Start game (runs indefinitely)
python run_game.py

# Let it run as long as you want...
# Press Ctrl+C when done

# Then analyze
python analysis/compute_metrics.py --logs logs/
```

---

## 🎮 Manual Mode (Optional)

If you still want GUI with manual clicking:

```bash
# Start server
python -m server.main_server --hz 20 --k 2

# Start clients WITH GUI (in separate terminals)
python -m client.main_client --player 1
python -m client.main_client --player 2
python -m client.main_client --player 3
python -m client.main_client --player 4
```

---

## 📁 Output Files

### After Running Tests

```
Team49_Phase2/
├── logs/
│   ├── server_log.csv        ← Server metrics
│   ├── client_1_log.csv      ← Client 1 metrics
│   ├── client_2_log.csv      ← Client 2 metrics
│   ├── client_3_log.csv      ← Client 3 metrics
│   └── client_4_log.csv      ← Client 4 metrics
└── analysis/
    ├── automatic_test_report.txt   ← Human-readable report
    ├── automatic_test_report.csv   ← Detailed error data
    └── automatic_test_report.json  ← Statistics summary
```

---

## 🔧 Configuration Options

### run_game.py (Modified)

```python
# Now starts clients in headless mode automatically
def start_client(pid):
    return subprocess.Popen([PY, "-m", "client.main_client", 
                           "--player", str(pid), "--nogui"],  # ← Added --nogui
                           cwd=str(ROOT), env=env)
```

### run_automatic_test.py (New)

```bash
# Options:
--duration SECS    # Test duration (default: 30)
--no-analyze       # Skip position error analysis
```

---

## ⚙️ Linux NetEm Tests (Still Available)

For network impairment testing on Linux:

```bash
# Run all NetEm scenarios automatically
sudo ./scripts/run_all_tests.sh

# Test scenarios (all automatic):
# 1. Baseline
# 2. 2% packet loss
# 3. 5% packet loss
# 4. 100ms delay
# 5. 5% loss + 100ms delay
# 6. 100ms delay ± 10ms jitter
```

Each test:
- Applies network impairment
- Runs automatic game
- Captures .pcap and .csv
- Saves results to test_results/

---

## 🎯 Use Cases

### Use Case 1: Quick Testing
```bash
# Test for 30 seconds
python run_automatic_test.py --duration 30
```

### Use Case 2: Long-Running Test
```bash
# Test for 5 minutes
python run_automatic_test.py --duration 300
```

### Use Case 3: Continuous Testing
```bash
# Run game until manually stopped
python run_game.py
# Press Ctrl+C when done
python analysis/compute_metrics.py --logs logs/
```

### Use Case 4: Batch Testing
```bash
# Run 10 tests automatically
for i in {1..10}; do
    python run_automatic_test.py --duration 30
    mv analysis/automatic_test_report.txt analysis/test_${i}_report.txt
done
```

---

## ✅ Verification

Test the automatic mode:

```bash
# 1. Run automatic test
python run_automatic_test.py --duration 20

# 2. Check output
cat analysis/automatic_test_report.txt

# 3. Verify logs were created
ls -l logs/*.csv
```

Expected output:
```
============================================================
RESULTS SUMMARY:
============================================================
OVERALL STATISTICS:
--------------------------------------------------------------------------------
  Mean Error:       X.XXXX
  Median Error:     X.XXXX
  95th Percentile:  X.XXXX
  ...
```

---

## 📝 Summary

### ✅ What's Automatic Now

1. **Game Execution**
   - Server starts automatically
   - Clients start automatically
   - Clients play automatically (random inputs)
   - No GUI, no manual clicking needed

2. **Test Execution**
   - Timed test runs (e.g., 30 seconds)
   - Automatic stop after duration
   - Log collection

3. **Analysis**
   - Automatic position error calculation
   - Statistical metrics
   - Report generation

### 🎯 Result

**You never need to click anything!** 

Just run:
```bash
python run_automatic_test.py --duration 30
```

And everything happens automatically:
- ✅ Server starts
- ✅ Clients start and play
- ✅ Logs collected
- ✅ Results analyzed
- ✅ Reports generated

**Perfect for grading and reproducibility!** 🎉

---

## 🆘 Troubleshooting

### Port Already in Use

```bash
# Windows
Stop-Process -Name python -Force
python run_game.py

# Linux/Mac
pkill -f python
python run_game.py
```

### No Logs Generated

```bash
# Make sure game runs long enough (at least 10 seconds)
python run_automatic_test.py --duration 20
```

### Analysis Fails

```bash
# Check pandas/numpy installed
pip install pandas numpy

# Run analysis manually
python analysis/compute_metrics.py --logs logs/
```

---

## 📚 Related Documentation

- [README.md](README.md) - Main project documentation
- [MANDATORY_FEATURES.md](MANDATORY_FEATURES.md) - Required features
- [analysis/README.md](analysis/README.md) - Position error analysis
- [scripts/README.md](scripts/README.md) - NetEm automation (Linux)

---

**Everything is now completely automatic!** 🚀
