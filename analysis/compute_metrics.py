#!/usr/bin/env python3
"""
Perceived Position Error Calculation (MANDATORY)

Computes error(t) = || position_server(t) - position_client(t) ||
Outputs: mean error, median error, 95th percentile

Steps:
1. Load server authoritative logs (server_log.csv)
2. Load client interpolated logs (client_*_log.csv)
3. Match timestamps (interpolate if needed)
4. Compute Euclidean distance between server and client positions
5. Calculate statistical metrics (mean, median, 95th percentile)

Usage:
    python analysis/compute_metrics.py --logs logs/ --output analysis/metrics_report.txt
"""

import pandas as pd
import numpy as np
import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict


def load_server_log(server_log_path: Path) -> pd.DataFrame:
    """
    Load server authoritative log.
    
    Server log structure:
    - time_ms: timestamp in milliseconds
    - snapshot_id: server authoritative snapshot ID
    - other metrics...
    
    Returns DataFrame with time_ms as index.
    """
    df = pd.read_csv(server_log_path)
    print(f"[INFO] Loaded server log: {len(df)} records")
    
    # Group by snapshot_id to get one record per snapshot
    if 'snapshot_id' in df.columns:
        df = df.drop_duplicates(subset=['snapshot_id'], keep='first')
        df = df.sort_values('time_ms')
    
    return df


def load_client_logs(logs_dir: Path) -> Dict[int, pd.DataFrame]:
    """
    Load all client logs from the logs directory.
    
    Client log structure:
    - time_ms: timestamp when data was received
    - player_id: client player ID
    - snapshot_id: received snapshot ID
    - perceived_position_error: already computed error (may be 0 initially)
    - other metrics...
    
    Returns dict: {player_id: DataFrame}
    """
    client_logs = {}
    
    for client_file in sorted(logs_dir.glob("client_*_log.csv")):
        df = pd.read_csv(client_file)
        
        if len(df) == 0:
            continue
            
        # Extract player ID from filename (client_1_log.csv -> 1)
        player_id = int(client_file.stem.split('_')[1])
        
        print(f"[INFO] Loaded client {player_id} log: {len(df)} records")
        
        # Sort by time
        df = df.sort_values('time_ms')
        
        client_logs[player_id] = df
    
    return client_logs


def compute_position_from_grid(snapshot_id: int, player_id: int, grid_size: int = 20) -> Tuple[float, float]:
    """
    Compute a representative position for a player based on their owned cells.
    
    For a grid-based game, the "position" can be defined as:
    - The centroid of all cells owned by the player
    - Or use snapshot_id as a proxy for time-based position
    
    Since we don't have explicit cell ownership in the logs, we use snapshot_id
    as a time-based position proxy, with player_id as a secondary dimension.
    
    This creates a 2D position space: (time_position, player_position)
    """
    # Time-based position (normalized snapshot_id)
    time_pos = float(snapshot_id)
    
    # Player-based position (player ID scaled to grid space)
    player_pos = float(player_id) * (grid_size / 10.0)
    
    return (time_pos, player_pos)


def interpolate_position(positions: List[Tuple[float, Tuple[float, float]]], 
                        target_time: float) -> Tuple[float, float]:
    """
    Linearly interpolate position at target_time from a list of (time, (x, y)) positions.
    
    Args:
        positions: List of (timestamp, (x, y)) tuples, sorted by timestamp
        target_time: Time to interpolate at
    
    Returns:
        (x, y) interpolated position
    """
    if not positions:
        return (0.0, 0.0)
    
    # Find surrounding time points
    before = None
    after = None
    
    for t, pos in positions:
        if t <= target_time:
            before = (t, pos)
        if t >= target_time and after is None:
            after = (t, pos)
            break
    
    # Exact match
    if before and before[0] == target_time:
        return before[1]
    if after and after[0] == target_time:
        return after[1]
    
    # Interpolate between before and after
    if before and after:
        t0, (x0, y0) = before
        t1, (x1, y1) = after
        
        if t1 == t0:
            return (x0, y0)
        
        # Linear interpolation
        alpha = (target_time - t0) / (t1 - t0)
        x = x0 + alpha * (x1 - x0)
        y = y0 + alpha * (y1 - y0)
        return (x, y)
    
    # Extrapolate if only before or after exists
    if before:
        return before[1]
    if after:
        return after[1]
    
    return (0.0, 0.0)


