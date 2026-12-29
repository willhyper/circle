import SwiftUI

@main
struct CircleMacApp: App {
    @StateObject private var model = MacCircleModel()

    var body: some Scene {
        WindowGroup {
            MacContentView(model: model)
        }
    }
}

final class MacCircleModel: ObservableObject, CircleRadioDelegate {
    @Published var status = "starting"
    @Published var circleId = ""
    @Published var lines: [String] = []
    @Published var draft = ""
    let radio: CircleRadio
    let store: CircleStore

    init() {
        let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
            .appendingPathComponent("Circle", isDirectory: true)
        store = CircleStore(directory: support)
        let modelPath = ProcessInfo.processInfo.environment["CIRCLE_MODEL"]
            ?? support.appendingPathComponent("model.gguf").path
        radio = CircleRadio(store: store, roleLabel: "mac", canRunModel: true, modelPath: modelPath)
        radio.delegate = self
        circleId = CircleBytes.idToHex(store.circleId)
        radio.start(restoreCentral: nil, restorePeripheral: nil)
        refresh()
    }

    func circleRadioDidUpdate() {
        refresh()
    }

    func send() {
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        radio.sendChat(text)
        draft = ""
    }

    private func refresh() {
        status = radio.status
        circleId = CircleBytes.idToHex(store.circleId)
        lines = store.messages.suffix(12).map { item in
            "\(item.senderId.prefix(8)): \(item.body)"
        }
    }
}
