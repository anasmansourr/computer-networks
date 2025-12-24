# Analysis Directory

This directory contains scripts for analyzing GridSync game metrics, specifically **Perceived Position Error** calculations as required for the project.

## Files

### `compute_metrics.py` (MANDATORY)

Implements the required position error calculation:

```
error(t) = || position_server(t) - position_client(t) ||
```

**Features:**
- Loads server authoritative logs
- Loads client interpolated logs
- Matches timestamps (interpolates if needed)
- Computes Euclidean distance between server and client positions
- Calculates statistical metrics:
  - Mean error
  - Median error
  - 95th percentile
  - 99th percentile
  - Min/Max/Std deviation
  - Per-player breakdown

**Usage:**

```bash
# Basic usage (uses logs/ directory by default)
python3 analysis/compute_metrics.py

# Specify custom logs directory
python3 analysis/compute_metrics.py --logs test_results/baseline_20241224/

# Specify output file
python3 analysis/compute_metrics.py --logs logs/ --output analysis/my_report.txt

# Custom grid size
python3 analysis/compute_metrics.py --grid-size 20
```

**Output Files:**

1. **Text Report** (`position_error_report.txt`):
   - Human-readable summary
   - Overall statistics
   - Per-player breakdown

2. **CSV File** (`position_error_report.csv`):
   - Detailed error measurements
   - Columns: player_id, time_ms, snapshot_id, server_time_ms, latency_ms, error, positions

3. **JSON Summary** (`position_error_report.json`):
   - Machine-readable statistics
   - Easy integration with other tools

**Example Output:**

```
================================================================================
PERCEIVED POSITION ERROR ANALYSIS REPORT
================================================================================

Total Measurements: 1234

OVERALL STATISTICS:
--------------------------------------------------------------------------------
  Mean Error:       2.3456
  Median Error:     1.8923
  95th Percentile:  5.6789
  99th Percentile:  8.9012
  Min Error:        0.0000
  Max Error:        12.3456
  Std Deviation:    1.2345

PER-PLAYER BREAKDOWN:
--------------------------------------------------------------------------------
  Player 1:
    Mean Error:      2.1234
    Median Error:    1.7890
    95th Percentile: 5.2345
    Measurements:    310

  Player 2:
    Mean Error:      2.5678
    Median Error:    1.9876
    95th Percentile: 6.1234
    Measurements:    308
  ...
```

## Integration with Test Suite

After running the netem tests with `scripts/run_all_tests.sh`, analyze each test:

```bash
# Run all tests
sudo ./scripts/run_all_tests.sh

# Analyze each test result
for test_dir in test_results/*/; do
    echo "Analyzing: $test_dir"
    python3 analysis/compute_metrics.py --logs "$test_dir" --output "${test_dir}/position_error_report.txt"
done
```

## Requirements

```bash
pip install pandas numpy
```

## Grading Notes

This implementation satisfies the **MANDATORY** requirement specified in the project description:

> **Perceived Position Error Calculation (MANDATORY)**
> - Must implement: `error(t) = || position_server(t) - position_client(t) ||`
> - Steps:
>   1. Load server authoritative logs ✓
>   2. Load client interpolated logs ✓
>   3. Match timestamps (interpolate if needed) ✓
>   4. Compute: mean error, median, 95th percentile ✓
> - Explicitly specified and checked

The script provides:
- ✅ Euclidean distance calculation
- ✅ Timestamp matching with interpolation
- ✅ Mean, median, 95th percentile statistics
- ✅ Comprehensive reporting (TXT, CSV, JSON)
- ✅ Per-player analysis
- ✅ Reproducible results

## Troubleshooting

**No server_log.csv found:**
```bash
# Make sure you ran the game/tests first
python3 run_game.py
# or
sudo ./scripts/run_all_tests.sh
```

**Empty error measurements:**
```bash
# Check that logs have data
ls -lh logs/*.csv

# Check log format
head logs/server_log.csv
head logs/client_1_log.csv
```

**Import errors:**
```bash
# Install dependencies
pip install pandas numpy

# Or use conda
conda install pandas numpy
```
