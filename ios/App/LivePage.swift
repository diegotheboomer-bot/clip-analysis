import SwiftUI

/// From the camera page: one of the planned matches, or a new one.
struct GoLiveSheet: View {
    @Environment(Store.self) private var store
    @State private var new = UserDefaults.standard.bool(forKey: "new")       // "-new YES": for the pictures of the build
    private var games: [(team: Team, game: Game)] { store.c.teams.flatMap { t in t.planned.map { (team: t, game: $0) } }.sorted { $0.game.at < $1.game.at } }
    var body: some View {
        if new { GameEdit(g: Game(opp: "", at: .now), now: true) } else {
            NavigationStack {
                List {
                    Section { Button { new = true } label: { Label("New match or training", systemImage: "plus").fontWeight(.semibold).frame(minHeight: 40) }.buttonStyle(Whole()) }
                    if !games.isEmpty { Section("Planned") { ForEach(games, id: \.game.id) { x in
                        Button { store.sheet = false; Task { try? await Task.sleep(for: .milliseconds(450)); store.film(x.game) } } label: { HStack { VStack(alignment: .leading, spacing: 1) { Text(x.game.opp).fontWeight(.semibold); Text("\(x.team.name), \(x.game.day) \(x.game.time)").small() }; Spacer(); Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(Brand.mute) }.frame(minHeight: 44).contentShape(.rect) }.buttonStyle(Whole())
                    } } }
                }.navigationTitle("Film a match").navigationBarTitleDisplayMode(.inline).toolbar { ToolbarItem(placement: .cancellationAction) { Button("Cancel") { store.sheet = false } } }
            }.presentationDetents([.medium, .large])
        }
    }
}

