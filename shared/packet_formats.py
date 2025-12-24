"""
High-level packet payload pack/unpack helpers.
Snapshot: 2-byte length + JSON payload
Input payload: player_id(1B), cell_id(2B), ts(8B) -> total 11 bytes
Events payload: concatenated records (event_id, kind, cell_id, player_id, ts)
"""
import struct, json, zlib

def pack_input_payload(player_id:int, cell_id:int, ts:int) -> bytes:
    return struct.pack("!BHQ", player_id, cell_id, ts)

def unpack_input_payload(buf: bytes):
    # expects at least 11 bytes
    if len(buf) < 11:
        raise ValueError("input payload too small")
    player_id, cell_id, ts = struct.unpack("!BHQ", buf[:11])
    return player_id, cell_id, ts

def pack_snapshot_bytes(snapshot_id:int, ts:int, game_state) -> bytes:
    # generate JSON snapshot (small)
    obj = {
        "snapshot_id": snapshot_id,
        "ts": ts,
        "owned": game_state.generate_snapshot()
    }
    raw = json.dumps(obj, separators=(',', ':')).encode('utf-8')
    comp = zlib.compress(raw)
    return struct.pack("!H", len(comp)) + comp

def unpack_snapshot_bytes(buf: bytes):
    import json
    return json.loads(zlib.decompress(buf))

# Critical event payloads: simple fixed-size structure
# event: event_id(uint32) | kind(uint8) | cell_id(uint16) | player_id(uint8) | ts(uint64)
EVENT_FMT = "!IBHBQ"
EVENT_SIZE = struct.calcsize(EVENT_FMT)

ACK_FMT = "!BI"  # ack_type (1B), ack_id (uint32)
ACK_SIZE = struct.calcsize(ACK_FMT)

def pack_events(events):
    """
    events: list of dicts with keys event_id, kind, cell_id, player_id, ts
    """
    payload = bytearray()
    for ev in events:
        payload += struct.pack(EVENT_FMT, ev["event_id"], ev["kind"], ev.get("cell_id", 0), ev.get("player_id", 0), ev.get("ts", 0))
    return bytes(payload)

def unpack_events(buf: bytes):
    events = []
    ptr = 0
    while ptr + EVENT_SIZE <= len(buf):
        event_id, kind, cell_id, player_id, ts = struct.unpack(EVENT_FMT, buf[ptr:ptr+EVENT_SIZE])
        ptr += EVENT_SIZE
        events.append({
            "event_id": event_id,
            "kind": kind,
            "cell_id": cell_id,
            "player_id": player_id,
            "ts": ts
        })
    return events

def pack_ack(ack_type: int, ack_id: int) -> bytes:
    return struct.pack(ACK_FMT, ack_type, ack_id)

def unpack_ack(buf: bytes):
    if len(buf) < ACK_SIZE:
        raise ValueError("ack payload too small")
    ack_type, ack_id = struct.unpack(ACK_FMT, buf[:ACK_SIZE])
    return ack_type, ack_id
