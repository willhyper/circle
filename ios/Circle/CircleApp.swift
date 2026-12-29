import SwiftUI

@main
struct CircleApp: App {
    @StateObject private var model = PhoneCircleModel()
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            ContentView(model: model)
        }
        .onChange(of: scenePhase) { _, phase in
            model.apply(phase: phase)
        }
    }
}
