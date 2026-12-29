import SwiftUI

struct ContentView: View {
    @ObservedObject var model: PhoneCircleModel

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading, spacing: 12) {
                Text(model.status)
                Text("App: \(model.appState)")
                Text(model.circleId).font(.caption).textSelection(.enabled)
                Text("Messages are plaintext. This app does not hide them.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                List(model.lines, id: \.self) { line in
                    Text(line)
                }
                HStack {
                    TextField("short message", text: $model.draft)
                    Button("Send") { model.send() }
                }
                Text("If the app is closed or force-quit, the Mac and the badges keep looking for each other. Opening the app starts the phone again.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            .padding()
            .navigationTitle("Circle")
        }
    }
}
