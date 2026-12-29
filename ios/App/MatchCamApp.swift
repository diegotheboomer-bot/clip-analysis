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
    init() { Online.start() }
    var body: some Scene { WindowGroup { Home().environment(store).preferredColorScheme(.dark).tint(.white) } }
}

struct Home: View {
    @Environment(Store.self) private var store
    @Environment(\.scenePhase) private var phase
    @State private var tab = UserDefaults.standard.integer(forKey: "tab")          // the build checks open a page with "-tab 1", "-match 2", "-at 1149"
    @AppStorage("viewer") private var viewer = false          // somebody who only watches, see Viewer.swift
    @State private var match = false
    @State private var cut = false
    /// For our checks: "-knock YES" knocks on YouTube's real address, "-air YES" opens the camera page.
    private func probe() {
        #if targetEnvironment(simulator)
        if UserDefaults.standard.bool(forKey: "knock") { Task { await Air.door() } }
        if UserDefaults.standard.bool(forKey: "air") { Task { try? await Task.sleep(for: .milliseconds(400)); store.film(store.c.teams[0].planned.first) } }
        #endif
    }
    private let checking = UserDefaults.standard.object(forKey: "match") != nil
    var body: some View {
        @Bindable var st = store
        ZStack { if viewer {
        TabView {
            Tab("Matches", systemImage: "play.rectangle") { MatchesPage(fan: true) { match = true } }
            Tab("You", systemImage: "person.crop.circle") { FanPage() }
        }.onAppear { store.c.cur = Fan.team }
        } else {
        TabView(selection: $tab) {
            Tab("Matches", systemImage: "play.rectangle", value: 0) { MatchesPage { match = true } }
            Tab("Team", systemImage: "person.2", value: 1) { TeamPage() }
            Tab("Camera", systemImage: "video", value: 2) { CameraPage() }
            Tab("Club", systemImage: "shield", value: 3) { ClubPage { tab = $0 } }
        }
        } }
        .id(store.fresh)
        .task(id: phase) {        // every time the app is opened: something new on our site?
            guard phase == .active, await Online.fetch(), !match, !store.live, !store.sheet, Online.use() else { return }
            Pic.forget(); Heat.forget(); Sample.t = Texts.load(); MatchData.shared = MatchData(); store.fresh += 1
        }
        .tabBarMinimizeBehavior(.onScrollDown)
        .overlay(alignment: .bottom) { ToastView().padding(.bottom, 74) }
        .sheet(isPresented: $st.sheet) { GoLiveSheet() }
        .fullScreenCover(isPresented: $match) { MatchView(store, fan: viewer, tab: UserDefaults.standard.integer(forKey: "match"), start: (UserDefaults.standard.object(forKey: "at") as? String).flatMap(Double.init), plays: !checking || UserDefaults.standard.object(forKey: "at") != nil, leave: { match = false }) }
        .fullScreenCover(isPresented: $st.live) { LivePage() }
        .alert("Your match was cut off", isPresented: $cut) {
            Button("Go on live") { if let m = Air.left() { Air.shared.takeUp(m); store.goingLive = m.game; store.live = true } }
            Button("End it", role: .destructive) { if let m = Air.left() { finish(m) } }
        } message: { Text("The live video is still open on YouTube.") }
        .onAppear { if let m = Air.left() { if m.over || !m.tube { finish(m) } else { cut = true } } }
        .onAppear { if checking { Task { try? await Task.sleep(for: .milliseconds(400)); match = true } }; if UserDefaults.standard.bool(forKey: "sheet") { store.sheet = true }; probe(); if UserDefaults.standard.bool(forKey: "live") { store.live = true } }
    }
    /// Ends a live video that is still open on YouTube.
    private func finish(_ m: Air.Match) { Task { let a = Air.shared; await a.keepFilms(); let v = await Air.finish(m) { a.words(m, from: $0) }; store.endLive(m, video: v ? m.show?.id : nil) } }
}