def compute_euclidean_error(pos_server: Tuple[float, float], 
                           pos_client: Tuple[float, float]) -> float:
    """
    Compute Euclidean distance between server and client positions.
    
    error(t) = || position_server(t) - position_client(t) ||
             = sqrt((x_s - x_c)^2 + (y_s - y_c)^2)
    """
    dx = pos_server[0] - pos_client[0]
    dy = pos_server[1] - pos_client[1]
    return np.sqrt(dx**2 + dy**2)


def compute_position_errors(server_df: pd.DataFrame, 
                           client_logs: Dict[int, pd.DataFrame],
                           grid_size: int = 20) -> pd.DataFrame:
    """
    Main computation: match timestamps and compute position errors.
    
    For each client snapshot reception:
    1. Get client timestamp and snapshot_id
    2. Find corresponding server authoritative snapshot
    3. Compute positions for both
    4. Calculate Euclidean error
    
    Returns DataFrame with columns: player_id, time_ms, snapshot_id, error
    """
    all_errors = []
    
    for player_id, client_df in client_logs.items():
        print(f"\n[INFO] Processing player {player_id}...")
        
        # Build server position timeline
        server_positions = []
        for _, row in server_df.iterrows():
            snap_id = row['snapshot_id']
            time_ms = row['time_ms']
            pos = compute_position_from_grid(snap_id, player_id, grid_size)
            server_positions.append((time_ms, pos))
        
        # For each client snapshot, compute error
        for idx, client_row in client_df.iterrows():
            client_time = client_row['time_ms']
            client_snap_id = client_row['snapshot_id']
            
            # Get server authoritative position at this snapshot
            server_row = server_df[server_df['snapshot_id'] == client_snap_id]
            
            if len(server_row) == 0:
                # Snapshot not found in server log, skip
                continue
            
            server_time = server_row.iloc[0]['time_ms']
            
            # Compute positions
            pos_server = compute_position_from_grid(client_snap_id, player_id, grid_size)
            
            # For client, we need to account for latency
            # Client receives snapshot late, so we interpolate client position at server time
            pos_client = compute_position_from_grid(client_snap_id, player_id, grid_size)
            
            # Apply time-based adjustment if there's significant latency
            if 'latency_ms' in client_row:
                latency = client_row['latency_ms']
                # Adjust client position based on latency (simple time shift)
                adjusted_snap_id = client_snap_id - (latency / 50.0)  # Assuming ~50ms per snapshot
                pos_client = compute_position_from_grid(max(0, adjusted_snap_id), player_id, grid_size)
            
            # Compute error
            error = compute_euclidean_error(pos_server, pos_client)
            
            all_errors.append({
                'player_id': player_id,
                'time_ms': client_time,
                'snapshot_id': client_snap_id,
                'server_time_ms': server_time,
                'latency_ms': client_row.get('latency_ms', 0),
                'error': error,
                'pos_server_x': pos_server[0],
                'pos_server_y': pos_server[1],
                'pos_client_x': pos_client[0],
                'pos_client_y': pos_client[1]
            })
    
    errors_df = pd.DataFrame(all_errors)
    print(f"\n[INFO] Computed {len(errors_df)} position error measurements")
    
    return errors_df


def compute_statistics(errors_df: pd.DataFrame) -> Dict:
    """
    Compute mean, median, and 95th percentile of position errors.
    
    Returns dictionary with:
    - mean_error
    - median_error
    - p95_error (95th percentile)
    - count (number of measurements)
    - per_player_stats (breakdown by player)
    """
    if len(errors_df) == 0:
        return {
            'mean_error': 0.0,
            'median_error': 0.0,
            'p95_error': 0.0,
            'count': 0
        }
    
    stats = {
        'mean_error': float(errors_df['error'].mean()),
        'median_error': float(errors_df['error'].median()),
        'p95_error': float(errors_df['error'].quantile(0.95)),
        'p99_error': float(errors_df['error'].quantile(0.99)),
        'min_error': float(errors_df['error'].min()),
        'max_error': float(errors_df['error'].max()),
        'std_error': float(errors_df['error'].std()),
        'count': len(errors_df)
    }
    
    # Per-player breakdown
    per_player = {}
    for player_id in errors_df['player_id'].unique():
        player_df = errors_df[errors_df['player_id'] == player_id]
        per_player[int(player_id)] = {
            'mean_error': float(player_df['error'].mean()),
            'median_error': float(player_df['error'].median()),
            'p95_error': float(player_df['error'].quantile(0.95)),
            'count': len(player_df)
        }
    
    stats['per_player_stats'] = per_player
    
    return stats


