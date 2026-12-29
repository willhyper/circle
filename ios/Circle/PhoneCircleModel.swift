import SwiftUI
import UIKit

final class PhoneCircleModel: ObservableObject, CircleRadioDelegate {
    @Published var status = "starting"
    @Published var circleId = ""
    @Published var lines: [String] = []
    @Published var draft = ""
    @Published var appState = "open"
    let store: CircleStore
    let radio: CircleRadio

    init() {
        let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
            .appendingPathComponent("Circle", isDirectory: true)
        store = CircleStore(directory: support)
        let modelPath = support.appendingPathComponent("model.gguf").path
        radio = CircleRadio(store: store, roleLabel: "iphone", canRunModel: true, modelPath: modelPath)
        radio.delegate = self
        circleId = CircleBytes.idToHex(store.circleId)
        radio.start(restoreCentral: "circle.iphone.central", restorePeripheral: "circle.iphone.peripheral")
        refresh()
    }

    func apply(phase: ScenePhase) {
        switch phase {
        case .active:
            appState = "open"
            radio.canRunModel = true
            status = radio.status
        case .inactive, .background:
            appState = "background"
            // A background wake is for the Bluetooth exchange and the store.
            // The model waits until the app can run it.
            radio.canRunModel = false
        @unknown default:
            radio.canRunModel = false
        }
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
        lines = store.messages.suffix(20).map { item in
            "\(item.senderId.prefix(8)): \(item.body)"
        }
    }
}
