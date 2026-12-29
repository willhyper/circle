# Reasoner interface for the Mac and the iPhone.
# A badge does not use this. It follows the fixed rule in badge_policy.

CANNED_REPLY = "heard you"


class ReasonRequest:
    def __init__(self, incoming, recent, local_id, can_run_model):
        self.incoming = incoming
        self.recent = recent
        self.local_id = local_id
        self.can_run_model = can_run_model


class ReasonDecision:
    def __init__(self, reply=False, text="", relay=False, hide=False):
        self.reply = reply
        self.text = text
        self.relay = relay
        self.hide = hide


class StubReasoner:
    """Same interface as a model-backed reasoner. Used when no model file is present."""

    def decide(self, request):
        incoming = request.incoming
        asks = incoming.kind in (1, 2) and ("?" in incoming.body)
        if asks:
            return ReasonDecision(reply=True, text=CANNED_REPLY, relay=False, hide=False)
        return ReasonDecision(reply=False, text="", relay=False, hide=False)


class ModelReasoner:
    """Loads a local model file when one exists. Otherwise falls back to the stub.

    The first slice does not bundle weights. If a file is present and a runner
    is configured, the runner must return the same decision fields. A hide
    request is recorded and then ignored by the caller, because version 1 is
    plaintext.
    """

    def __init__(self, model_path=None, runner=None):
        self.model_path = model_path
        self.runner = runner
        self.stub = StubReasoner()

    def model_present(self):
        if not self.model_path:
            return False
        try:
            with open(self.model_path, "rb") as handle:
                handle.read(1)
            return True
        except OSError:
            return False

    def decide(self, request):
        if (not request.can_run_model) or (not self.model_present()) or self.runner is None:
            return self.stub.decide(request)
        decision = self.runner(request, self.model_path)
        if decision is None:
            return self.stub.decide(request)
        return decision


def apply_hide_limit(decision):
    """Version 1 cannot hide a body. Drop the hide request and keep the rest."""
    return ReasonDecision(
        reply=decision.reply,
        text=decision.text,
        relay=decision.relay,
        hide=False,
    )
