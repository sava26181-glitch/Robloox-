// LumenApp.swift — app entry. Panel renders as an overlay on top of whatever is
// the root view; wire your own injection/overlay presentation when you have a core.
import SwiftUI

@main
struct LumenApp: App {
    var body: some Scene {
        WindowGroup {
            ZStack {
                Color.black.ignoresSafeArea() // placeholder "game scene" background
                LumenPanel()
            }
        }
    }
}
