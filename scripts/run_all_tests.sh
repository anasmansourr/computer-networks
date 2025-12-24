#!/bin/bash

################################################################################
# NetEm Automation Script (MANDATORY)
# 
# Comprehensive test automation for GridSync project using Linux tc/netem
# 
# Features:
# - Applies network impairments: packet loss (2%, 5%), delay (100ms)
# - Starts server and multiple clients (2-4 clients)
# - Captures network traffic (.pcap files)
# - Logs metrics (.csv files)
# - Ensures reproducibility for grading
# 
# Requirements:
# - Linux with tc (traffic control) and netem
# - tcpdump for packet capture
# - Python 3 with required dependencies
# - sudo privileges for tc and tcpdump
# 
# Usage:
#   sudo ./scripts/run_all_tests.sh
#   sudo ./scripts/run_all_tests.sh --interface eth0 --clients 4
# 
################################################################################

set -e  # Exit on error

# Parse command line arguments
INTERFACE="${INTERFACE:-lo}"  # Default to loopback
CLIENTS=4
TEST_DURATION=30
SERVER_PORT=12000
UPDATE_HZ=20
REDUNDANCY_K=2

while [[ $# -gt 0 ]]; do
    case $1 in
        --interface)
            INTERFACE="$2"
            shift 2
            ;;
        --clients)
            CLIENTS="$2"
            shift 2
            ;;
        --duration)
            TEST_DURATION="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --interface IF    Network interface (default: lo)"
            echo "  --clients N       Number of clients (default: 4)"
            echo "  --duration SECS   Test duration in seconds (default: 30)"
            echo "  --help            Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Detect project root
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

# Output directories
RESULTS_DIR="$PROJECT_ROOT/test_results"
LOGS_DIR="$PROJECT_ROOT/logs"
ANALYSIS_DIR="$PROJECT_ROOT/analysis"

# Colors for pretty output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

################################################################################
# Helper Functions
################################################################################

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_section() {
    echo ""
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}$(printf '=%.0s' {1..80})${NC}"
}

log_test() {
    echo ""
    echo -e "${BLUE}>>> $1${NC}"
}

cleanup_netem() {
    log_info "Removing netem qdisc from $INTERFACE..."
    sudo tc qdisc del dev "$INTERFACE" root 2>/dev/null || true
}

setup_netem() {
    local loss=$1
    local delay=$2
    local jitter=$3
    
    # Clean existing qdisc first
    cleanup_netem
    sleep 0.5
    
    # Build netem command
    local netem_cmd="sudo tc qdisc add dev $INTERFACE root netem"
    local has_impairment=false
    local description=""
    
    # Add packet loss
    if [ -n "$loss" ] && [ "$loss" != "0" ]; then
        netem_cmd="$netem_cmd loss ${loss}%"
        has_impairment=true
        description="${description}${loss}% loss"
    fi
    
    # Add delay with optional jitter
    if [ -n "$delay" ] && [ "$delay" != "0" ]; then
        if [ -n "$jitter" ] && [ "$jitter" != "0" ]; then
            netem_cmd="$netem_cmd delay ${delay}ms ${jitter}ms distribution normal"
            has_impairment=true
            description="${description:+$description, }${delay}ms delay ±${jitter}ms jitter"
        else
            netem_cmd="$netem_cmd delay ${delay}ms"
            has_impairment=true
            description="${description:+$description, }${delay}ms delay"
        fi
    elif [ -n "$jitter" ] && [ "$jitter" != "0" ]; then
        # Jitter only (requires a small base delay)
        netem_cmd="$netem_cmd delay 1ms ${jitter}ms distribution normal"
        has_impairment=true
        description="${description:+$description, }±${jitter}ms jitter"
    fi
    
    # Apply netem settings
    if [ "$has_impairment" = true ]; then
        log_info "Applying netem: $description"
        eval "$netem_cmd"
        
        # Verify settings
        log_info "Verifying netem configuration..."
        sudo tc qdisc show dev "$INTERFACE" | grep netem
    else
        log_info "Baseline test: No network impairment"
    fi
}

kill_processes() {
    local pids=("$@")
    for pid in "${pids[@]}"; do
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null || true
        fi
    done
}

