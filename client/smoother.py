"""
Lightweight smoothing utilities.
For this discrete grid game we do not need fancy movement smoothing,
but this module provides placeholders for interpolation/extrapolation.
"""
import time
import bisect

class Smoother:
    def __init__(self, render_delay_ms=100):
        self.render_delay_ms = render_delay_ms
        # store (timestamp, seq, snapshot) sorted by timestamp, then seq
        self.snapshots = []
        self._seq = 0

    def timestamp_for_display(self):
        return int(time.time() * 1000) - self.render_delay_ms

    def add_snapshot(self, server_ts: int, snapshot):
        # keep buffer ordered and bounded
        self._seq += 1
        bisect.insort(self.snapshots, (server_ts, self._seq, snapshot))
        if len(self.snapshots) > 120:
            self.snapshots = self.snapshots[-120:]

    def get_snapshot(self, now_ms: int):
        target_ts = now_ms - self.render_delay_ms
        # find latest snapshot not newer than target_ts
        idx = bisect.bisect_right(self.snapshots, (target_ts, float('inf'), None)) - 1
        if idx >= 0:
            return self.snapshots[idx][2]
        return None
