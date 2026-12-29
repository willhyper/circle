# In-memory exchange used by tests. No Bluetooth hardware.

from circle_protocol import (
    KIND_REPLY,
    ProtocolError,
    Reassembler,
    decode_message,
    encode_message,
    fragment_bytes,
)


class MemoryCircle:
    def __init__(self, circle_id, policy):
        self.circle_id = circle_id
        self.policy = policy
        self.store = []
        self.seen = set()

    def receive_fragments(self, fragments):
        reasm = Reassembler()
        envelope = None
        for fragment in fragments:
            envelope = reasm.push(fragment)
        if envelope is None:
            raise ProtocolError("incomplete envelope")
        message = decode_message(envelope)
        return self.accept(message)

    def accept(self, message):
        if not message.addressed_to(self.circle_id):
            return None
        key = bytes(message.message_id)
        if key in self.seen:
            return None
        decision = self.policy(message, self)
        if decision.store:
            self.seen.add(key)
            self.store.append(message)
        if not decision.reply:
            return None
        reply = type(message)(
            KIND_REPLY,
            self.circle_id,
            message.sender_id,
            _reply_id(message.message_id),
            decision.text,
            False,
        )
        return fragment_bytes(encode_message(reply))


def _reply_id(original):
    raw = bytearray(original)
    raw[0] = raw[0] ^ 0xFF
    return bytes(raw)
