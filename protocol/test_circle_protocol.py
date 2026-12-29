import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from badge_policy import decide_badge
from circle_protocol import (
    CANNED_REPLY,
    FLAG_BROADCAST,
    FRAG_END,
    FRAG_START,
    KIND_CHAT,
    KIND_GOSSIP,
    KIND_HELLO,
    KIND_REPLY,
    MAX_BODY,
    MAX_FRAGMENT,
    PROTOCOL_VERSION,
    ProtocolError,
    Reassembler,
    SERVICE_UUID,
    ZERO_ID,
    body_asks_for_reply,
    crc16_ccitt,
    decode_message,
    encode_message,
    fragment_bytes,
    id_from_hex,
    id_to_hex,
    Message,
)
from reasoner import ModelReasoner, ReasonRequest, StubReasoner, apply_hide_limit
from session import MemoryCircle

SENDER = id_from_hex("00112233-4455-6677-8899-aabbccddeeff")
RECIPIENT = id_from_hex("10213243-5465-7687-98a9-bacbdcedfe0f")
MESSAGE_ID = id_from_hex("01020304-0506-0708-090a-0b0c0d0e0f10")
OTHER = id_from_hex("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")


def chat(body="hello?", recipient=RECIPIENT, broadcast=False, kind=KIND_CHAT, message_id=MESSAGE_ID):
    return Message(kind, SENDER, ZERO_ID if broadcast else recipient, message_id, body, broadcast)


class ProtocolTests(unittest.TestCase):
    def test_round_trip(self):
        encoded = encode_message(chat("anyone there?"))
        decoded = decode_message(encoded)
        self.assertEqual(decoded.version, PROTOCOL_VERSION)
        self.assertEqual(decoded.kind, KIND_CHAT)
        self.assertEqual(decoded.sender_id, SENDER)
        self.assertEqual(decoded.recipient_id, RECIPIENT)
        self.assertEqual(decoded.message_id, MESSAGE_ID)
        self.assertEqual(decoded.body, "anyone there?")
        self.assertFalse(decoded.broadcast)

    def test_hello_broadcast(self):
        message = Message(KIND_HELLO, SENDER, ZERO_ID, MESSAGE_ID, "badge", True)
        decoded = decode_message(encode_message(message))
        self.assertTrue(decoded.broadcast)
        self.assertEqual(decoded.body, "badge")
        self.assertTrue(decoded.addressed_to(OTHER))

    def test_id_hex_round_trip(self):
        self.assertEqual(id_to_hex(SENDER), "00112233-4455-6677-8899-aabbccddeeff")
        self.assertEqual(id_from_hex(id_to_hex(RECIPIENT)), RECIPIENT)

    def test_rejects_long_body(self):
        with self.assertRaises(ProtocolError):
            encode_message(chat("x" * (MAX_BODY + 1)))

    def test_accepts_max_body(self):
        decoded = decode_message(encode_message(chat("y" * MAX_BODY)))
        self.assertEqual(len(decoded.body), MAX_BODY)

    def test_rejects_bad_crc(self):
        encoded = bytearray(encode_message(chat("ok")))
        encoded[-1] ^= 0xFF
        with self.assertRaises(ProtocolError):
            decode_message(bytes(encoded))

    def test_rejects_bad_version(self):
        encoded = bytearray(encode_message(chat("ok")))
        encoded[0] = 2
        crc = crc16_ccitt(encoded[:-2])
        encoded[-2] = crc & 0xFF
        encoded[-1] = (crc >> 8) & 0xFF
        with self.assertRaises(ProtocolError):
            decode_message(bytes(encoded))

    def test_rejects_reserved_flag(self):
        encoded = bytearray(encode_message(chat("ok")))
        encoded[2] = FLAG_BROADCAST | 0x02
        crc = crc16_ccitt(encoded[:-2])
        encoded[-2] = crc & 0xFF
        encoded[-1] = (crc >> 8) & 0xFF
        with self.assertRaises(ProtocolError):
            decode_message(bytes(encoded))

    def test_rejects_invalid_utf8(self):
        encoded = bytearray(encode_message(chat("ok")))
        encoded[53] = 0xFF
        crc = crc16_ccitt(encoded[:-2])
        encoded[-2] = crc & 0xFF
        encoded[-1] = (crc >> 8) & 0xFF
        with self.assertRaises(ProtocolError):
            decode_message(bytes(encoded))

    def test_fragment_size_is_at_most_20(self):
        envelope = encode_message(chat("z" * MAX_BODY))
        fragments = fragment_bytes(envelope)
        self.assertGreater(len(fragments), 1)
        for fragment in fragments:
            self.assertLessEqual(len(fragment), MAX_FRAGMENT)
        self.assertEqual(fragments[0][0] & FRAG_START, FRAG_START)
        self.assertEqual(fragments[-1][0] & FRAG_END, FRAG_END)

    def test_reassembly_round_trip(self):
        envelope = encode_message(chat("short fragmented body?"))
        reasm = Reassembler()
        out = None
        for fragment in fragment_bytes(envelope):
            out = reasm.push(fragment)
        self.assertEqual(out, envelope)
        self.assertEqual(decode_message(out).body, "short fragmented body?")

    def test_single_fragment_sets_start_and_end(self):
        envelope = encode_message(Message(KIND_HELLO, SENDER, ZERO_ID, MESSAGE_ID, "", True))
        fragments = fragment_bytes(envelope)
        if len(fragments) == 1:
            self.assertEqual(fragments[0][0], FRAG_START | FRAG_END)

    def test_reassembly_rejects_gap(self):
        envelope = encode_message(chat("gap test body that needs more than one fragment!!!!"))
        fragments = fragment_bytes(envelope)
        self.assertGreater(len(fragments), 2)
        reasm = Reassembler()
        reasm.push(fragments[0])
        with self.assertRaises(ProtocolError):
            reasm.push(fragments[2])

    def test_reassembly_rejects_missing_start(self):
        envelope = encode_message(chat("needs fragments because the body is long enough!!"))
        fragments = fragment_bytes(envelope)
        reasm = Reassembler()
        with self.assertRaises(ProtocolError):
            reasm.push(fragments[1])

    def test_question_mark_asks(self):
        self.assertTrue(body_asks_for_reply("anyone there?"))
        self.assertFalse(body_asks_for_reply("anyone there"))

    def test_service_uuid_is_discovery_key(self):
        self.assertEqual(SERVICE_UUID, "93ffdf4a-f206-42e5-a6b5-fc49c2eb31a8")


