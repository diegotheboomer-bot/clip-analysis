import SwiftUI

/// Upright everywhere; a match may also be turned on its side.
final class Turn: NSObject, UIApplicationDelegate {
    static var mask: UIInterfaceOrientationMask = .portrait
    func application(_ a: UIApplication, supportedInterfaceOrientationsFor w: UIWindow?) -> UIInterfaceOrientationMask { Turn.mask }
    static func to(_ m: UIInterfaceOrientationMask) {
        mask = m == .portrait ? .portrait : .landscape
        guard let s = UIApplication.shared.connectedScenes.first as? UIWindowScene else { return }
        s.keyWindow?.rootViewController?.setNeedsUpdateOfSupportedInterfaceOrientations()
        s.requestGeometryUpdate(.iOS(interfaceOrientations: m)) { _ in }
    }
}

@main struct MatchCamApp: App {
    @UIApplicationDelegateAdaptor(Turn.self) private var turn
    @State private var store = Store()
    var body: some Scene { WindowGroup { Home().environment(store).preferredColorScheme(.dark).tint(.white) } }
}

struct Home: View {
    @Environment(Store.self) private var store
    @State private var tab = UserDefaults.standard.integer(forKey: "tab")          // the build checks open a page with "-tab 1", "-match 2", "-at 1149"
    @State private var match = UserDefaults.standard.object(forKey: "match") != nil
    var body: some View {
        @Bindable var st = store
        TabView(selection: $tab) {
            Tab("Matches", systemImage: "play.rectangle", value: 0) { MatchesPage { match = true } }
            Tab("Team", systemImage: "person.2", value: 1) { TeamPage() }
            Tab("Camera", systemImage: "video", value: 2) { CameraPage() }
        }
        .tabBarMinimizeBehavior(.onScrollDown)
        .tabViewBottomAccessory {
            Button { store.sheet = true } label: {
                HStack(spacing: 12) { VStack(alignment: .leading, spacing: 0) { Text(Sample.next).font(.subheadline.weight(.semibold)); Text("Thursday, 11:00").font(.caption).foregroundStyle(.secondary) }.lineLimit(1); Spacer(); Text("Go live").font(.subheadline.weight(.bold)).padding(.horizontal, 16).frame(height: 34).background(Brand.orange, in: .capsule) }.padding(.leading, 18).padding(.trailing, 7).contentShape(.rect)
            }.buttonStyle(.plain)
        }
        .overlay(alignment: .bottom) { ToastView().padding(.bottom, 130) }
        .sheet(isPresented: $st.sheet) { GoLiveSheet() }
        .fullScreenCover(isPresented: $match) { MatchView(store, tab: UserDefaults.standard.integer(forKey: "match"), start: (UserDefaults.standard.object(forKey: "at") as? String).flatMap(Double.init)) }
        .fullScreenCover(isPresented: $st.live) { LivePage() }
        .onAppear { if UserDefaults.standard.bool(forKey: "sheet") { store.sheet = true }; if UserDefaults.standard.bool(forKey: "live") { store.live = true } }
    }
}
