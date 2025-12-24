# protocol definitions for GridSync v1
import struct, time, zlib

PROTOCOL_ID = b'GCLS'  # 4 bytes
VERSION = 1

# message types
MSG_INIT = 0
MSG_INPUT = 1
MSG_SNAPSHOT = 2
MSG_ACK = 3
MSG_EVENT = 4

# critical event kinds
EVENT_ACQUIRE = 1
EVENT_GAME_OVER = 2

# ack kinds
ACK_EVENT = 1

# header: 4s B B I I Q H B I -> 4 +1+1+4+4+8+2+1+4 = 29 bytes
HEADER_FMT = "!4sBBIIQHBI"
HEADER_SIZE = struct.calcsize(HEADER_FMT)
MAX_PACKET_SIZE = 1200

def now_ms():
    return int(time.time() * 1000)

def _checksum(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF

def pack_packet(msg_type, snapshot_id=0, seq_num=0, payload=b"", redundant_count=0):
    """
    Build a full packet (header + payload) with checksum over header-with-zero-checksum and payload.
    """
    payload_len = len(payload)
    ts = now_ms()
    header_wo_checksum = struct.pack(HEADER_FMT, PROTOCOL_ID, VERSION, msg_type,
                                     snapshot_id, seq_num, ts, payload_len, redundant_count, 0)
    checksum = _checksum(header_wo_checksum[:-4] + payload)
    header = struct.pack(HEADER_FMT, PROTOCOL_ID, VERSION, msg_type,
                         snapshot_id, seq_num, ts, payload_len, redundant_count, checksum)
    return header + payload

def unpack_packet(buf: bytes):
    if len(buf) < HEADER_SIZE:
        raise ValueError("Buffer too small for header")
    parts = struct.unpack(HEADER_FMT, buf[:HEADER_SIZE])
    payload_len = parts[6]
    total_len = HEADER_SIZE + payload_len
    if len(buf) < total_len:
        raise ValueError("Incomplete packet")
    payload = buf[HEADER_SIZE:total_len]
    expected_checksum = _checksum(buf[:HEADER_SIZE-4] + payload)
    if expected_checksum != parts[8]:
        raise ValueError("Checksum mismatch")
    header = {
        "protocol_id": parts[0],
        "version": parts[1],
        "msg_type": parts[2],
        "snapshot_id": parts[3],
        "seq_num": parts[4],
        "ts": parts[5],
        "payload_len": payload_len,
        "redundant": parts[7],
        "checksum": parts[8],
        "header_size": HEADER_SIZE
    }
    return header, payload

def fits_mtu(payload_len: int) -> bool:
    return HEADER_SIZE + payload_len <= MAX_PACKET_SIZE