run_test() {
    local test_name=$1
    local loss=$2
    local delay=$3
    local jitter=$4
    
    log_section "TEST: $test_name"
    
    # Create test-specific directories
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local test_dir="$RESULTS_DIR/${test_name}_${timestamp}"
    mkdir -p "$test_dir"
    
    # Setup network impairment
    setup_netem "$loss" "$delay" "$jitter"
    sleep 1
    
    # Clear old logs
    rm -f "$LOGS_DIR"/*.csv
    
    # Start PCAP capture
    local pcap_file="$test_dir/capture.pcap"
    log_info "Starting packet capture: $pcap_file"
    sudo tcpdump -i "$INTERFACE" -w "$pcap_file" "port $SERVER_PORT" > /dev/null 2>&1 &
    local TCPDUMP_PID=$!
    sleep 1
    
    # Start server
    log_info "Starting server on port $SERVER_PORT (${UPDATE_HZ} Hz, k=${REDUNDANCY_K})..."
    python3 -m server.main_server --port "$SERVER_PORT" --hz "$UPDATE_HZ" --k "$REDUNDANCY_K" \
        > "$test_dir/server_stdout.log" 2>&1 &
    local SERVER_PID=$!
    sleep 2
    
    # Verify server is running
    if ! kill -0 "$SERVER_PID" 2>/dev/null; then
        log_error "Server failed to start! Check $test_dir/server_stdout.log"
        cleanup_netem
        kill "$TCPDUMP_PID" 2>/dev/null || true
        return 1
    fi
    
    # Start clients
    log_info "Starting $CLIENTS clients..."
    local CLIENT_PIDS=()
    for i in $(seq 1 $CLIENTS); do
        python3 -m client.main_client --player "$i" --nogui --server "127.0.0.1:$SERVER_PORT" \
            > "$test_dir/client_${i}_stdout.log" 2>&1 &
        CLIENT_PIDS+=($!)
        sleep 0.5
    done
    
    # Verify clients started
    sleep 1
    local running_clients=0
    for pid in "${CLIENT_PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            ((running_clients++))
        fi
    done
    log_info "Running clients: $running_clients/$CLIENTS"
    
    # Run test
    log_info "Test running for ${TEST_DURATION} seconds..."
    for i in $(seq 1 $TEST_DURATION); do
        sleep 1
        if [ $((i % 5)) -eq 0 ]; then
            echo -n "."
        fi
    done
    echo ""
    
    # Stop all processes
    log_info "Stopping clients..."
    kill_processes "${CLIENT_PIDS[@]}"
    sleep 1
    
    log_info "Stopping server..."
    kill "$SERVER_PID" 2>/dev/null || true
    sleep 1
    
    log_info "Stopping packet capture..."
    sudo kill "$TCPDUMP_PID" 2>/dev/null || true
    sleep 1
    
    # Archive logs
    log_info "Archiving logs to $test_dir..."
    if [ -d "$LOGS_DIR" ]; then
        cp "$LOGS_DIR"/*.csv "$test_dir/" 2>/dev/null || log_warn "No CSV logs found"
    fi
    
    # Save test metadata
    cat > "$test_dir/test_info.txt" << EOF
Test Name: $test_name
Date: $(date)
Interface: $INTERFACE
Clients: $CLIENTS
Duration: ${TEST_DURATION}s
Server Port: $SERVER_PORT
Update Rate: ${UPDATE_HZ} Hz
Redundancy: k=${REDUNDANCY_K}

Network Conditions:
  Packet Loss: ${loss}%
  Delay: ${delay}ms
  Jitter: ${jitter}ms
EOF
    
    # Verify PCAP was captured
    if [ -f "$pcap_file" ]; then
        local pcap_size=$(stat -f%z "$pcap_file" 2>/dev/null || stat -c%s "$pcap_file" 2>/dev/null)
        log_info "PCAP file size: $pcap_size bytes"
    else
        log_warn "PCAP file not found: $pcap_file"
    fi
    
    # Count captured packets
    if command -v capinfos &> /dev/null && [ -f "$pcap_file" ]; then
        log_info "Analyzing PCAP..."
        capinfos "$pcap_file" > "$test_dir/pcap_info.txt" 2>&1 || true
    fi
    
    log_info "Test completed: $test_name"
    log_info "Results saved to: $test_dir"
    
    # Cleanup netem
    cleanup_netem
    sleep 1
}

################################################################################
# Pre-flight Checks
################################################################################

preflight_checks() {
    log_section "Pre-flight Checks"
    
    local checks_passed=true
    
    # Check for root/sudo
    if [ "$EUID" -ne 0 ]; then
        log_error "This script must be run as root or with sudo"
        checks_passed=false
    fi
    
    # Check for tc
    if ! command -v tc &> /dev/null; then
        log_error "tc (traffic control) not found. Install: sudo apt-get install iproute2"
        checks_passed=false
    else
        log_info "tc found: $(tc -Version 2>&1 | head -n1)"
    fi
    
    # Check for tcpdump
    if ! command -v tcpdump &> /dev/null; then
        log_error "tcpdump not found. Install: sudo apt-get install tcpdump"
        checks_passed=false
    else
        log_info "tcpdump found: $(tcpdump --version 2>&1 | head -n1)"
    fi
    
    # Check for Python 3
    if ! command -v python3 &> /dev/null; then
        log_error "python3 not found"
        checks_passed=false
    else
        log_info "python3 found: $(python3 --version)"
    fi
    
    # Check network interface
    if ! ip link show "$INTERFACE" &> /dev/null; then
        log_error "Network interface not found: $INTERFACE"
        log_info "Available interfaces:"
        ip link show | grep "^[0-9]" | awk '{print "  - " $2}' | sed 's/:$//'
        checks_passed=false
    else
        log_info "Network interface: $INTERFACE"
    fi
    
    # Check for Python dependencies
    log_info "Checking Python dependencies..."
    python3 -c "import pandas, numpy" 2>/dev/null && log_info "pandas, numpy: OK" || log_warn "pandas/numpy not found (needed for analysis)"
    
    if [ "$checks_passed" = false ]; then
        log_error "Pre-flight checks failed. Please fix the issues above."
        exit 1
    fi
    
    log_info "All pre-flight checks passed!"
}

################################################################################
# Main Test Suite
################################################################################

main() {
    log_section "GridSync NetEm Test Suite (MANDATORY)"
    echo "Project Root: $PROJECT_ROOT"
    echo "Interface: $INTERFACE"
    echo "Clients: $CLIENTS"
    echo "Duration: ${TEST_DURATION}s"
    echo ""
    
    # Run pre-flight checks
    preflight_checks
    
    # Create directories
    mkdir -p "$RESULTS_DIR" "$LOGS_DIR" "$ANALYSIS_DIR"
    
    # Test scenarios (MANDATORY as per specification)
    log_section "Running Test Scenarios"
    
    # 1. Baseline (no impairment)
    run_test "baseline" "0" "0" "0"
    
    # 2. Packet Loss 2%
    run_test "loss_2pct" "2" "0" "0"
    
    # 3. Packet Loss 5%
    run_test "loss_5pct" "5" "0" "0"
    
    # 4. Delay 100ms
    run_test "delay_100ms" "0" "100" "0"
    
    # 5. Combined: 5% loss + 100ms delay
    run_test "loss_5pct_delay_100ms" "5" "100" "0"
    
    # 6. Delay with jitter (100ms ± 10ms)
    run_test "delay_100ms_jitter_10ms" "0" "100" "10"
    
    # Summary
    log_section "Test Suite Complete!"
    log_info "All tests completed successfully"
    log_info "Results directory: $RESULTS_DIR"
    log_info ""
    log_info "Next steps:"
    log_info "  1. Run position error analysis:"
    log_info "     python3 analysis/compute_metrics.py --logs <test_dir>"
    log_info "  2. Process and plot metrics:"
    log_info "     python3 process_metrics.py"
    log_info "     python3 plot_metrics.py"
    log_info "  3. Analyze PCAP files with Wireshark:"
    log_info "     wireshark $RESULTS_DIR/*/capture.pcap"
    
    # List all test directories
    log_info ""
    log_info "Test directories created:"
    ls -1dt "$RESULTS_DIR"/*/ | head -10 | while read dir; do
        echo "  - $(basename "$dir")"
    done
}

# Trap to ensure cleanup on exit
trap cleanup_netem EXIT

# Run main
main "$@"