class BadgePolicyTests(unittest.TestCase):
    def test_stores_and_does_not_relay(self):
        decision = decide_badge(chat("quiet note"))
        self.assertTrue(decision.store)
        self.assertFalse(decision.relay)
        self.assertFalse(decision.reply)

    def test_canned_reply_only_when_body_asks(self):
        decision = decide_badge(chat("anyone there?"))
        self.assertTrue(decision.reply)
        self.assertEqual(decision.text, CANNED_REPLY)
        self.assertFalse(decision.relay)

    def test_hello_and_reply_do_not_trigger_canned_reply(self):
        hello = Message(KIND_HELLO, SENDER, ZERO_ID, MESSAGE_ID, "mac?", True)
        reply = chat("heard you?", kind=KIND_REPLY)
        self.assertFalse(decide_badge(hello).reply)
        self.assertFalse(decide_badge(reply).reply)

    def test_gossip_question_gets_canned_reply_and_is_not_relayed(self):
        decision = decide_badge(chat("pass this on?", kind=KIND_GOSSIP))
        self.assertTrue(decision.store)
        self.assertFalse(decision.relay)
        self.assertTrue(decision.reply)


class ReasonerTests(unittest.TestCase):
    def test_stub_interface(self):
        stub = StubReasoner()
        request = ReasonRequest(chat("hello?"), [], RECIPIENT, True)
        decision = stub.decide(request)
        self.assertTrue(decision.reply)
        self.assertEqual(decision.text, CANNED_REPLY)
        self.assertFalse(decision.relay)
        self.assertFalse(decision.hide)

    def test_stub_silent_without_question(self):
        decision = StubReasoner().decide(ReasonRequest(chat("hello"), [], RECIPIENT, True))
        self.assertFalse(decision.reply)

    def test_missing_model_uses_stub(self):
        reasoner = ModelReasoner(model_path="/no/such/circle-model.gguf", runner=lambda request, path: None)
        decision = reasoner.decide(ReasonRequest(chat("hello?"), [], RECIPIENT, True))
        self.assertTrue(decision.reply)
        self.assertEqual(decision.text, CANNED_REPLY)

    def test_background_iphone_does_not_run_model(self):
        calls = []

        def runner(request, path):
            calls.append(path)
            return None

        reasoner = ModelReasoner(model_path=__file__, runner=runner)
        decision = reasoner.decide(ReasonRequest(chat("hello?"), [], RECIPIENT, False))
        self.assertEqual(calls, [])
        self.assertTrue(decision.reply)

    def test_hide_request_is_dropped(self):
        from reasoner import ReasonDecision

        limited = apply_hide_limit(ReasonDecision(reply=True, text="ok", relay=True, hide=True))
        self.assertFalse(limited.hide)
        self.assertTrue(limited.reply)
        self.assertTrue(limited.relay)


