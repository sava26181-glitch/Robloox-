import SwiftUI
import UIKit

final class LumenHost: UIViewController {
    override func viewDidLoad() {
        super.viewDidLoad()
        let host = UIHostingController(rootView: LumenPanel())
        host.view.backgroundColor = .clear
        addChild(host)
        view.addSubview(host.view)
        host.view.frame = view.bounds
        host.view.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        host.didMove(toParent: self)
    }
}

@_cdecl("makeLumenOverlay")
public func makeLumenOverlay() -> UIViewController {
    return LumenHost()
}
