import SwiftUI

/// Before the match: which one, who can watch, how long. Then the camera opens.
struct GoLiveSheet: View {
    @Environment(Store.self) private var store
    @AppStorage("liveAll") private var all = false             // with the link only, until the club chooses otherwise: these are often children
    @AppStorage("liveHalf") private var half = 30
    @State private var tube = false
    private var games: [(team: Team, game: Game)] { store.c.teams.flatMap { t in t.planned.map { (team: t, game: $0) } }.sorted { $0.game.at < $1.game.at } }
    private var chosen: (team: Team, game: Game)? { games.first { $0.game.id == store.goingLive } }
    var body: some View {
        let yt = YouTube.shared
        VStack(alignment: .leading, spacing: 0) {
            HStack { Text("Go live").font(.title.bold()); Spacer(); RoundButton(icon: "xmark", name: "Close") { store.sheet = false } }
            VStack(spacing: 0) {
                Menu { ForEach(games, id: \.game.id) { x in Button("\(x.game.opp), \(x.team.name)") { store.goingLive = x.game.id } }; Button("Training, \(store.team.name)") { store.goingLive = nil } } label: { pick("Match", chosen?.game.opp ?? "Training") }.buttonStyle(Whole()).accessibilityLabel("Match, \(chosen?.game.opp ?? "Training")")
                Divider(); row("Team", chosen?.team.name ?? store.team.name); Divider(); row("Camera", "This iPhone"); Divider()
                Button { tube = true } label: { HStack { Text("YouTube").foregroundStyle(.secondary); Spacer(); Text(yt.channel?.name ?? "Connect").fontWeight(.semibold).lineLimit(1); Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(.secondary) }.frame(height: 52).contentShape(.rect) }.buttonStyle(Whole()).accessibilityLabel("YouTube channel").accessibilityValue(yt.channel?.name ?? "Not connected")
                if chosen != nil { Divider(); Menu { ForEach([20, 25, 30, 35, 40, 45], id: \.self) { n in Button("2 × \(n) minutes") { half = n } } } label: { pick("Length", "2 × \(half) minutes") }.buttonStyle(Whole()) }
            }.padding(.top, 8).sheet(isPresented: $tube) { YouTubeSheet() }
            Text("Who can watch").fontWeight(.semibold).padding(.top, 18).padding(.bottom, 10)
            Picker("Who can watch", selection: $all) { Text("With the link").tag(false); Text("Everyone").tag(true) }.pickerStyle(.segmented).controlSize(.large)
            Text("Players under 16? YouTube wants an adult to be seen in the video too.").font(.subheadline).foregroundStyle(.secondary).padding(.top, 10).fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 16)
            WideButton(title: yt.channel == nil ? "Connect YouTube" : "Open the camera", icon: yt.channel == nil ? "play.rectangle.fill" : "video.fill", fill: yt.channel == nil ? .white : Brand.orange, ink: yt.channel == nil ? .black : .white) { if yt.channel == nil || yt.live == false { tube = true } else { go() } }
        }.padding(22).presentationDetents([.height(chosen == nil ? 545 : 598)]).presentationDragIndicator(.hidden)
            .task { if store.goingLive != nil, store.liveGame == nil { store.goingLive = nil }; await yt.check() }
    }
    private func go() {
        let x = chosen, a = Air.shared
        a.m = Air.Match(game: x?.game.id, team: x?.team.name ?? store.team.name, us: store.c.name, them: x?.game.opp ?? "", home: x?.game.home ?? true, all: all, half: half)
        store.sheet = false
        Task { try? await Task.sleep(for: .milliseconds(450)); store.live = true }
    }
    private func row(_ a: String, _ b: String) -> some View { HStack { Text(a).foregroundStyle(.secondary); Spacer(); Text(b).fontWeight(.semibold) }.frame(height: 52) }
    private func pick(_ a: String, _ b: String) -> some View { HStack { Text(a).foregroundStyle(.secondary); Spacer(); Text(b).fontWeight(.semibold).lineLimit(1); Image(systemName: "chevron.up.chevron.down").font(.footnote).foregroundStyle(.secondary) }.frame(height: 52).contentShape(.rect) }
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
        .alert("End the match?", isPresented: $end) { Button("End it", role: .destructive) { Task { await stop() } }; Button("Keep going", role: .cancel) {} } message: { Text("The live video on YouTube stops.") }
    }
    private var side: UIInterfaceOrientation { (UIApplication.shared.connectedScenes.first as? UIWindowScene)?.effectiveGeometry.interfaceOrientation ?? .landscapeRight }

    private var controls: some View {
        VStack(spacing: 10) {
            HStack(spacing: 10) {
                Spacer()
                if !air.trouble.isEmpty { Text(air.trouble).font(.subheadline.weight(.semibold)).padding(.horizontal, 16).padding(.vertical, 10).glassEffect(in: .rect(cornerRadius: Brand.r2)).frame(maxWidth: 330, alignment: .trailing) } else if let w = warning { pill(w) }
                if air.step != .ready { state; if let u = air.watch { ShareLink(item: u) { Image(systemName: "square.and.arrow.up").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Share the live link") } }
                RoundButton(icon: air.mic ? "mic.fill" : "mic.slash.fill", name: air.mic ? "Sound is on" : "Sound is off") { air.sound(!air.mic) }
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
                    Button { end = true } label: { wide("End").foregroundStyle(.black).background(.white, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press())
                } else {
                    Spacer(minLength: 0)
                    Button { Task { await air.start() } } label: { HStack(spacing: 8) { if air.step == .ready { Image(systemName: "dot.radiowaves.left.and.right") } else { ProgressView() }; Text(air.step == .starting ? "Starting" : air.step == .ending ? "Saving" : air.m.show == nil ? "Go live" : "Go on live") }.font(.body.weight(.semibold)).frame(width: 190, height: 54).background(Brand.orange, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()).disabled(air.step != .ready || !air.ready)
                }
            }
        }.padding(.vertical, 14).animation(.snappy, value: ask)
    }
    private func near(_ z: Double) -> Bool { air.zooms.last { $0 <= air.zoom + 0.01 } == z }
    private func label(_ z: Double) -> String { z.formatted(.number.precision(.fractionLength(0...1))) }
    private func wide(_ t: String) -> some View { Text(t).font(.body.weight(.semibold)).lineLimit(1).fixedSize().padding(.horizontal, 20).frame(height: 54) }
    private func pill(_ t: String) -> some View { Text(t).font(.subheadline.weight(.semibold)).lineLimit(1).padding(.horizontal, 16).frame(height: 44).glassEffect() }
    /// Only one warning at a time, the worst first.
    private var warning: String? {
        if air.step == .on, air.net == .lost { return "No internet, still recording" }
        if air.hot { return "Phone is hot, keep the sun off it" }
        if air.battery > 0, air.battery <= 20 { return "Battery \(air.battery)%" }
        if air.step == .on, air.net == .weak { return "Weak internet" }
        return nil
    }
    private var state: some View {
        HStack(spacing: 9) {
            Circle().fill(air.net == .lost || !air.onYouTube ? .white.opacity(0.5) : Brand.orange).frame(width: 10, height: 10)
            Text(air.step == .starting || !air.onYouTube && air.net != .lost ? "Starting" : air.net == .lost ? "Waiting" : "Live \(clock(air.now.timeIntervalSince(air.began)))").monospacedDigit()
            if let w = air.watching, air.onYouTube { Image(systemName: "eye.fill").font(.footnote); Text("\(w)").monospacedDigit() }
        }.font(.body.weight(.semibold)).padding(.horizontal, 16).frame(height: 44).glassEffect().accessibilityElement(children: .combine)
    }
    /// One goal button for each team, on the same side as in the picture.
    private func score(_ left: Bool) -> some View {
        let ours = left == air.m.home, name = ours ? air.m.us : air.m.them
        return Button { withAnimation(.snappy) { air.goal(ours); ask = true }; let id = air.m.goals.last?.id; Task { try? await Task.sleep(for: .seconds(15)); if air.m.goals.last?.id == id { ask = false } } } label: { HStack(spacing: 6) { Image(systemName: "plus").font(.subheadline.bold()); Text(name.split(separator: " ").first.map(String.init) ?? name).lineLimit(1) }.font(.body.weight(.semibold)).padding(.horizontal, 16).frame(height: 54).frame(maxWidth: 150) }
            .buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)).accessibilityLabel("Goal \(name)")
    }
    private func scored(_ g: Air.Goal) -> some View {
        let squad = store.c.teams.first { $0.name == air.m.team }?.squad ?? []
        return HStack(spacing: 14) {
            Text(g.ours && !squad.isEmpty ? "Who scored?" : "Goal \(g.ours ? air.m.us : air.m.them)").font(.body.weight(.semibold)).lineLimit(1).fixedSize()
            if g.ours { ScrollView(.horizontal) { HStack(spacing: 8) { ForEach(squad) { s in Button { air.scorer(s.no); ask = false } label: { Text(s.no).font(.body.weight(.bold)).frame(width: 44, height: 44).background(.white.opacity(0.14), in: .circle) }.buttonStyle(Whole()).accessibilityLabel("Number \(s.no) scored") } } }.scrollIndicators(.hidden) } else { Spacer(minLength: 0) }
            Button("Undo") { air.undo(); ask = false }.fontWeight(.semibold).frame(height: 44).buttonStyle(Whole())
        }.padding(.horizontal, 18).frame(height: 60).glassEffect(in: .rect(cornerRadius: Brand.r))
    }

    private var over: some View {
        VStack(spacing: 6) {
            Text(match ? "\(air.m.home ? air.m.us : air.m.them) \(air.m.count(air.m.home))–\(air.m.count(!air.m.home)) \(air.m.home ? air.m.them : air.m.us)" : "Training is over").font(.title.bold()).multilineTextAlignment(.center)
            Text([air.isVideo ? "The video is on your YouTube channel." : "The live video never started on YouTube.", air.saved].joined(separator: " ")).foregroundStyle(.white.opacity(0.8)).multilineTextAlignment(.center)
            HStack(spacing: 10) {
                if air.isVideo, let u = air.watch { Link(destination: u) { wide("Watch on YouTube") }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }
                if let f = air.film { ShareLink(item: f) { wide("Save recording") }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }
                Button { leave() } label: { wide("Done").foregroundStyle(.black).background(.white, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press())
            }.padding(.top, 18)
        }.padding(24).frame(maxWidth: .infinity, maxHeight: .infinity).background(.black.opacity(0.75), ignoresSafeAreaEdges: .all)
    }
    private var denied: some View {
        VStack(spacing: 6) {
            Text("The camera is off for this app").font(.title2.bold()); Text("Switch on Camera and Microphone in Settings.").foregroundStyle(.white.opacity(0.8))
            HStack(spacing: 10) { Button { if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) } } label: { wide("Open Settings").foregroundStyle(.black).background(.white, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()); Button { leave() } label: { wide("Close") }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }.padding(.top, 18)
        }
    }
    private func stop() async { ask = false; await air.end(); store.endLive(air.m, video: air.isVideo ? air.m.show?.id : nil) }
    private func leave() { Turn.to(.portrait); store.live = false; Task { await air.close() } }
}
