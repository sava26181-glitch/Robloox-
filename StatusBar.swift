// StatusBar.swift
import SwiftUI

struct StatusBar: View {
    @ObservedObject var core: CoreManager

    var body: some View {
        HStack(spacing: 10) {
            Circle()
                .fill(core.isConnected ? Theme.ok : Theme.accent)
                .frame(width: 8, height: 8)

            Text(core.statusText)
                .font(.subheadline)
                .foregroundStyle(Theme.textSecondary)

            Spacer()

            Button {
                Task {
                    if core.isConnected {
                        core.disconnect()
                    } else {
                        await core.connect()
                    }
                }
            } label: {
                Text(core.isConnected ? "Отключить" : "Подключить")
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(.black)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(Theme.accent, in: Capsule())
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .background(GlassBackground())
    }
}