class SessionTests(unittest.TestCase):
    def test_badge_exchange_without_hardware(self):
        def policy(message, circle):
            return decide_badge(message)

        badge = MemoryCircle(RECIPIENT, policy)
        mac = MemoryCircle(SENDER, lambda message, circle: decide_badge(message))
        fragments = fragment_bytes(encode_message(chat("anyone there?")))
        reply_fragments = badge.receive_fragments(fragments)
        self.assertIsNotNone(reply_fragments)
        reply = None
        reasm = Reassembler()
        for fragment in reply_fragments:
            done = reasm.push(fragment)
            if done is not None:
                reply = decode_message(done)
        self.assertEqual(reply.kind, KIND_REPLY)
        self.assertEqual(reply.body, CANNED_REPLY)
        self.assertEqual(reply.recipient_id, SENDER)
        self.assertEqual(len(badge.store), 1)
        mac.receive_fragments(reply_fragments)
        self.assertEqual(mac.store[0].body, CANNED_REPLY)

    def test_silence_is_success(self):
        badge = MemoryCircle(RECIPIENT, lambda message, circle: decide_badge(message))
        reply = badge.receive_fragments(fragment_bytes(encode_message(chat("just a note"))))
        self.assertIsNone(reply)
        self.assertEqual(len(badge.store), 1)

    def test_duplicate_is_ignored(self):
        badge = MemoryCircle(RECIPIENT, lambda message, circle: decide_badge(message))
        fragments = fragment_bytes(encode_message(chat("anyone there?")))
        self.assertIsNotNone(badge.receive_fragments(fragments))
        self.assertIsNone(badge.receive_fragments(fragments))
        self.assertEqual(len(badge.store), 1)

    def test_message_for_someone_else_is_dropped(self):
        badge = MemoryCircle(OTHER, lambda message, circle: decide_badge(message))
        reply = badge.receive_fragments(fragment_bytes(encode_message(chat("anyone there?"))))
        self.assertIsNone(reply)
        self.assertEqual(badge.store, [])


class VectorTests(unittest.TestCase):
    def test_vectors_match_implementation(self):
        path = os.path.join(os.path.dirname(__file__), "vectors.json")
        with open(path, "r", encoding="utf-8") as handle:
            vectors = json.load(handle)
        hello = Message(KIND_HELLO, SENDER, ZERO_ID, MESSAGE_ID, "badge", True)
        encoded = encode_message(hello)
        self.assertEqual(vectors["hello_badge"]["envelope_hex"], encoded.hex())
        fragments = fragment_bytes(encoded)
        self.assertEqual(vectors["hello_badge"]["fragments_hex"], [fragment.hex() for fragment in fragments])
        chat_msg = chat("anyone there?")
        chat_bytes = encode_message(chat_msg)
        self.assertEqual(vectors["chat_question"]["envelope_hex"], chat_bytes.hex())


if __name__ == "__main__":
    unittest.main()
