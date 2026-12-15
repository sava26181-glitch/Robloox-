// Theme.swift — glass panel + yellow accent, matching the reference look
import SwiftUI

enum Theme {
    static let accent = Color(red: 0.95, green: 0.78, blue: 0.30)      // yellow
    static let glassTint = Color.white.opacity(0.10)
    static let glassStroke = Color.white.opacity(0.22)
    static let textPrimary = Color.white
    static let textSecondary = Color.white.opacity(0.65)
    static let danger = Color(red: 0.90, green: 0.35, blue: 0.35)
    static let ok = Color(red: 0.40, green: 0.80, blue: 0.45)

    static let cornerRadius: CGFloat = 20
    static let panelPadding: CGFloat = 16
}

/// Frosted glass background so the scene behind stays visible, per the reference image.
struct GlassBackground: View {
    var body: some View {
        RoundedRectangle(cornerRadius: Theme.cornerRadius, style: .continuous)
            .fill(.ultraThinMaterial)
            .overlay(
                RoundedRectangle(cornerRadius: Theme.cornerRadius, style: .continuous)
                    .fill(Theme.glassTint)
            )
            .overlay(
                RoundedRectangle(cornerRadius: Theme.cornerRadius, style: .continuous)
                    .stroke(Theme.glassStroke, lineWidth: 1)
            )
    }
}

struct GlassPanelModifier: ViewModifier {
    func body(content: Content) -> some View {
        content
            .padding(Theme.panelPadding)
            .background(GlassBackground())
    }
}

extension View {
    func glassPanel() -> some View {
        modifier(GlassPanelModifier())
    }
}
