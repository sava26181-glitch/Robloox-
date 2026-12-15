// LumenPanel.swift — main menu shell: glass panel, header, 3 tabs, draggable, resizable close/min
import SwiftUI

enum PanelTab: String, CaseIterable {
    case editor = "Редактор"
    case library = "Библиотека"
    case console = "Консоль"
}

struct LumenPanel: View {
    @StateObject private var core = CoreManager()
    @StateObject private var consoleLog = ConsoleLog()

    @State private var tabs: [Tab] = [Tab(title: "Script 1", code: "")]
    @State private var activeTab = 0
    @State private var selectedTab: PanelTab = .editor
    @State private var dragOffset = CGSize.zero
    @State private var panelPosition = CGSize(width: 0, height: 0)
    @State private var isMinimized = false
    @State private var isVisible = true

    var body: some View {
        if !isVisible {
            EmptyView()
        } else {
            VStack(spacing: 14) {
                header

                if !isMinimized {
                    Picker("", selection: $selectedTab) {
                        ForEach(PanelTab.allCases, id: \.self) { tab in
                            Text(tab.rawValue).tag(tab)
                        }
                    }
                    .pickerStyle(.segmented)

                    StatusBar(core: core)

                    switch selectedTab {
                    case .editor:
                        EditorView(core: core, tabs: $tabs, activeTab: $activeTab)
                    case .library:
                        LibraryView(tabs: $tabs, activeTab: $activeTab) {
                            selectedTab = .editor
                        }
                    case .console:
                        ConsoleView(log: consoleLog)
                    }
                }
            }
            .padding(16)
            .frame(width: 340)
            .background(GlassBackground())
            .overlay(
                RoundedRectangle(cornerRadius: Theme.cornerRadius, style: .continuous)
                    .stroke(Theme.accent.opacity(0.35), lineWidth: 1)
            )
            .offset(x: panelPosition.width + dragOffset.width,
                    y: panelPosition.height + dragOffset.height)
            .gesture(
                DragGesture()
                    .onChanged { dragOffset = $0.translation }
                    .onEnded { value in
                        panelPosition.width += value.translation.width
                        panelPosition.height += value.translation.height
                        dragOffset = .zero
                    }
            )
            .animation(.easeInOut(duration: 0.18), value: isMinimized)
        }
    }

    private var header: some View {
        HStack(spacing: 10) {
            ZStack {
                RoundedRectangle(cornerRadius: 8, style: .continuous)
                    .fill(Theme.accent)
                    .frame(width: 32, height: 32)
                Image(systemName: "bolt.fill")
                    .foregroundStyle(.black)
                    .font(.system(size: 15, weight: .bold))
            }
            VStack(alignment: .leading, spacing: 1) {
                Text("Lumen")
                    .font(.headline)
                    .foregroundStyle(Theme.textPrimary)
                Text("Меню скриптов")
                    .font(.caption2)
                    .foregroundStyle(Theme.textSecondary)
            }
            Spacer()
            Button { isMinimized.toggle() } label: {
                Image(systemName: "minus")
                    .foregroundStyle(Theme.textSecondary)
                    .padding(6)
                    .background(Color.white.opacity(0.08), in: Circle())
            }
            Button { isVisible = false } label: {
                Image(systemName: "xmark")
                    .foregroundStyle(Theme.textSecondary)
                    .padding(6)
                    .background(Color.white.opacity(0.08), in: Circle())
            }
        }
    }
}

#Preview {
    ZStack {
        LinearGradient(colors: [.green, .blue, .orange], startPoint: .leading, endPoint: .trailing)
            .ignoresSafeArea()
        LumenPanel()
    }
}