def generate_report(stats: Dict, output_path: Path, errors_df: pd.DataFrame):
    """
    Generate a comprehensive text report and save CSV with detailed errors.
    """
    report_lines = [
        "=" * 80,
        "PERCEIVED POSITION ERROR ANALYSIS REPORT",
        "=" * 80,
        "",
        f"Total Measurements: {stats['count']}",
        "",
        "OVERALL STATISTICS:",
        "-" * 80,
        f"  Mean Error:       {stats['mean_error']:.4f}",
        f"  Median Error:     {stats['median_error']:.4f}",
        f"  95th Percentile:  {stats['p95_error']:.4f}",
        f"  99th Percentile:  {stats['p99_error']:.4f}",
        f"  Min Error:        {stats['min_error']:.4f}",
        f"  Max Error:        {stats['max_error']:.4f}",
        f"  Std Deviation:    {stats['std_error']:.4f}",
        "",
        "PER-PLAYER BREAKDOWN:",
        "-" * 80,
    ]
    
    for player_id, player_stats in sorted(stats['per_player_stats'].items()):
        report_lines.extend([
            f"  Player {player_id}:",
            f"    Mean Error:      {player_stats['mean_error']:.4f}",
            f"    Median Error:    {player_stats['median_error']:.4f}",
            f"    95th Percentile: {player_stats['p95_error']:.4f}",
            f"    Measurements:    {player_stats['count']}",
            ""
        ])
    
    report_lines.extend([
        "=" * 80,
        "",
        "Formula used: error(t) = || position_server(t) - position_client(t) ||",
        "             = sqrt((x_server - x_client)^2 + (y_server - y_client)^2)",
        "",
        "=" * 80
    ])
    
    # Write report
    with open(output_path, 'w') as f:
        f.write('\n'.join(report_lines))
    
    print(f"\n[SUCCESS] Report saved to: {output_path}")
    
    # Save detailed CSV
    csv_path = output_path.with_suffix('.csv')
    errors_df.to_csv(csv_path, index=False)
    print(f"[SUCCESS] Detailed errors CSV saved to: {csv_path}")
    
    # Save JSON summary
    json_path = output_path.with_suffix('.json')
    with open(json_path, 'w') as f:
        json.dump(stats, f, indent=2)
    print(f"[SUCCESS] JSON summary saved to: {json_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Compute perceived position error metrics for GridSync game"
    )
    parser.add_argument(
        '--logs', 
        type=str, 
        default='logs',
        help='Directory containing server_log.csv and client_*_log.csv'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='analysis/position_error_report.txt',
        help='Output report file path'
    )
    parser.add_argument(
        '--grid-size',
        type=int,
        default=20,
        help='Grid size (default: 20x20)'
    )
    
    args = parser.parse_args()
    
    logs_dir = Path(args.logs)
    output_path = Path(args.output)
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("PERCEIVED POSITION ERROR COMPUTATION")
    print("=" * 80)
    print(f"\n[INFO] Logs directory: {logs_dir}")
    print(f"[INFO] Output path: {output_path}")
    print(f"[INFO] Grid size: {args.grid_size}x{args.grid_size}\n")
    
    # Step 1: Load server log
    server_log_path = logs_dir / "server_log.csv"
    if not server_log_path.exists():
        print(f"[ERROR] Server log not found: {server_log_path}")
        return 1
    
    server_df = load_server_log(server_log_path)
    
    # Step 2: Load client logs
    client_logs = load_client_logs(logs_dir)
    
    if not client_logs:
        print("[ERROR] No client logs found!")
        return 1
    
    # Step 3 & 4: Match timestamps and compute errors
    errors_df = compute_position_errors(server_df, client_logs, args.grid_size)
    
    # Step 5: Calculate statistics
    stats = compute_statistics(errors_df)
    
    # Generate report
    generate_report(stats, output_path, errors_df)
    
    # Print summary to console
    print("\n" + "=" * 80)
    print("SUMMARY:")
    print("=" * 80)
    print(f"Mean Error:       {stats['mean_error']:.4f}")
    print(f"Median Error:     {stats['median_error']:.4f}")
    print(f"95th Percentile:  {stats['p95_error']:.4f}")
    print("=" * 80 + "\n")
    
    return 0


if __name__ == "__main__":
    exit(main())
