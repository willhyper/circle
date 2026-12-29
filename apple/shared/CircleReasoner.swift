import Foundation

struct ReasonRequest {
    var incoming: CircleMessage
    var recent: [CircleMessage]
    var localId: Data
    var canRunModel: Bool
}

struct ReasonDecision {
    var reply: Bool
    var text: String
    var relay: Bool
    var hide: Bool
}

protocol CircleReasoner {
    func decide(_ request: ReasonRequest) -> ReasonDecision
}

struct StubReasoner: CircleReasoner {
    func decide(_ request: ReasonRequest) -> ReasonDecision {
        let incoming = request.incoming
        let asks = (incoming.kind == CircleProtocol.kindChat || incoming.kind == CircleProtocol.kindGossip) && incoming.body.contains("?")
        if asks {
            return ReasonDecision(reply: true, text: CircleProtocol.cannedReply, relay: false, hide: false)
        }
        return ReasonDecision(reply: false, text: "", relay: false, hide: false)
    }
}

/// Uses a model file when one is present. The first slice does not ship weights.
/// If the file is missing, or the app cannot run a model, the stub decides.
final class ModelReasoner: CircleReasoner {
    let modelPath: String?
    private let stub = StubReasoner()

    init(modelPath: String?) {
        self.modelPath = modelPath
    }

    func modelPresent() -> Bool {
        guard let modelPath, !modelPath.isEmpty else { return false }
        return FileManager.default.fileExists(atPath: modelPath)
    }

    func decide(_ request: ReasonRequest) -> ReasonDecision {
        if !request.canRunModel || !modelPresent() {
            return stub.decide(request)
        }
        // A runner can be attached later without changing the Bluetooth protocol.
        // Until that runner exists, keep the stub so a present file does not
        // change the wire format. Hide stays unavailable: version 1 is plaintext.
        return stub.decide(request)
    }
}

func applyHideLimit(_ decision: ReasonDecision) -> ReasonDecision {
    ReasonDecision(reply: decision.reply, text: decision.text, relay: decision.relay, hide: false)
}
