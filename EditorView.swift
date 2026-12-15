// EditorView.swift
import SwiftUI

struct Tab: Identifiable, Equatable {
    let id = UUID()
    var title: String
    var code: String
}

struct EditorView: View {
    @ObservedObject var core: CoreManager
    @Binding var tabs: [Tab]
    @Binding var activeTab: Int
    @State private var lastRunOutput: String = ""
    @State private var isRunning = false

    var body: some View {
        VStack(spacing: 12) {
            // Tab strip
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(tabs.indices, id: \.self) { i in
                        Button {
                            activeTab = i
                        } label: {
                            Text(tabs[i].title)
                                .font(.caption.weight(.medium))
                                .padding(.horizontal, 12)
                                .padding(.vertical, 6)
                                .background(
                                    i == activeTab ? Theme.accent : Color.white.opacity(0.08),
                                    in: Capsule()
                                )
                                .foregroundStyle(i == activeTab ? .black : Theme.textSecondary)
                        }
                    }
                    Button {
                        tabs.append(Tab(title: "Script \(tabs.count + 1)", code: ""))
                        activeTab = tabs.count - 1
                    } label: {
                        Image(systemName: "plus")
                            .font(.caption)
                            .padding(8)
                            .background(Color.white.opacity(0.08), in: Circle())
                            .foregroundStyle(Theme.textSecondary)
                    }
                }
            }

            // Code area
            TextEditor(text: Binding(
                get: { tabs.indices.contains(activeTab) ? tabs[activeTab].code : "" },
                set: { if tabs.indices.contains(activeTab) { tabs[activeTab].code = $0 } }
            ))
            .font(.system(.body, design: .monospaced))
            .scrollContentBackground(.hidden)
            .foregroundStyle(Theme.textPrimary)
            .frame(minHeight: 220)
            .padding(10)
            .background(Color.black.opacity(0.25), in: RoundedRectangle(cornerRadius: 12))

            // Run row
            HStack(spacing: 10) {
                Button {
                    runActiveScript()
                } label: {
                    HStack(spacing: 6) {
                        if isRunning {
                            ProgressView().tint(.black)
                        } else {
                            Image(systemName: "play.fill")
                        }
                        Text("Выполнить")
                    }
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(.black)
                    .padding(.horizontal, 20)
                    .padding(.vertical, 10)
                    .background(Theme.accent, in: Capsule())
                }
                .disabled(isRunning)

                Spacer()

                Button {
                    if tabs.indices.contains(activeTab) { tabs[activeTab].code = "" }
                } label: {
                    Image(systemName: "trash")
                        .foregroundStyle(Theme.textSecondary)
                        .padding(10)
                        .background(Color.white.opacity(0.08), in: Circle())
                }

                Button {
                    // save stub — wire to Library persistence
                } label: {
                    Image(systemName: "square.and.arrow.down")
                        .foregroundStyle(Theme.textSecondary)
                        .padding(10)
                        .background(Color.white.opacity(0.08), in: Circle())
                }
            }

            if !lastRunOutput.isEmpty {
                HStack {
                    Circle()
                        .fill(core.isConnected ? Theme.ok : Theme.accent)
                        .frame(width: 6, height: 6)
                    Text(lastRunOutput)
                        .font(.caption)
                        .foregroundStyle(Theme.textSecondary)
                        .lineLimit(2)
                    Spacer()
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(Color.white.opacity(0.06), in: RoundedRectangle(cornerRadius: 10))
            }
        }
        .glassPanel()
    }

    private func runActiveScript() {
        guard tabs.indices.contains(activeTab) else { return }
        let code = tabs[activeTab].code
        isRunning = true
        Task {
            let result = await core.execute(code)
            lastRunOutput = result.output
            isRunning = false
        }
    }
}
