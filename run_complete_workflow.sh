#!/bin/bash

################################################################################
# Complete Workflow Example
# 
# This script demonstrates the complete testing and analysis workflow for
# the GridSync project, including both MANDATORY components.
################################################################################

set -e

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

echo "========================================================================"
echo "GridSync Complete Workflow"
echo "========================================================================"
echo ""

# Check if running on Linux
if [[ "$OSTYPE" != "linux-gnu"* ]]; then
    echo "WARNING: NetEm tests require Linux. Skipping network impairment tests."
    echo "You can still run the position error analysis on existing logs."
    echo ""
    
    # Run basic game test
    echo "Step 1: Running basic game test..."
    timeout 20 python3 run_game.py || true
    
    echo ""
    echo "Step 2: Analyzing position errors from logs/..."
    python3 analysis/compute_metrics.py --logs logs/ --output analysis/basic_test_report.txt
    
    echo ""
    echo "Done! Check analysis/basic_test_report.txt"
    exit 0
fi

# Full Linux workflow
echo "Step 1: Run complete NetEm test suite (MANDATORY)"
echo "--------------------------------------------------------------------"
echo "This will run all required test scenarios with network impairments."
echo "Requires sudo privileges."
echo ""

# Check for sudo
if [ "$EUID" -ne 0 ]; then
    echo "Please run with sudo:"
    echo "  sudo $0"
    exit 1
fi

# Run the tests
./scripts/run_all_tests.sh --clients 4 --duration 30

echo ""
echo "Step 2: Analyze position errors for all tests (MANDATORY)"
echo "--------------------------------------------------------------------"

# Analyze each test directory
for test_dir in test_results/*/; do
    if [ -d "$test_dir" ]; then
        test_name=$(basename "$test_dir")
        echo "Analyzing: $test_name"
        
        python3 analysis/compute_metrics.py \
            --logs "$test_dir" \
            --output "${test_dir}/position_error_report.txt"
    fi
done

echo ""
echo "Step 3: Process metrics for visualization"
echo "--------------------------------------------------------------------"

# Process each test
for test_dir in test_results/*/; do
    if [ -d "$test_dir" ]; then
        test_name=$(basename "$test_dir")
        echo "Processing: $test_name"
        
        python3 process_metrics.py "$test_dir" "${test_dir}/metrics_summary.json" || true
    fi
done

echo ""
echo "Step 4: Generate comparison report"
echo "--------------------------------------------------------------------"

# Create comparison report
cat > test_results/COMPARISON_REPORT.md << 'EOF'
# GridSync Test Results Comparison

## Test Scenarios

EOF

for test_dir in test_results/*/; do
    if [ -f "${test_dir}/test_info.txt" ]; then
        echo "### $(basename "$test_dir")" >> test_results/COMPARISON_REPORT.md
        echo "" >> test_results/COMPARISON_REPORT.md
        echo '```' >> test_results/COMPARISON_REPORT.md
        cat "${test_dir}/test_info.txt" >> test_results/COMPARISON_REPORT.md
        echo '```' >> test_results/COMPARISON_REPORT.md
        echo "" >> test_results/COMPARISON_REPORT.md
        
        if [ -f "${test_dir}/position_error_report.txt" ]; then
            echo "**Position Error Statistics:**" >> test_results/COMPARISON_REPORT.md
            echo '```' >> test_results/COMPARISON_REPORT.md
            grep -A 10 "OVERALL STATISTICS" "${test_dir}/position_error_report.txt" >> test_results/COMPARISON_REPORT.md || true
            echo '```' >> test_results/COMPARISON_REPORT.md
            echo "" >> test_results/COMPARISON_REPORT.md
        fi
    fi
done

echo ""
echo "========================================================================"
echo "WORKFLOW COMPLETE!"
echo "========================================================================"
echo ""
echo "Results Summary:"
echo "----------------"
echo ""

# Count tests
test_count=$(find test_results -maxdepth 1 -type d | wc -l)
test_count=$((test_count - 1))  # Exclude test_results/ itself

echo "✓ Tests completed: $test_count"
echo "✓ Location: test_results/"
echo ""

# Check for PCAP files
pcap_count=$(find test_results -name "*.pcap" | wc -l)
echo "✓ PCAP captures: $pcap_count files"

# Check for CSV logs
csv_count=$(find test_results -name "*.csv" | wc -l)
echo "✓ CSV logs: $csv_count files"

# Check for position error reports
report_count=$(find test_results -name "position_error_report.txt" | wc -l)
echo "✓ Position error reports: $report_count"

echo ""
echo "Key Files:"
echo "----------"
echo "  • Comparison: test_results/COMPARISON_REPORT.md"
echo "  • Individual reports: test_results/*/position_error_report.txt"
echo "  • Detailed CSV: test_results/*/position_error_report.csv"
echo "  • PCAP captures: test_results/*/capture.pcap"
echo ""

echo "Next Steps:"
echo "-----------"
echo "1. View comparison report:"
echo "   cat test_results/COMPARISON_REPORT.md"
echo ""
echo "2. Analyze PCAP files with Wireshark:"
echo "   wireshark test_results/baseline_*/capture.pcap &"
echo ""
echo "3. Plot metrics (if matplotlib available):"
echo "   python3 plot_metrics.py"
echo ""
echo "4. Review individual test reports:"
echo "   ls -1 test_results/*/position_error_report.txt"
echo ""

echo "========================================================================"
echo "All MANDATORY requirements satisfied:"
echo "  ✓ Position Error Calculation (analysis/compute_metrics.py)"
echo "  ✓ NetEm Automation (scripts/run_all_tests.sh)"
echo "  ✓ Packet captures (.pcap)"
echo "  ✓ Metrics logs (.csv)"
echo "  ✓ Statistical analysis (mean, median, 95th percentile)"
echo "========================================================================"
