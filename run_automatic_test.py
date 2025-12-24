"""
Automatic Test Runner for GridSync (Windows/Mac/Linux compatible)

This script runs the game automatically for a specified duration,
then analyzes the position error metrics.

Usage:
    python run_automatic_test.py --duration 30
"""

import subprocess
import time
import argparse
import sys
import os
from pathlib import Path

def run_automatic_test(duration=30, analyze=True):
    """
    Run automatic game test and optionally analyze results.
    
    Args:
        duration: How long to run the test in seconds
        analyze: Whether to run position error analysis after test
    """
    print("=" * 80)
    print("GridSync Automatic Test Runner")
    print("=" * 80)
    print(f"\nTest Duration: {duration} seconds")
    print(f"Analysis: {'Enabled' if analyze else 'Disabled'}")
    print("")
    
    # Get project root
    root = Path(__file__).parent.resolve()
    
    # Clear old logs
    logs_dir = root / "logs"
    if logs_dir.exists():
        print("[INFO] Clearing old logs...")
        for log_file in logs_dir.glob("*.csv"):
            try:
                log_file.unlink()
            except:
                pass
    
    # Start the game
    print("\n[STEP 1/3] Starting automatic game...")
    print("-" * 80)
    
    game_process = subprocess.Popen(
        [sys.executable, "run_game.py"],
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True
    )
    
    # Give it time to start
    time.sleep(3)
    
    print("[INFO] Game running in automatic mode...")
    print("[INFO] Clients are sending random inputs automatically.")
    print(f"[INFO] Test will run for {duration} seconds...")
    
    # Show countdown
    for remaining in range(duration, 0, -5):
        print(f"[INFO] Time remaining: {remaining} seconds...")
        time.sleep(5)
    
    # Stop the game
    print("\n[INFO] Stopping game...")
    game_process.terminate()
    
    try:
        game_process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        game_process.kill()
    
    print("[INFO] Game stopped.")
    
    # Check logs were created
    print("\n[STEP 2/3] Verifying logs...")
    print("-" * 80)
    
    log_files = list(logs_dir.glob("*.csv")) if logs_dir.exists() else []
    
    if not log_files:
        print("[ERROR] No log files generated!")
        print("[ERROR] Test may have failed to run properly.")
        return False
    
    print(f"[SUCCESS] Found {len(log_files)} log files:")
    for log_file in log_files:
        size = log_file.stat().st_size
        print(f"  - {log_file.name} ({size:,} bytes)")
    
    # Run analysis if requested
    if analyze:
        print("\n[STEP 3/3] Running position error analysis...")
        print("-" * 80)
        
        analysis_script = root / "analysis" / "compute_metrics.py"
        
        if not analysis_script.exists():
            print("[ERROR] Analysis script not found!")
            return False
        
        # Create output directory
        analysis_dir = root / "analysis"
        analysis_dir.mkdir(exist_ok=True)
        
        # Run analysis
        result = subprocess.run(
            [sys.executable, str(analysis_script), 
             "--logs", str(logs_dir),
             "--output", str(analysis_dir / "automatic_test_report.txt")],
            cwd=str(root),
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("[SUCCESS] Position error analysis completed!")
            print("")
            print("Output files:")
            print(f"  - {analysis_dir / 'automatic_test_report.txt'}")
            print(f"  - {analysis_dir / 'automatic_test_report.csv'}")
            print(f"  - {analysis_dir / 'automatic_test_report.json'}")
            
            # Show summary
            report_file = analysis_dir / "automatic_test_report.txt"
            if report_file.exists():
                print("\n" + "=" * 80)
                print("RESULTS SUMMARY:")
                print("=" * 80)
                with open(report_file, 'r') as f:
                    lines = f.readlines()
                    in_stats = False
                    for line in lines:
                        if "OVERALL STATISTICS" in line:
                            in_stats = True
                        if in_stats:
                            print(line.rstrip())
                            if "PER-PLAYER" in line:
                                break
        else:
            print("[ERROR] Analysis failed!")
            print(result.stderr)
            return False
    else:
        print("\n[STEP 3/3] Skipping analysis (--no-analyze flag used)")
    
    print("\n" + "=" * 80)
    print("TEST COMPLETE!")
    print("=" * 80)
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Run automatic GridSync game test with analysis"
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=30,
        help='Test duration in seconds (default: 30)'
    )
    parser.add_argument(
        '--no-analyze',
        action='store_true',
        help='Skip position error analysis'
    )
    
    args = parser.parse_args()
    
    success = run_automatic_test(
        duration=args.duration,
        analyze=not args.no_analyze
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
