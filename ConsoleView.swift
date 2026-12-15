// ConsoleView.swift
import SwiftUI

struct LogLine: Identifiable {
    let id = UUID()
    let text: String
    let isError: Bool
    let timestamp: Date
}

@MainActor
final class ConsoleLog: ObservableObject {
    @Published var lines: [LogLine] = []

    func add(_ text: String, isError: Bool = false) {
        lines.append(LogLine(text: text, isError: isError, timestamp: Date()))
        if lines.count > 500 { lines.removeFirst(lines.count - 500) }
    }

    func clear() { lines.removeAll() }
}

struct ConsoleView: View {
    @ObservedObject var log: ConsoleLog

    private static let timeFormatter: DateFormatter = {
        let f = DateFormatter()
        f.dateFormat = "HH:mm:ss"
        return f
    }()

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text("Консоль")
                    .font(.headline)
                    .foregroundStyle(Theme.textPrimary)
                Spacer()
                Button {
                    log.clear()
                } label: {
                    Image(systemName: "trash")
                        .foregroundStyle(Theme.textSecondary)
                }
            }

            ScrollView {
                ScrollViewReader { proxy in
                    VStack(alignment: .leading, spacing: 4) {
                        if log.lines.isEmpty {
                            Text("Пусто")
                                .font(.caption)
                                .foregroundStyle(Theme.textSecondary)
                        }
                        ForEach(log.lines) { line in
                            HStack(alignment: .top, spacing: 6) {
                                Text(Self.timeFormatter.string(from: line.timestamp))
                                    .font(.caption2.monospaced())
                                    .foregroundStyle(Theme.textSecondary.opacity(0.6))
                                Text(line.text)
                                    .font(.caption.monospaced())
                                    .foregroundStyle(line.isError ? Theme.danger : Theme.textSecondary)
                            }
                            .id(line.id)
                        }
                    }
                    .onChange(of: log.lines.count) { _ in
                        if let last = log.lines.last {
                            withAnimation { proxy.scrollTo(last.id, anchor: .bottom) }
                        }
                    }
                }
            }
            .frame(minHeight: 260)
            .padding(10)
            .background(Color.black.opacity(0.25), in: RoundedRectangle(cornerRadius: 12))
        }
        .glassPanel()
    }
}
