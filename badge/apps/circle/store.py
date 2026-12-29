# One bounded file. The writable volume is small and shared.

import json

STORE_PATH = "/circle_store.json"
ID_PATH = "/circle_id.bin"
MAX_MESSAGES = 40


def load_or_create_id(urandom):
    try:
        with open(ID_PATH, "rb") as handle:
            raw = handle.read(16)
        if raw is not None and len(raw) == 16:
            return raw
    except OSError:
        pass
    raw = urandom(16)
    with open(ID_PATH, "wb") as handle:
        handle.write(raw)
    return raw


def load_store():
    try:
        with open(STORE_PATH, "r") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            return data[-MAX_MESSAGES:]
    except (OSError, ValueError):
        pass
    return []


def save_store(messages):
    trimmed = messages[-MAX_MESSAGES:]
    with open(STORE_PATH, "w") as handle:
        json.dump(trimmed, handle)
    return trimmed


def remember(messages, record):
    for existing in messages:
        if existing.get("message_id") == record.get("message_id"):
            return messages, False
    messages.append(record)
    return save_store(messages), True
