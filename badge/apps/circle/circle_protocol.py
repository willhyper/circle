# Shared Circle protocol, version 1.
# This file is written for CPython and for MicroPython on the Tufty.
# Keep it free of CPython-only modules.

PROTOCOL_VERSION = 1
MAX_BODY = 160
MAX_FRAGMENT = 20
FRAGMENT_HEADER = 3
FRAGMENT_PAYLOAD = 17
ENVELOPE_HEADER = 53
CRC_SIZE = 2
MAX_ENVELOPE = ENVELOPE_HEADER + MAX_BODY + CRC_SIZE
ID_SIZE = 16

SERVICE_UUID = "93ffdf4a-f206-42e5-a6b5-fc49c2eb31a8"
RX_UUID = "bbffe742-54a2-44d4-a6b4-2129abd47330"
TX_UUID = "9810437d-6b40-4336-8d77-2c30fead8cb9"

KIND_HELLO = 0
KIND_CHAT = 1
KIND_GOSSIP = 2
KIND_REPLY = 3

FLAG_BROADCAST = 0x01

FRAG_START = 0x01
FRAG_END = 0x02

CANNED_REPLY = "heard you"
ZERO_ID = bytes(ID_SIZE)


class ProtocolError(Exception):
    pass


def crc16_ccitt(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def id_to_hex(raw):
    if raw is None or len(raw) != ID_SIZE:
        raise ProtocolError("circle id must be 16 bytes")
    hexed = "".join("%02x" % b for b in raw)
    return "%s-%s-%s-%s-%s" % (hexed[0:8], hexed[8:12], hexed[12:16], hexed[16:20], hexed[20:32])


def id_from_hex(text):
    cleaned = text.replace("-", "").lower()
    if len(cleaned) != 32:
        raise ProtocolError("circle id must be 32 hex digits")
    out = bytearray(ID_SIZE)
    for i in range(ID_SIZE):
        out[i] = int(cleaned[i * 2 : i * 2 + 2], 16)
    return bytes(out)


def body_asks_for_reply(body):
    if body is None:
        return False
    return "?" in body


class Message:
    def __init__(self, kind, sender_id, recipient_id, message_id, body, broadcast=False, version=PROTOCOL_VERSION):
        self.version = version
        self.kind = kind
        self.sender_id = sender_id
        self.recipient_id = recipient_id
        self.message_id = message_id
        self.body = body
        self.broadcast = broadcast

    def addressed_to(self, circle_id):
        if self.broadcast:
            return True
        return self.recipient_id == circle_id


def _require_id(name, value):
    if not isinstance(value, (bytes, bytearray)) or len(value) != ID_SIZE:
        raise ProtocolError("%s must be 16 bytes" % name)
    return bytes(value)


def encode_message(message):
    if message.version != PROTOCOL_VERSION:
        raise ProtocolError("unsupported version")
    if message.kind not in (KIND_HELLO, KIND_CHAT, KIND_GOSSIP, KIND_REPLY):
        raise ProtocolError("unknown kind")
    sender = _require_id("sender_id", message.sender_id)
    recipient = _require_id("recipient_id", message.recipient_id)
    message_id = _require_id("message_id", message.message_id)
    if message.broadcast:
        if recipient != ZERO_ID:
            raise ProtocolError("broadcast recipient must be zero")
        flags = FLAG_BROADCAST
    else:
        if recipient == ZERO_ID:
            raise ProtocolError("recipient is required unless broadcast")
        flags = 0
    try:
        body = message.body.encode("utf-8")
    except Exception:
        raise ProtocolError("body must be utf-8")
    if len(body) > MAX_BODY:
        raise ProtocolError("body longer than %d bytes" % MAX_BODY)
    header = bytearray(ENVELOPE_HEADER)
    header[0] = message.version
    header[1] = message.kind
    header[2] = flags
    header[3:19] = sender
    header[19:35] = recipient
    header[35:51] = message_id
    header[51] = len(body) & 0xFF
    header[52] = (len(body) >> 8) & 0xFF
    payload = bytes(header) + body
    crc = crc16_ccitt(payload)
    return payload + bytes((crc & 0xFF, (crc >> 8) & 0xFF))


def decode_message(data):
    if data is None or len(data) < ENVELOPE_HEADER + CRC_SIZE:
        raise ProtocolError("envelope too short")
    if len(data) > MAX_ENVELOPE:
        raise ProtocolError("envelope too long")
    body_len = data[51] | (data[52] << 8)
    expected = ENVELOPE_HEADER + body_len + CRC_SIZE
    if body_len > MAX_BODY or len(data) != expected:
        raise ProtocolError("bad body length")
    crc_given = data[-2] | (data[-1] << 8)
    if crc16_ccitt(data[:-2]) != crc_given:
        raise ProtocolError("bad crc")
    version = data[0]
    kind = data[1]
    flags = data[2]
    if version != PROTOCOL_VERSION:
        raise ProtocolError("unsupported version")
    if kind not in (KIND_HELLO, KIND_CHAT, KIND_GOSSIP, KIND_REPLY):
        raise ProtocolError("unknown kind")
    if flags & ~FLAG_BROADCAST:
        raise ProtocolError("reserved flag bits must be 0")
    broadcast = (flags & FLAG_BROADCAST) != 0
    sender = bytes(data[3:19])
    recipient = bytes(data[19:35])
    message_id = bytes(data[35:51])
    if broadcast and recipient != ZERO_ID:
        raise ProtocolError("broadcast recipient must be zero")
    if (not broadcast) and recipient == ZERO_ID:
        raise ProtocolError("recipient is required unless broadcast")
    raw_body = bytes(data[53 : 53 + body_len])
    try:
        body = raw_body.decode("utf-8")
    except Exception:
        raise ProtocolError("body must be utf-8")
    return Message(kind, sender, recipient, message_id, body, broadcast, version)


def fragment_bytes(envelope, fragment_size=MAX_FRAGMENT):
    if envelope is None or len(envelope) == 0:
        raise ProtocolError("empty envelope")
    if fragment_size > MAX_FRAGMENT or fragment_size <= FRAGMENT_HEADER:
        raise ProtocolError("fragment size must be 4 to 20")
    payload_size = fragment_size - FRAGMENT_HEADER
    fragments = []
    offset = 0
    seq = 0
    total = len(envelope)
    while offset < total:
        chunk = envelope[offset : offset + payload_size]
        offset += len(chunk)
        flags = 0
        if seq == 0:
            flags |= FRAG_START
        if offset >= total:
            flags |= FRAG_END
        fragments.append(bytes((flags, seq, len(chunk))) + chunk)
        seq += 1
        if seq > 255:
            raise ProtocolError("too many fragments")
    return fragments


class Reassembler:
    def __init__(self):
        self.reset()

    def reset(self):
        self.buf = bytearray()
        self.next_seq = 0
        self.open = False

    def push(self, fragment):
        if fragment is None or len(fragment) < FRAGMENT_HEADER or len(fragment) > MAX_FRAGMENT:
            self.reset()
            raise ProtocolError("bad fragment length")
        flags = fragment[0]
        seq = fragment[1]
        payload_len = fragment[2]
        if flags & ~(FRAG_START | FRAG_END):
            self.reset()
            raise ProtocolError("reserved fragment bits must be 0")
        if payload_len < 1 or payload_len > FRAGMENT_PAYLOAD or len(fragment) != FRAGMENT_HEADER + payload_len:
            self.reset()
            raise ProtocolError("bad fragment payload length")
        payload = fragment[FRAGMENT_HEADER:]
        if flags & FRAG_START:
            self.buf = bytearray()
            self.next_seq = 0
            self.open = True
        if not self.open:
            raise ProtocolError("fragment without start")
        if seq != self.next_seq:
            self.reset()
            raise ProtocolError("fragment sequence gap")
        if len(self.buf) + len(payload) > MAX_ENVELOPE:
            self.reset()
            raise ProtocolError("envelope too long")
        self.buf.extend(payload)
        self.next_seq = (self.next_seq + 1) & 0xFF
        if flags & FRAG_END:
            data = bytes(self.buf)
            self.reset()
            return data
        return None
