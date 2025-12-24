#!/usr/bin/env python3
"""
Main server process for GridSync project.
Authoritative game state, snapshot broadcast, handles client INIT and INPUT messages.
"""
import socket
import threading
import time
import struct
import json
import psutil
import os
from shared import protocol, constants, packet_formats
from shared.constants import LOG_DIR
from server.game_logic import GameState
from server.client_manager import ClientManager
from server.conflict_resolver import ConflictResolver
from shared.packet_formats import pack_snapshot_bytes, unpack_input_payload, pack_events, unpack_ack
from shared.protocol import MSG_INIT, MSG_INPUT, MSG_SNAPSHOT, MSG_ACK, MSG_EVENT, EVENT_ACQUIRE, EVENT_GAME_OVER, ACK_EVENT, pack_packet, unpack_packet, fits_mtu
from shared.constants import SERVER_PORT
from pathlib import Path
from shared.constants import ensure_logdir
from shared.constants import timestamp_ms
from shared.constants import CSVLogger

ensure_logdir()

class Server:
    def __init__(self, host="0.0.0.0", port=SERVER_PORT, update_hz=20, redundancy_k=2):
        self.addr = (host, port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(self.addr)
        self.update_hz = update_hz
        self.redundancy_k = redundancy_k
        self.clients = ClientManager()
        self.gs = GameState()
        self.resolver = ConflictResolver(self.gs)
        self.seq_num = 0
        self.snapshot_id = 0
        self.history = []  # list of bytes (packed snapshots) newest first
        self.running = False
        self.lock = threading.Lock()
        self.event_id = 0
        # each event: {event_id, kind, cell_id, player_id, ts, acked:set(client_ids)}
        self.pending_events = []
        self.game_over_sent = False
        self.logger = CSVLogger(Path(LOG_DIR) / "server_log.csv",
                                ["time_ms", "client", "snapshot_id", "seq_num", "bytes", "cpu_percent", 
                                 "update_frequency_hz", "redundancy_count", "payload_size"])
        self.process = psutil.Process(os.getpid())

    def start(self):
        self.running = True
        threading.Thread(target=self.recv_loop, daemon=True).start()
        threading.Thread(target=self.broadcast_loop, daemon=True).start()
        print(f"[Server] Listening on {self.addr}")

    def stop(self):
        self.running = False
        self.sock.close()

    def _mark_event_acked(self, event_id: int, addr):
        cid = self.clients.addr2id.get(addr)
        if cid is None:
            return
        for ev in self.pending_events:
            if ev["event_id"] == event_id:
                ev["acked"].add(cid)
        # drop fully acked events to keep queue small
        self.pending_events = [ev for ev in self.pending_events if len(ev["acked"]) < len(self.clients.addr2id)]

    def _enqueue_event(self, kind: int, cell_id: int, player_id: int):
        self.event_id += 1
        self.pending_events.append({
            "event_id": self.event_id,
            "kind": kind,
            "cell_id": cell_id,
            "player_id": player_id,
            "ts": timestamp_ms(),
            "acked": set()
        })
        # keep only recent events to limit payload size
        if len(self.pending_events) > 50:
            self.pending_events = self.pending_events[-50:]

    def _events_for_client(self, client_id):
        # return events not yet acked by this client (up to 5 to bound size)
        events = []
        for ev in self.pending_events:
            if client_id not in ev["acked"]:
                events.append(ev)
            if len(events) >= 5:
                break
        return events

    def recv_loop(self):
        while self.running:
            try:
                data, addr = self.sock.recvfrom(65535)
            except Exception:
                break
            try:
                hdr, payload = unpack_packet(data)
            except Exception:
                continue
            if hdr["protocol_id"] != protocol.PROTOCOL_ID:
                continue

            if hdr["msg_type"] == MSG_INIT:
                # register client
                cid = self.clients.register(addr)
                print(f"[Server] Registered client {cid} @ {addr}")
                ack = pack_packet(MSG_ACK, snapshot_id=0, seq_num=self.seq_num, payload=b"", redundant_count=0)
                self.sock.sendto(ack, addr)

            elif hdr["msg_type"] == MSG_INPUT:
                try:
                    player_id, cell_id, ts = unpack_input_payload(payload)
                except Exception:
                    continue
                # resolve input (server timestamping)
                self.resolver.queue_input(player_id, cell_id, ts, addr)
                try:
                    cpu_percent = self.process.cpu_percent(interval=0.01)
                except:
                    cpu_percent = 0.0
                self.logger.log({
                    "time_ms": timestamp_ms(),
                    "client": f"{addr[0]}:{addr[1]}",
                    "snapshot_id": self.snapshot_id,
                    "seq_num": self.seq_num,
                    "bytes": len(data),
                    "cpu_percent": cpu_percent,
                    "update_frequency_hz": self.update_hz,
                    "redundancy_count": self.redundancy_k,
                    "payload_size": len(payload)
                })
            elif hdr["msg_type"] == MSG_ACK:
                try:
                    ack_type, ack_id = unpack_ack(payload)
                except Exception:
                    continue
                if ack_type == ACK_EVENT:
                    self._mark_event_acked(ack_id, addr)
            # ignore other message types on server receive

    def broadcast_loop(self):
        interval = 1.0 / self.update_hz
        while self.running:
            t0 = time.time()
            # Apply queued inputs (resolve conflicts)
            applied = self.resolver.apply_queued()
            for player_id, cell_id, success in applied:
                if success:
                    self._enqueue_event(EVENT_ACQUIRE, cell_id, player_id)
            # Check for game over
            if self.gs.is_full() and not self.game_over_sent:
                winner = self.gs.top_scorer()
                self._enqueue_event(EVENT_GAME_OVER, cell_id=0, player_id=winner)
                self.game_over_sent = True
            # Build snapshot
            self.snapshot_id += 1
            snapshot_bytes = pack_snapshot_bytes(self.snapshot_id, timestamp_ms(), self.gs)
            # Get current CPU usage
            try:
                cpu_percent = self.process.cpu_percent(interval=0.01)
            except:
                cpu_percent = 0.0
            # store history
            with self.lock:
                self.seq_num += 1
                self.history.insert(0, snapshot_bytes)
                if len(self.history) > 50:
                    self.history = self.history[:50]
                # Send to each registered client
                for addr, client_id in self.clients.all_clients():
                    # include redundancy up to K while fitting MTU
                    payload = b""
                    k = 0
                    for snap in self.history:
                        candidate = payload + snap
                        if fits_mtu(len(candidate)) and k < self.redundancy_k:
                            payload = candidate
                            k += 1
                        else:
                            break
                    pkt = pack_packet(MSG_SNAPSHOT, snapshot_id=self.snapshot_id, seq_num=self.seq_num,
                                      payload=payload, redundant_count=k)
                    try:
                        if len(pkt) <= protocol.MAX_PACKET_SIZE:
                            self.sock.sendto(pkt, addr)
                        self.logger.log({
                            "time_ms": timestamp_ms(),
                            "client": f"{addr[0]}:{addr[1]}",
                            "snapshot_id": self.snapshot_id,
                            "seq_num": self.seq_num,
                            "bytes": len(pkt),
                            "cpu_percent": cpu_percent,
                            "update_frequency_hz": self.update_hz,
                            "redundancy_count": k,
                            "payload_size": len(payload)
                        })
                    except Exception as e:
                        print("[Server] send error", e)
                    # Send pending critical events with small redundancy (last few events)
                    events_for_client = self._events_for_client(client_id)
                    if events_for_client:
                        event_payload = pack_events(events_for_client)
                        # trim to fit MTU if needed
                        while not fits_mtu(len(event_payload)) and len(events_for_client) > 0:
                            events_for_client = events_for_client[:-1]
                            event_payload = pack_events(events_for_client)
                        if events_for_client:
                            event_pkt = pack_packet(MSG_EVENT, snapshot_id=self.snapshot_id, seq_num=self.seq_num,
                                                    payload=event_payload, redundant_count=len(events_for_client))
                            try:
                                if len(event_pkt) <= protocol.MAX_PACKET_SIZE:
                                    self.sock.sendto(event_pkt, addr)
                            except Exception as e:
                                print("[Server] event send error", e)
            # sleep to maintain update rate
            elapsed = time.time() - t0
            to_sleep = interval - elapsed
            if to_sleep > 0:
                time.sleep(to_sleep)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=SERVER_PORT)
    parser.add_argument("--hz", type=int, default=20)
    parser.add_argument("--k", type=int, default=2)
    args = parser.parse_args()
    srv = Server(port=args.port, update_hz=args.hz, redundancy_k=args.k)
    srv.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping server...")
        srv.stop()
