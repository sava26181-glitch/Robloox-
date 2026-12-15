// LibraryView.swift
import SwiftUI

struct SavedScript: Identifiable {
    let id = UUID()
    var name: String
    var preview: String
}

struct LibraryView: View {
    @Binding var tabs: [Tab]
    @Binding var activeTab: Int
    var onOpenEditor: () -> Void

    // Local-only placeholder list; wire to real storage when ready.
    @State private var saved: [SavedScript] = [
        SavedScript(name: "infinite_jump.lua", preview: "game:GetService(\"UserInputService\")..."),
        SavedScript(name: "esp_base.lua", preview: "local n = 0..."),
    ]

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Библиотека")
                .font(.headline)
                .foregroundStyle(Theme.textPrimary)

            if saved.isEmpty {
                Text("Нет сохранённых скриптов")
                    .font(.subheadline)
                    .foregroundStyle(Theme.textSecondary)
                    .padding(.vertical, 20)
                    .frame(maxWidth: .infinity)
            } else {
                ScrollView {
                    VStack(spacing: 8) {
                        ForEach(saved) { item in
                            Button {
                                tabs.append(Tab(title: item.name, code: item.preview))
                                activeTab = tabs.count - 1
                                onOpenEditor()
                            } label: {
                                HStack {
                                    Image(systemName: "doc.text")
                                        .foregroundStyle(Theme.accent)
                                    VStack(alignment: .leading, spacing: 2) {
                                        Text(item.name)
                                            .font(.subheadline.weight(.medium))
                                            .foregroundStyle(Theme.textPrimary)
                                        Text(item.preview)
                                            .font(.caption)
                                            .foregroundStyle(Theme.textSecondary)
                                            .lineLimit(1)
                                    }
                                    Spacer()
                                    Image(systemName: "chevron.right")
                                        .font(.caption)
                                        .foregroundStyle(Theme.textSecondary)
                                }
                                .padding(10)
                                .background(Color.white.opacity(0.06), in: RoundedRectangle(cornerRadius: 10))
                            }
                        }
                        .onDelete { idx in
                            saved.remove(atOffsets: idx)
                        }
                    }
                }
            }
        }
        .glassPanel()
    }
}
