import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from circle_protocol import (
    KIND_CHAT,
    KIND_HELLO,
    ZERO_ID,
    Message,
    encode_message,
    fragment_bytes,
    id_from_hex,
)

SENDER = id_from_hex("00112233-4455-6677-8899-aabbccddeeff")
RECIPIENT = id_from_hex("10213243-5465-7687-98a9-bacbdcedfe0f")
MESSAGE_ID = id_from_hex("01020304-0506-0708-090a-0b0c0d0e0f10")


def pack(message):
    envelope = encode_message(message)
    return {
        "envelope_hex": envelope.hex(),
        "fragments_hex": [fragment.hex() for fragment in fragment_bytes(envelope)],
    }


def main():
    vectors = {
        "hello_badge": pack(Message(KIND_HELLO, SENDER, ZERO_ID, MESSAGE_ID, "badge", True)),
        "chat_question": pack(Message(KIND_CHAT, SENDER, RECIPIENT, MESSAGE_ID, "anyone there?", False)),
    }
    path = os.path.join(os.path.dirname(__file__), "vectors.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(vectors, handle, indent=2)
        handle.write("\n")
    print(path)


if __name__ == "__main__":
    main()
