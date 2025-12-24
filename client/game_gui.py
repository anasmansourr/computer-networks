"""
Simple tkinter GUI for the 20x20 grid.
Click cell to send input to server.
"""
import tkinter as tk
from tkinter import messagebox
import threading
from shared.constants import GRID_N
import time

CELL_SIZE = 24
PADDING = 2

class GridGUI:
    def __init__(self, network_client, player_id=1):
        self.net = network_client
        self.player_id = player_id
        self.root = tk.Tk()
        self.root.title(f"GridSync Client {player_id}")
        width = CELL_SIZE * GRID_N + 2*PADDING
        height = CELL_SIZE * GRID_N + 2*PADDING
        self.canvas = tk.Canvas(self.root, width=width, height=height)
        self.canvas.pack()
        self.cells = {}
        self._draw_grid()
        # map to store owner: cell_id -> owner
        self.owned = {}
        # periodic UI update to reflect latest snapshot
        self.root.after(200, self.periodic_update)

    def _draw_grid(self):
        for r in range(GRID_N):
            for c in range(GRID_N):
                x0 = PADDING + c*CELL_SIZE
                y0 = PADDING + r*CELL_SIZE
                x1 = x0 + CELL_SIZE
                y1 = y0 + CELL_SIZE
                cell = self.canvas.create_rectangle(x0, y0, x1, y1, fill="white", outline="gray")
                idx = r*GRID_N + c
                self.cells[idx] = cell
                # bind click event
                self.canvas.tag_bind(cell, "<Button-1>", lambda ev, idx=idx: self.on_click(idx))

    def on_click(self, cell_id):
        # ask network client to send input
        self.net.send_input(cell_id)

    def apply_snapshot(self, snapshot):
        # snapshot: dict with "owned" key containing list of (cell_id, owner)
        # update canvas colors
        owners = {}
        snapshot_owned = snapshot.get("owned", [])
        for cid, owner in snapshot_owned:
            owners[cid] = owner
        self.owned = owners

    def periodic_update(self):
        # refresh UI from latest snapshot stored in network client
        snap = self.net.get_latest_snapshot()
        if snap is not None:
            self.apply_snapshot(snap)
            # color cells
            for cid in range(GRID_N*GRID_N):
                owner = self.owned.get(cid, 0)
                color = "white"
                if owner != 0:
                    # pick a color per owner (deterministic)
                    color = f"#{(owner*40)%256:02x}{(owner*80)%256:02x}{(owner*120)%256:02x}"
                self.canvas.itemconfig(self.cells[cid], fill=color)
        if getattr(self.net, "game_over", False) and not getattr(self, "_notified_game_over", False):
            self._notified_game_over = True
            winner = getattr(self.net, "winner", None)
            msg = "Game Over"
            if winner:
                msg = f"Game Over - Winner: Player {winner}"
            try:
                messagebox.showinfo("GridSync", msg)
            except Exception:
                print(msg)
        self.root.after(200, self.periodic_update)

    def run(self):
        self.root.mainloop()
