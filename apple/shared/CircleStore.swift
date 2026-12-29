import Foundation

struct StoredCircleMessage: Codable {
    var messageId: String
    var senderId: String
    var kind: UInt8
    var body: String
    var receivedAt: Date
}

final class CircleStore {
    private let directory: URL
    private let idURL: URL
    private let storeURL: URL
    private let limit: Int
    private(set) var circleId: Data
    private(set) var messages: [StoredCircleMessage] = []
    private var seen = Set<String>()

    init(directory: URL, limit: Int = 200) {
        self.directory = directory
        self.idURL = directory.appendingPathComponent("circle_id.bin")
        self.storeURL = directory.appendingPathComponent("messages.json")
        self.limit = limit
        try? FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        self.circleId = CircleStore.loadOrCreateId(at: idURL)
        load()
    }

    private static func loadOrCreateId(at url: URL) -> Data {
        if let data = try? Data(contentsOf: url), data.count == 16 {
            return data
        }
        let fresh = CircleBytes.randomId()
        try? fresh.write(to: url)
        return fresh
    }

    private func load() {
        guard let data = try? Data(contentsOf: storeURL),
              let decoded = try? JSONDecoder().decode([StoredCircleMessage].self, from: data) else {
            return
        }
        messages = Array(decoded.suffix(limit))
        seen = Set(messages.map(\.messageId))
    }

    @discardableResult
    func remember(_ message: CircleMessage) -> Bool {
        let key = CircleBytes.idToHex(message.messageId)
        if seen.contains(key) { return false }
        seen.insert(key)
        messages.append(
            StoredCircleMessage(
                messageId: key,
                senderId: CircleBytes.idToHex(message.senderId),
                kind: message.kind,
                body: message.body,
                receivedAt: Date()
            )
        )
        if messages.count > limit {
            let dropped = messages.prefix(messages.count - limit)
            for item in dropped { seen.remove(item.messageId) }
            messages = Array(messages.suffix(limit))
        }
        save()
        return true
    }

    private func save() {
        guard let data = try? JSONEncoder().encode(messages) else { return }
        try? data.write(to: storeURL, options: .atomic)
    }
}
