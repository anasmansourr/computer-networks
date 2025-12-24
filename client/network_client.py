"""
Network client handles UDP comms: INIT, receiving snapshots, events, and sending INPUTs.
It buffers snapshots and exposes latest applied snapshot to GUI with a simple smoothing buffer.
"""
import socket, threading, time, struct, json
from shared.protocol import pack_packet, unpack_packet, MSG_INIT, MSG_INPUT, MSG_SNAPSHOT, MSG_ACK, MSG_EVENT, ACK_EVENT, EVENT_GAME_OVER, fits_mtu
from shared.packet_formats import pack_input_payload, unpack_snapshot_bytes, unpack_events, pack_ack
from shared.constants import timestamp_ms, CSVLogger, LOG_DIR, ensure_logdir
from pathlib import Path
from client.smoother import Smoother

ensure_logdir()

class NetworkClient:
    def __init__(self, player_id:int, server_addr=("127.0.0.1", 12000)):
        self.player_id = player_id
        self.server_addr = server_addr
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", 0))
        self.running = False
        self.recv_buf = {}  # snapshot_id -> snapshot_obj
        self.last_applied = 0
        self.lock = threading.Lock()
        self.logger = CSVLogger(Path(LOG_DIR) / f"client_{player_id}_log.csv", 
                                ["time_ms", "player_id", "snapshot_id", "seq_num", "recv_time_ms", "bytes", 
                                 "latency_ms", "jitter_ms", "perceived_position_error", "bandwidth_kbps",
                                 "packet_loss_percent", "snapshots_received"])
        self.recv_times = {}  # snapshot_id -> recv_time for jitter calculation
        self.last_recv_time = None
        self.start_time = None
        self.total_bytes = 0
        self.snapshots_count = 0
        self.smoother = Smoother(render_delay_ms=100)
        self.game_over = False
        self.winner = None

    def start(self):
        self.running = True
        self.start_time = timestamp_ms()
        # send INIT
        init = pack_packet(MSG_INIT, snapshot_id=0, seq_num=0, payload=b"", redundant_count=0)
        self.sock.sendto(init, self.server_addr)
        threading.Thread(target=self.recv_loop, daemon=True).start()

    def stop(self):
        self.running = False
        try:
            self.sock.close()
        except Exception:
            pass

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
            if hdr["protocol_id"] != b"GCLS":
                continue
            if hdr["msg_type"] == MSG_SNAPSHOT:
                # payload contains concatenated snapshots each prefixed with 2-byte len
                ptr = 0
                while ptr + 2 <= len(payload):
                    ln = struct.unpack("!H", payload[ptr:ptr+2])[0]
                    ptr += 2
                    chunk = payload[ptr:ptr+ln]
                    ptr += ln
                    try:
                        snapshot_obj = unpack_snapshot_bytes(chunk)
                        sid = snapshot_obj.get("snapshot_id", 0)
                        if sid <= self.last_applied:
                            continue  # discard outdated/duplicate
                        server_ts = snapshot_obj.get("ts", 0)
                        recv_time_ms = timestamp_ms()
                        latency_ms = recv_time_ms - server_ts
                        # jitter as absolute deviation from expected interval
                        jitter_ms = 0
                        if self.last_recv_time is not None:
                            inter_arrival = recv_time_ms - self.last_recv_time
                            expected_interval = 1000 / 20  # 20 Hz default
                            jitter_ms = abs(inter_arrival - expected_interval)
                        perceived_position_error = 0
                        self.last_recv_time = recv_time_ms
                        self.recv_times[sid] = recv_time_ms
                        # bandwidth estimate
                        self.total_bytes += len(data)
                        self.snapshots_count += 1
                        elapsed_sec = (recv_time_ms - self.start_time) / 1000.0 if self.start_time else 0.001
                        bandwidth_kbps = (self.total_bytes * 8) / (max(elapsed_sec, 0.001) * 1000)
                        # naive loss estimate
                        expected_snapshots = (recv_time_ms - self.start_time) / (1000 / 20) if self.start_time else 1
                        unique_snapshots_received = len(self.recv_buf)
                        packet_loss_percent = 0
                        if expected_snapshots > 0:
                            packet_loss_percent = max(0, ((expected_snapshots - unique_snapshots_received) / expected_snapshots) * 100)
                        with self.lock:
                            if sid not in self.recv_buf:
                                self.recv_buf[sid] = snapshot_obj
                            # advance sequentially
                            keys = sorted(self.recv_buf.keys())
                            for k in keys:
                                if k > self.last_applied:
                                    self.last_applied = k
                            self.smoother.add_snapshot(server_ts, snapshot_obj)
                        self.logger.log({
                            "time_ms": timestamp_ms(),
                            "player_id": self.player_id,
                            "snapshot_id": sid,
                            "seq_num": hdr["seq_num"],
                            "recv_time_ms": recv_time_ms,
                            "bytes": len(data),
                            "latency_ms": latency_ms,
                            "jitter_ms": jitter_ms,
                            "perceived_position_error": perceived_position_error,
                            "bandwidth_kbps": round(bandwidth_kbps, 2),
                            "packet_loss_percent": round(packet_loss_percent, 2),
                            "snapshots_received": self.snapshots_count
                        })
                    except Exception:
                        continue
            elif hdr["msg_type"] == MSG_EVENT:
                events = unpack_events(payload)
                for ev in events:
                    # acknowledge critical event
                    try:
                        ack_payload = pack_ack(ACK_EVENT, ev["event_id"])
                        ack_pkt = pack_packet(
                            MSG_ACK,
                            snapshot_id=hdr.get("snapshot_id", 0),
                            seq_num=hdr.get("seq_num", 0),
                            payload=ack_payload,
                            redundant_count=0,
                        )
                        self.sock.sendto(ack_pkt, addr)
                    except Exception:
                        pass
                    if ev["kind"] == EVENT_GAME_OVER:
                        self.game_over = True
                        self.winner = ev.get("player_id")
            elif hdr["msg_type"] == MSG_ACK:
                pass  # optional handling

    def send_input(self, cell_id:int):
        payload = pack_input_payload(self.player_id, cell_id, timestamp_ms())
        pkt = pack_packet(MSG_INPUT, snapshot_id=0, seq_num=0, payload=payload, redundant_count=0)
        try:
            if fits_mtu(len(payload)):
                self.sock.sendto(pkt, self.server_addr)
        except Exception:
            pass

    def get_latest_snapshot(self):
        now_ms = timestamp_ms()
        with self.lock:
            snap = self.smoother.get_snapshot(now_ms)
            if snap is not None:
                return snap
            if self.last_applied == 0:
                return None
            return self.recv_buf.get(self.last_applied, None)