/// The camera, turned on its side. What you see is what everyone sees: the score is already in the picture.
struct LivePage: View {
    @Environment(Store.self) private var store
    @Environment(\.scenePhase) private var phase
    @State private var air = Air.shared
    @State private var ask = false             // who scored?
    @State private var end = false
    @State private var pinch: Double?
    @State private var marked = false
    @State private var places = false
    @AppStorage("toYouTube") private var tube = true
    @State private var eyes: Int?              // how many watch at Hauk
    @AppStorage("liveHalf") private var half = 30
    @State private var connect = false         // YouTube still needs something from the person
    @AppStorage("toHauk") private var hauk = true
    private let yt = YouTube.shared
    private let own = OwnLive.shared
    private var site: Bool { hauk && Account.shared.keeps }        // live in our own app and on our own page
    private var who: Who { air.m.who ?? .link }
    private var goal: String { [site ? "Hauk" : nil, tube && who != .team ? yt.channel?.name : nil].compactMap { $0 }.joined(separator: " and ") }
    private var match: Bool { !air.m.them.isEmpty }
    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            if air.ready { Finder(mixer: air.mixer).aspectRatio(16 / 9, contentMode: .fit).ignoresSafeArea().accessibilityElement().accessibilityLabel("Camera picture") }
            Color.clear.contentShape(.rect).ignoresSafeArea().gesture(MagnifyGesture().onChanged { v in if pinch == nil { pinch = air.zoom }; air.look((pinch ?? 1) * v.magnification, smooth: false) }.onEnded { _ in pinch = nil })
            if air.denied { denied } else if air.step == .over { over } else { controls }
        }
        .statusBarHidden().persistentSystemOverlays(.hidden)
        .task {
            Turn.to(.landscape); UIApplication.shared.isIdleTimerDisabled = true; UIDevice.current.beginGeneratingDeviceOrientationNotifications()
            try? await Task.sleep(for: .milliseconds(500)); await air.open(side)
        }
        .onReceive(NotificationCenter.default.publisher(for: UIDevice.orientationDidChangeNotification)) { _ in Task { try? await Task.sleep(for: .milliseconds(400)); await air.turn(side) } }
        .onChange(of: phase) { _, p in if p != .inactive { Task { await air.hidden(p == .background) } } }
        .onDisappear { UIApplication.shared.isIdleTimerDisabled = false; UIDevice.current.endGeneratingDeviceOrientationNotifications() }
        .sheet(isPresented: $places) { NavigationStack { Form { Places(who: Binding(get: { who }, set: { air.m.who = $0; if let t = store.c.teams.first(where: { $0.name == air.m.team }) { $0.keep(t) } }), team: store.c.teams.first { $0.name == air.m.team } ?? store.team) }.toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { places = false } } }.navigationTitle("Video").navigationBarTitleDisplayMode(.inline) } }
        .sheet(isPresented: $connect) { YouTubeSheet() }
        .task { await yt.check() }
        .task { while !Task.isCancelled { if air.m.site == true, air.step == .on, let g = air.m.game { eyes = await Account.shared.eyes(g, watching: false)?.now }; try? await Task.sleep(for: .seconds(15)) } }
        .onChange(of: air.onYouTube) { store.nowLive() }.onChange(of: air.m.goals.count) { store.nowLive() }
        .alert("End the match?", isPresented: $end) { Button("End it", role: .destructive) { Task { await stop() } }; Button("Keep going", role: .cancel) {} } message: { Text(air.m.live ? "The live video stops for everybody." : "The recording stops.") }
    }
    private var side: UIInterfaceOrientation { (UIApplication.shared.connectedScenes.first as? UIWindowScene)?.effectiveGeometry.interfaceOrientation ?? .landscapeRight }

    /// Live never turns into only recording by itself: when there is no place to show it, the page of YouTube opens and says what is missing.
    private func go(live: Bool) {
        if !air.m.begun {
            let t = yt.channel != nil && (tube || !site) && who != .team          // YouTube cannot know who is in the team
            if live, !site, who == .team { places = true; return }
            if live, !site && !t || t && yt.live == false { connect = true; return }
            if live, t { tube = true }
            air.m.tube = live && t; air.m.all = who == .all; air.m.who = who; air.m.site = live && site ? true : nil
            if air.m.site == true { store.nowLive() }
        }
        air.m.half = half
        Task { await air.start(); if air.step == .ready { store.notLive() }; if live, air.m.tube, air.step == .ready, yt.live == false { connect = true } }
    }

    private var controls: some View {
        VStack(spacing: 10) {
            HStack(spacing: 10) {
                Spacer()
                if !air.trouble.isEmpty { Text(air.trouble).font(.text(15, "SemiBold")).padding(.horizontal, 16).padding(.vertical, 10).glassEffect(in: .rect(cornerRadius: Brand.r2)).frame(maxWidth: 330, alignment: .trailing) } else if let w = warning { pill(w) }
                if air.step != .ready { state; if air.m.live, let u = share { ShareLink(item: u) { Image(systemName: "square.and.arrow.up").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Share the live link") } }
                RoundButton(icon: air.mic ? "mic.fill" : "mic.slash.fill", name: air.mic ? "Sound is on" : "Sound is off") { air.sound(!air.mic) }
                if air.step == .ready, !air.m.begun { Button { places = true } label: { HStack(spacing: 8) { Image(systemName: "dot.radiowaves.left.and.right"); Text(goal.isEmpty ? "YouTube not connected" : goal).lineLimit(1).frame(maxWidth: 260).fixedSize(); Image(systemName: "chevron.down").font(.text(13, "Bold")) }.font(.head(16)).padding(.horizontal, 16).frame(height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive()).accessibilityLabel("Where the video goes") }
                if air.step == .ready { RoundButton(icon: "xmark", name: "Close the camera") { leave() } }
            }
            Spacer()
            if ask, let g = air.m.goals.last { scored(g) }
            HStack(spacing: 10) {
                if air.zooms.count > 1 { HStack(spacing: 0) { ForEach(air.zooms, id: \.self) { z in Button { air.look(z) } label: { Text(near(z) ? label(air.zoom) + "×" : label(z)).font(.subheadline.weight(near(z) ? .bold : .semibold)).foregroundStyle(near(z) ? .white : .white.opacity(0.7)).frame(width: 44, height: 50) }.buttonStyle(Whole()).accessibilityLabel("Zoom \(label(z))") } }.padding(.horizontal, 4).glassEffect() }
                if air.step == .on {
                    if match { score(true); score(false) }
                    RoundButton(icon: marked ? "checkmark" : "bookmark.fill", name: "Mark this moment") { air.mark(); marked = true; Task { try? await Task.sleep(for: .seconds(1.5)); marked = false } }
                    Spacer(minLength: 0)
                    if match, air.m.turns.count < 4 { Button { withAnimation(.snappy) { air.turnOver() } } label: { wide(air.period) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)).contextMenu { if !air.m.turns.isEmpty { Button("One step back", systemImage: "arrow.uturn.backward") { air.turnBack() } } } }
                    Button { end = true } label: { wide("End").foregroundStyle(.black).background(Brand.cream, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press())
                } else {
                    Spacer(minLength: 0)
                    if air.step == .ready, !air.m.begun { Button { go(live: false) } label: { wide("Only record") }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }
                    Button { go(live: true) } label: { HStack(spacing: 8) { if air.step == .ready { Image(systemName: "dot.radiowaves.left.and.right") } else { ProgressView() }; Text(goText) }.font(.head(16)).frame(width: 190, height: 54).background(Brand.orange, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()).disabled(air.step != .ready || !air.ready)
                }
            }
        }.padding(.vertical, 14).animation(.snappy, value: ask)
    }
    /// The link of this match; only for the team it is the page of the team, which asks people to sign in.
    private var share: URL? { let g = store.c.teams.flatMap(\.games).first { $0.id == air.m.game }; return air.m.site == true ? g?.link.map(Game.address) ?? store.side.link : air.watch }
    private func near(_ z: Double) -> Bool { air.zooms.last { $0 <= air.zoom + 0.01 } == z }
    private func label(_ z: Double) -> String { z.formatted(.number.precision(.fractionLength(0...1))) }
    private func wide(_ t: String) -> some View { Text(t).font(.head(16)).lineLimit(1).fixedSize().padding(.horizontal, 20).frame(height: 54) }
    private func pill(_ t: String) -> some View { Text(t).font(.text(15, "SemiBold")).lineLimit(1).padding(.horizontal, 16).frame(height: 44).glassEffect() }
    /// Only one warning at a time, the worst first.
    private var warning: String? {
        if air.step == .on, air.m.site == true, !own.trouble.isEmpty { return "Not live in Hauk: \(own.trouble)" }
        if air.step == .on, air.m.tube, air.net == .lost { return "No line to YouTube, still recording" }
        if air.step == .on, air.m.site == true, own.lost { return "No internet. It is sent when it is back" }
        if air.hot { return "Phone is hot, keep the sun off it" }
        if air.battery > 0, air.battery <= 20 { return "Battery \(air.battery)%" }
        if air.step == .on, air.net == .weak { return "Weak internet" }
        return nil
    }
    private var stateText: String {
        let t = clock(air.now.timeIntervalSince(air.began))
        if !air.m.live { return air.step == .on ? "Recording \(t)" : "Starting" }
        if air.seen { return "Live \(t)" }
        return air.net == .lost || own.lost ? "Waiting for internet" : air.m.tube && air.m.site != true ? "Connecting to YouTube" : "Connecting"
    }
    private var goText: String {
        switch air.step {
        case .starting: air.m.tube ? "Asking YouTube" : "Starting"
        case .ending: "Saving"
        default: air.m.begun ? "Go on live" : "Go live"
        }
    }
    private var state: some View {
        HStack(spacing: 9) {
            if air.m.live, air.seen { LiveTag(text: stateText) } else { Circle().fill(air.m.live ? .white.opacity(0.5) : Brand.orange).frame(width: 10, height: 10); Text(stateText).monospacedDigit() }
            if air.m.live, air.seen { Eyes(n: (eyes ?? 0) + (air.onYouTube ? air.watching ?? 0 : 0), always: true) }
        }.font(.head(16)).padding(.horizontal, 16).frame(height: 44).glassEffect().accessibilityElement(children: .combine)
    }
    /// One goal button for each team, on the same side as in the picture.
    private func score(_ left: Bool) -> some View {
        let ours = left == air.m.home, name = ours ? air.m.us : air.m.them
        return Button { withAnimation(.snappy) { air.goal(ours); ask = true }; let id = air.m.goals.last?.id; Task { try? await Task.sleep(for: .seconds(15)); if air.m.goals.last?.id == id { ask = false } } } label: { VStack(spacing: 1) { Mark("+ Goal", 19); Text(name.split(separator: " ").first.map(String.init) ?? name).font(.text(13, "SemiBold")).lineLimit(1) }.foregroundStyle(ours ? Color.black : Brand.cream).padding(.horizontal, 18).frame(minWidth: 118, maxWidth: 150).frame(height: 62).background(ours ? Brand.cream : Brand.card2, in: .rect(cornerRadius: Brand.r)) }
            .buttonStyle(Press()).accessibilityLabel("Goal \(name)")
    }
    private func scored(_ g: Air.Goal) -> some View {
        let squad = store.c.teams.first { $0.name == air.m.team }?.squad ?? []
        return HStack(spacing: 14) {
            Text(g.ours && !squad.isEmpty ? "Who scored?" : "Goal \(g.ours ? air.m.us : air.m.them)").font(.head(16)).lineLimit(1).fixedSize()
            if g.ours { ScrollView(.horizontal) { HStack(spacing: 8) { ForEach(squad) { s in Button { air.scorer(s.no); ask = false } label: { Text(s.no).font(.head(16)).frame(width: 44, height: 44).background(.white.opacity(0.14), in: .circle) }.buttonStyle(Whole()).accessibilityLabel("Number \(s.no) scored") } } }.scrollIndicators(.hidden) } else { Spacer(minLength: 0) }
            Button("Undo") { air.undo(); ask = false }.fontWeight(.semibold).frame(height: 44).buttonStyle(Whole())
        }.padding(.horizontal, 18).frame(height: 60).glassEffect(in: .rect(cornerRadius: Brand.r))
    }

    private var over: some View {
        VStack(spacing: 6) {
            Text(match ? "\(air.m.home ? air.m.us : air.m.them) \(air.m.count(air.m.home))–\(air.m.count(!air.m.home)) \(air.m.home ? air.m.them : air.m.us)" : "Training is over").font(.head(26)).multilineTextAlignment(.center)
            Text([air.isVideo ? "The video is on your YouTube channel." : air.m.tube ? "The live video never started on YouTube." : "", air.saved].filter { !$0.isEmpty }.joined(separator: " ")).foregroundStyle(.white.opacity(0.8)).multilineTextAlignment(.center)
            HStack(spacing: 10) {
                if air.isVideo, let u = air.watch { Link(destination: u) { wide("Watch on YouTube") }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }
                if let f = air.film { ShareLink(item: f) { wide("Save recording") }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }
                Button { leave() } label: { wide("Done").foregroundStyle(.black).background(Brand.cream, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press())
            }.padding(.top, 18)
        }.padding(24).frame(maxWidth: .infinity, maxHeight: .infinity).background(.black.opacity(0.75), ignoresSafeAreaEdges: .all)
    }
    private var denied: some View {
        VStack(spacing: 6) {
            Text("The camera is off for this app").font(.head(21)); Text("Switch on Camera and Microphone in Settings.").foregroundStyle(.white.opacity(0.8))
            HStack(spacing: 10) { Button { if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) } } label: { wide("Open Settings").foregroundStyle(.black).background(Brand.cream, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()); Button { leave() } label: { wide("Close") }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }.padding(.top, 18)
        }
    }
    private func stop() async { ask = false; await air.end(); store.endLive(air.m, video: air.isVideo ? air.m.show?.id : nil) }
    private func leave() { Turn.to(.portrait); store.live = false; Task { await air.close() } }
}
