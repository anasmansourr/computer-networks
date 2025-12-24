"""
A simple conflict resolver: FIFO ordering by server receive time (first-come wins).
Inputs are queued; apply_queued processes them.
"""
import threading
import time
from typing import List, Tuple
from shared.constants import timestamp_ms

class ConflictResolver:
    def __init__(self, game_state):
        self.gs = game_state
        self.queue = []  # list of (recv_ts, player_id, cell_id, addr)
        self.lock = threading.Lock()

    def queue_input(self, player_id: int, cell_id: int, client_ts: int, addr=None):
        with self.lock:
            self.queue.append((timestamp_ms(), player_id, cell_id, addr))

    def apply_queued(self):
        """
        Apply queued inputs in FIFO order. Returns list of applied decisions.
        """
        applied = []
        with self.lock:
            q = sorted(self.queue, key=lambda x: x[0])  # sort by recv_ts
            self.queue = []
        for recv_ts, player_id, cell_id, addr in q:
            success = self.gs.apply_claim(player_id, cell_id)
            applied.append((player_id, cell_id, success))
        return applied
