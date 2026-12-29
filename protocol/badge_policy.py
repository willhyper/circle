# Fixed Tufty rule. The badge stores the message, does not relay it, and
# sends a short canned reply only when the body asks for one.

from circle_protocol import CANNED_REPLY, KIND_CHAT, KIND_GOSSIP, body_asks_for_reply


class BadgeDecision:
    def __init__(self, store=True, relay=False, reply=False, text=""):
        self.store = store
        self.relay = relay
        self.reply = reply
        self.text = text


def decide_badge(message):
    reply = message.kind in (KIND_CHAT, KIND_GOSSIP) and body_asks_for_reply(message.body)
    if reply:
        return BadgeDecision(store=True, relay=False, reply=True, text=CANNED_REPLY)
    return BadgeDecision(store=True, relay=False, reply=False, text="")
