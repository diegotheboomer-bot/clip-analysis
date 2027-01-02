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
    @State private var store: Store
    init() {
        for (f, s) in [("HaukText-SemiBold", 15.0), ("HaukHead-Regular", 17)] { if let u = UIFont(name: f, size: s) { if s == 15 { for k in [UIControl.State.normal, .selected] { UISegmentedControl.appearance().setTitleTextAttributes([.font: u], for: k) } } else { UINavigationBar.appearance().titleTextAttributes = [.font: u] } } }
        Online.start(); let s = Store(); Account.shared.start(s); _store = State(initialValue: s) }
    var body: some Scene { WindowGroup { Door().environment(store).preferredColorScheme(.dark).font(.text()).foregroundStyle(Brand.cream).tint(Brand.cream) } }
}

/// Signed in or not? Without a server there is only the sample club.
struct Door: View {
    @Environment(Store.self) private var store
    @Environment(\.scenePhase) private var phase
    @AppStorage("demo") private var demo = false
    @AppStorage("want") private var want = ""          // the answer on the first page: watch, run, or in (sign in)
    private let a = Account.shared
    var body: some View {
        ZStack {
            if a.base == nil { if ["watch", "run"].contains(want) { Home() } else { StartPage(want: $want) } }
            else if a.me == nil {
                if demo { Home() } else if want != "watch" || a.invite != nil { StartPage(want: $want) } else { GuestHome(want: $want) }
            }
            else if store.real, !store.c.teams.isEmpty { Home() }
            else if want == "run" || a.me?.clubs.contains(where: \.admin) == true { NewPage(want: $want) }
            else { GuestHome(want: $want) }
        }
        .onOpenURL { a.open($0) }
        .sheet(isPresented: Binding(get: { a.me != nil && a.invite != nil && !store.live }, set: { if !$0 { a.invite = nil } })) { if let c = a.invite { JoinSheet(code: c) } }
        .task(id: phase) { while phase == .active, !Task.isCancelled { await a.sync(); try? await Task.sleep(for: .seconds(60)) } }
    }
}

struct Home: View {
    @Environment(Store.self) private var store
    @Environment(\.scenePhase) private var phase
    @State private var tab = UserDefaults.standard.integer(forKey: "tab")          // the build checks open a page with "-tab 1", "-match 2", "-at 1149"
    @AppStorage("viewer") private var sample = false          // somebody who only watches, see Viewer.swift
    private var viewer: Bool { store.real ? store.watches : sample }
    @State private var match = false
    @State private var part = 0            // the page of the match that opens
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
        let first = part == 0 ? UserDefaults.standard.integer(forKey: "match") : part
        ZStack { if viewer {
        TabView(selection: $tab) {
            Tab("Watch", systemImage: "play.rectangle.fill", value: 0) { WatchPage(open: { match = true }).tint(Brand.cream) }
            Tab("Team", systemImage: "shield.fill", value: 1) { MatchesPage(viewer: true) { match = true }.tint(Brand.cream) }
            Tab("You", systemImage: "person.crop.circle", value: 3) { FanPage().tint(Brand.cream) }
        }.tint(Brand.orange).onAppear { if tab == 2 { tab = 0 }; if !store.real { store.c.cur = Fan.team } }
        } else {
        TabView(selection: $tab) {
            Tab("Matches", systemImage: "play.rectangle.fill", value: 0) { MatchesPage(stats: { part = 1; match = true }) { part = 0; match = true }.tint(Brand.cream) }
            Tab("Team", systemImage: "person.2.fill", value: 1) { TeamPage().tint(Brand.cream) }
            Tab("Camera", systemImage: "video.fill", value: 2) { CameraPage().tint(Brand.cream) }
            if store.boss { Tab("Club", systemImage: "shield.fill", value: 3) { ClubPage { tab = $0 }.tint(Brand.cream) } } else { Tab("You", systemImage: "person.crop.circle", value: 3) { FanPage().tint(Brand.cream) } }
        }.tint(Brand.orange)
        } }
        .id(store.fresh)
        .task(id: phase) {        // every time the app is opened: something new on our site?
            guard phase == .active, await Online.fetch(), !match, !store.live, !store.sheet, Online.use() else { return }
            Pic.forget(); Heat.forget(); Sample.t = Texts.load(); MatchData.shared = MatchData(); store.fresh += 1
        }
        .tabBarMinimizeBehavior(.onScrollDown)
        .overlay(alignment: .bottom) { ToastView().padding(.bottom, 74) }
        .sheet(isPresented: $st.sheet) { GoLiveSheet() }
        .fullScreenCover(isPresented: $match) { MatchView(store, fan: viewer, tab: first, start: (UserDefaults.standard.object(forKey: "at") as? String).flatMap(Double.init), plays: !checking || UserDefaults.standard.object(forKey: "at") != nil, leave: { match = false }) }
        .fullScreenCover(isPresented: $st.live) { LivePage() }
        .alert("Your match was cut off", isPresented: $cut) {
            Button("Go on live") { if let m = Air.left() { Air.shared.takeUp(m); store.goingLive = m.game; store.live = true } }
            Button("End it", role: .destructive) { if let m = Air.left() { finish(m) } }
        } message: { Text("People are still waiting for the live video.") }
        .onAppear { if let m = Air.left() { if m.over || !m.live { finish(m) } else { cut = true } } else { Task { await OwnLive.shared.rest() } } }
        .onAppear { if checking { Task { try? await Task.sleep(for: .milliseconds(400)); match = true } }; if UserDefaults.standard.bool(forKey: "sheet") { store.sheet = true }; probe(); if UserDefaults.standard.bool(forKey: "live") { store.live = true } }
    }
    /// Ends a live video that is still open on YouTube.
    private func finish(_ m: Air.Match) { Task { let a = Air.shared; await a.keepFilms(); if m.site == true { Task { await OwnLive.shared.rest() } }; let v = await Air.finish(m) { a.words(m, from: $0) }; store.endLive(m, video: v ? m.show?.id : nil) } }
}
