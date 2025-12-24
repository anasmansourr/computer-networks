"""
Game state: Grid Clash 20x20 simple authoritative logic.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

GRID_N = 20  # 20x20 grid

@dataclass
class GameState:
    # cell_id -> player_id (0 means unclaimed)
    grid: Dict[int, int] = field(default_factory=dict)

    def __post_init__(self):
        for i in range(GRID_N * GRID_N):
            self.grid[i] = 0

    def apply_claim(self, player_id: int, cell_id: int) -> bool:
        """
        Try to claim a cell. Return True if claimed, False if already claimed.
        """
        if cell_id < 0 or cell_id >= GRID_N*GRID_N:
            return False
        if self.grid[cell_id] == 0:
            self.grid[cell_id] = player_id
            return True
        return False

    def generate_snapshot(self) -> List[Tuple[int, int]]:
        """Return list of (cell_id, owner) for claimed cells."""
        return [(cid, owner) for cid, owner in self.grid.items() if owner != 0]

    def scoreboard(self) -> Dict[int, int]:
        counts = {}
        for owner in self.grid.values():
            if owner == 0: continue
            counts.setdefault(owner, 0)
            counts[owner] += 1
        return counts

    def is_full(self) -> bool:
        # grid is full when no zeros remain
        return all(owner != 0 for owner in self.grid.values())

    def top_scorer(self) -> int:
        scores = self.scoreboard()
        if not scores:
            return 0
        # return player with max claimed cells (lowest player id breaks ties)
        return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
