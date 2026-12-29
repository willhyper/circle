import SwiftUI

struct MacContentView: View {
    @ObservedObject var model: MacCircleModel

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Circle").font(.title)
            Text(model.status)
            Text(model.circleId).font(.caption).textSelection(.enabled)
            Text("Messages are plaintext. Nearby scanners that connect can read them.")
                .font(.caption)
                .foregroundStyle(.secondary)
            List(model.lines, id: \.self) { line in
                Text(line)
            }
            HStack {
                TextField("short message", text: $model.draft)
                Button("Send") { model.send() }
            }
            Text("Keep this Mac logged in. The launch agent restarts the process. Silence is normal.")
                .font(.caption)
                .foregroundStyle(.secondary)
        }
        .padding()
        .frame(minWidth: 420, minHeight: 360)
    }
}
