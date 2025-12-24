#!/bin/bash

# Automated netem test suite for GridSync
# Tests baseline, loss scenarios, delay with jitter, jitter-only, and combined impairments
# Requires Linux with tc/netem, tcpdump, and Python3

set -e

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

# Configuration
SERVER_PORT=12000
INTERFACE="${INTERFACE:-lo}"  # loopback for local testing
TEST_DURATION=20
UPDATE_HZ=20
CLIENTS=4
RESULTS_DIR="$PROJECT_ROOT/test_results"
LOGS_DIR="$PROJECT_ROOT/logs"
PCAP_ENABLED=true  # Set to false to disable PCAP capture

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

cleanup_netem() {
    log_info "Cleaning up netem qdisc..."
    sudo tc qdisc del dev $INTERFACE root 2>/dev/null || true
}

setup_netem() {
    local loss=$1
    local delay=$2
    local jitter=$3
    
    cleanup_netem
    
    # Build netem command with all impairments
    local netem_cmd="sudo tc qdisc add dev $INTERFACE root netem"
    local has_impairment=false
    
    if [ -n "$loss" ] && [ "$loss" != "0" ]; then
        netem_cmd="$netem_cmd loss ${loss}%"
        has_impairment=true
    fi
    
    if [ -n "$delay" ] && [ "$delay" != "0" ]; then
        if [ -n "$jitter" ] && [ "$jitter" != "0" ]; then
            netem_cmd="$netem_cmd delay ${delay}ms ${jitter}ms"
            log_info "Adding ${delay}ms delay with ±${jitter}ms jitter to $INTERFACE..."
        else
            netem_cmd="$netem_cmd delay ${delay}ms"
            log_info "Adding ${delay}ms delay to $INTERFACE..."
        fi
        has_impairment=true
    elif [ -n "$jitter" ] && [ "$jitter" != "0" ]; then
        # Jitter-only requires a base delay (use 0ms base)
        netem_cmd="$netem_cmd delay 0ms ${jitter}ms"
        log_info "Adding ±${jitter}ms jitter to $INTERFACE..."
        has_impairment=true
    fi
    
    if [ "$has_impairment" = true ]; then
        eval "$netem_cmd"
    else
        log_info "No impairment (baseline)"
    fi
}

run_test() {
    local test_name=$1
    local loss=$2
    local delay=$3
    local jitter=$4
    
    log_info "========================================="
    log_info "Running: $test_name"
    log_info "========================================="
    
    # Create test-specific log directory
    local test_logs="$LOGS_DIR/${test_name}_$(date +%s)"
    mkdir -p "$test_logs"
    
    # Setup netem
    setup_netem "$loss" "$delay" "$jitter"
    
    # Archive directory for this test
    mkdir -p "$RESULTS_DIR"
    local archive_dir="$RESULTS_DIR/${test_name}"
    mkdir -p "$archive_dir"
    
    # Clear old logs
    rm -f "$LOGS_DIR"/*.csv
    
    # Start PCAP capture if enabled
    TCPDUMP_PID=""
    if [ "$PCAP_ENABLED" = true ]; then
        if command -v tcpdump &> /dev/null; then
            local pcap_file="${archive_dir}/capture_${test_name}_$(date +%s).pcap"
            log_info "Starting packet capture: $pcap_file"
            sudo tcpdump -i $INTERFACE -w "$pcap_file" port $SERVER_PORT > /dev/null 2>&1 &
            TCPDUMP_PID=$!
            sleep 0.5
        else
            log_warn "tcpdump not found. PCAP capture disabled. Install with: sudo apt-get install tcpdump"
        fi
    fi
    
    # Start server
    log_info "Starting server..."
    cd "$PROJECT_ROOT"
    python3 server/main_server.py --port $SERVER_PORT --hz $UPDATE_HZ &
    SERVER_PID=$!
    sleep 1
    
    # Start clients
    log_info "Starting $CLIENTS clients..."
    PIDS=()
    for i in $(seq 1 $CLIENTS); do
        python3 client/main_client.py --player $i --nogui --server 127.0.0.1:$SERVER_PORT &
        PIDS+=($!)
        sleep 0.3
    done
    
    # Run test
    log_info "Test running for ${TEST_DURATION}s..."
    sleep $TEST_DURATION
    
    # Stop processes
    log_info "Stopping processes..."
    for pid in "${PIDS[@]}"; do
        kill $pid 2>/dev/null || true
    done
    kill $SERVER_PID 2>/dev/null || true
    sleep 1
    
    # Stop PCAP capture
    if [ -n "$TCPDUMP_PID" ]; then
        log_info "Stopping packet capture..."
        sudo kill $TCPDUMP_PID 2>/dev/null || true
        sleep 0.5
    fi
    
    # Archive logs
    cp "$LOGS_DIR"/*.csv "$archive_dir"/ 2>/dev/null || true
    
    # Count PCAP files for this test
    local pcap_count=$(find "$archive_dir" -name "*.pcap" 2>/dev/null | wc -l)
    if [ "$pcap_count" -gt 0 ]; then
        log_info "PCAP traces saved: $pcap_count file(s)"
    fi
    
    log_info "Results saved to $archive_dir"
    
    # Cleanup
    cleanup_netem
}

# Main test execution
main() {
    log_info "GridSync Phase 2 - netem Test Suite"
    log_info "Project Root: $PROJECT_ROOT"
    
    # Check for required tools
    if ! command -v tc &> /dev/null; then
        log_error "tc (traffic control) not found. Install with: sudo apt-get install iproute2"
        exit 1
    fi
    
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 not found"
        exit 1
    fi
    
    if [ "$PCAP_ENABLED" = true ] && ! command -v tcpdump &> /dev/null; then
        log_warn "tcpdump not found. PCAP capture will be disabled. Install with: sudo apt-get install tcpdump"
        PCAP_ENABLED=false
    fi
    
    mkdir -p "$RESULTS_DIR" "$LOGS_DIR"
    
    # Run all required test scenarios
    log_info "Running Phase 2 test scenarios..."
    
    # Baseline (no impairment)
    run_test "baseline_no_loss" "0" "0" "0"
    
    # Loss scenarios
    run_test "loss_2_percent" "2" "0" "0"
    run_test "loss_5_percent" "5" "0" "0"
    
    # Delay with jitter (100ms ± 10ms)
    run_test "delay_100ms_jitter_10ms" "0" "100" "10"
    
    # Jitter only (50ms ± 20ms) - requires base delay
    run_test "jitter_50ms_20ms" "0" "50" "20"
    
    # Combined: Loss 5% + Delay 100ms ± 10ms
    run_test "combined_loss_5pct_delay_100ms_jitter_10ms" "5" "100" "10"
    
    log_info "========================================="
    log_info "All tests completed!"
    log_info "Results: $RESULTS_DIR"
    if [ "$PCAP_ENABLED" = true ]; then
        log_info "PCAP traces: Check test_results/*/capture_*.pcap"
    fi
    log_info "========================================="
}

# Trap to cleanup on exit
trap cleanup_netem EXIT

main "$@"
