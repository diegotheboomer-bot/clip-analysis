import AVKit
import SwiftUI

struct MatchesPage: View {
    @Environment(Store.self) private var store
    let open: () -> Void
    @State private var edit: Game?
    var body: some View {
        let t = store.team, last = t.played.first
        Page(title: "Matches", teams: true) {
            RoundButton(icon: "plus", name: "Plan a match") { edit = Game(opp: "", at: Calendar.current.date(bySettingHour: 11, minute: 0, second: 0, of: .now.addingTimeInterval(7 * 86400)) ?? .now) }
        } content: {
            if !Sample.t.news.isEmpty { Text(Sample.t.news).fontWeight(.semibold).frame(maxWidth: .infinity, alignment: .leading).padding(16).card().padding(.bottom, 12) }
            if let g = t.planned.first { next(g) }
            if let g = last { latest(g) }
            if t.games.isEmpty {
                VStack(spacing: 6) { Text("No matches yet").font(.headline); Text("Plan the first one, then the camera is ready for it.").small().multilineTextAlignment(.center); WideButton(title: "Plan a match", fill: .white, ink: .black) { edit = Game(opp: "", at: .now.addingTimeInterval(7 * 86400)) }.padding(.top, 14) }.padding(16).padding(.top, 10).card()
            }
            if t.planned.count > 1 { Title("Coming up"); Rows(list: Array(t.planned.dropFirst())) { g in Button { edit = g } label: { Row(icon: g.home ? "house.fill" : "bus.fill", title: g.opp, note: "\(g.when), \(g.time)", value: g.comp) }.buttonStyle(Whole()) } }
            if t.played.contains(where: { $0.score != nil }) { season(t) }
            if t.played.count > 1 { Title("Results"); VStack(spacing: 14) { ForEach(t.played.dropFirst()) { g in result(g) } } }
            Text(Sample.t.foot).small().padding(.top, 28)
        }
        .sheet(item: $edit) { GameEdit(g: $0) }
    }
    private func next(_ g: Game) -> some View {
        VStack(spacing: 14) {
            Button { edit = g } label: {
                HStack(spacing: 14) {
                    VStack(spacing: -2) { Text(g.at.formatted(.dateTime.month(.abbreviated).locale(Game.uk))).font(.caption.weight(.semibold)).foregroundStyle(Brand.mute); Text(g.at.formatted(.dateTime.day().locale(Game.uk))).font(.title2.bold()) }.frame(width: 56, height: 56).background(Brand.card2, in: .rect(cornerRadius: Brand.r2))
                    VStack(alignment: .leading, spacing: 2) { Text(g.opp).font(.title3.bold()); Text("\(g.at.formatted(.dateTime.weekday(.wide).locale(Game.uk))) \(g.time), \(g.home ? "home" : "away")").small() }.lineLimit(1)
                    Spacer(minLength: 0); Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(Brand.mute)
                }.contentShape(.rect)
            }.buttonStyle(Whole()).accessibilityLabel("Next match, \(g.opp), change")
            WideButton(title: "Go live", icon: "dot.radiowaves.left.and.right", fill: Brand.orange, inside: true) { store.goingLive = g.id; store.sheet = true }
        }.padding(12).card()
    }
    private func watch(_ g: Game) { if g.real { open() } else if g.score == nil { edit = g } else { store.say("Sample, only the match of 17 December has video") } }
    /// The newest match, large. The one with the real video takes its texts from our site.
    private func latest(_ g: Game) -> some View {
        let opp = g.real ? Sample.opp : g.opp, score = g.real ? Sample.score : g.score ?? "", day = g.real ? Sample.day : g.when
        return Button { watch(g) } label: {
            VStack(spacing: 0) {
                if let i = g.img { Color.clear.aspectRatio(16 / 9, contentMode: .fit).overlay { Pic(name: i) }.clipped().overlay { Image(systemName: "play.fill").font(.title2).foregroundStyle(.black).frame(width: 60, height: 60).background(.white, in: .circle) } }
                HStack(spacing: 12) { VStack(alignment: .leading, spacing: 2) { Text(opp).font(.title3.bold()); Text(day).small() }.lineLimit(1); Spacer(); Text(score.isEmpty ? "Add score" : score).font(score.isEmpty ? .body.weight(.semibold) : .title.bold()) }.padding(16)
            }.background(Brand.card).clipShape(.rect(cornerRadius: Brand.r))
        }.buttonStyle(Press()).padding(.top, 12).accessibilityLabel(score.isEmpty ? "\(opp), add score" : "Play \(opp), \(score)").contextMenu { if !g.real { Button("Change", systemImage: "pencil") { edit = g } } }
    }
    private func season(_ t: Team) -> some View {
        let l = t.played.compactMap { g in g.us.flatMap { a in g.them.map { a - $0 } } }
        return VStack(alignment: .leading, spacing: 0) {
            Title("This season")
            HStack(spacing: 0) { ForEach([("Played", l.count), ("Won", l.filter { $0 > 0 }.count), ("Drawn", l.filter { $0 == 0 }.count), ("Lost", l.filter { $0 < 0 }.count)], id: \.0) { n, v in VStack(spacing: 2) { Text("\(v)").font(.title.bold()); Text(n).small() }.frame(maxWidth: .infinity) } }.padding(.vertical, 14).card()
        }
    }
    private func result(_ g: Game) -> some View {
        Button { watch(g) } label: {
            HStack(spacing: 14) {
                Group { if let i = g.img { Pic(name: i) } else { Brand.card2.overlay { Image(systemName: "video.fill").foregroundStyle(Brand.mute) } } }.frame(width: 112, height: 63).clipShape(.rect(cornerRadius: Brand.r2))
                VStack(alignment: .leading, spacing: 2) { Text(g.opp).fontWeight(.semibold); Text("\(g.day), \(g.home ? "home" : "away")").small() }.lineLimit(1)
                Spacer(minLength: 4); Text(g.score ?? "Add score").font(g.score == nil ? .subheadline.weight(.semibold) : .title3.bold()).frame(minWidth: 48, alignment: .trailing)
            }.contentShape(.rect)
        }.buttonStyle(Press()).contextMenu { if !g.real { Button("Change", systemImage: "pencil") { edit = g } } }
    }
}

struct GameEdit: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var g: Game
    var body: some View {
        let old = store.team.games.contains { $0.id == g.id }
        Edit(title: g.done ? "Match" : old ? "Planned match" : "Plan a match", ok: !g.opp.trimmingCharacters(in: .whitespaces).isEmpty, save: { store.save(g) }) {
            Section { TextField("Opponent", text: $g.opp).autocorrectionDisabled(); DatePicker("When", selection: $g.at).environment(\.locale, Game.uk) } footer: { Text(store.team.name) }
            Section { Picker("Where", selection: $g.home) { Text("Home").tag(true); Text("Away").tag(false) }.pickerStyle(.segmented); Picker("Kind", selection: $g.comp) { ForEach(["League", "Cup", "Friendly"], id: \.self) { Text($0).tag($0) } } }
            if g.done { Section("Score") { Stepper("\(store.c.name): \(g.us ?? 0)", value: Binding(get: { g.us ?? 0 }, set: { g.us = $0; g.them = g.them ?? 0 }), in: 0...30); Stepper("\(g.opp): \(g.them ?? 0)", value: Binding(get: { g.them ?? 0 }, set: { g.them = $0; g.us = g.us ?? 0 }), in: 0...30) } }
            if old { Button("Delete match", role: .destructive) { store.team.games.removeAll { $0.id == g.id }; dismiss() } }
        }
    }
}

struct CameraPage: View {
    @Environment(Store.self) private var store
    @State private var peek = false
    var body: some View {
        Page(title: "Camera") {
            HStack(spacing: 8) { Circle().fill(store.off ? .gray : .green).frame(width: 9, height: 9); Text(store.off ? "Off" : "Ready").fontWeight(.semibold) }
        } content: {
            ZStack {
                Camera3D().opacity(peek ? 0 : store.off ? 0.35 : 1)
                    .mask { LinearGradient(stops: [.init(color: .clear, location: 0), .init(color: .black, location: 0.1), .init(color: .black, location: 0.8), .init(color: .clear, location: 1)], startPoint: .top, endPoint: .bottom) }
                    .mask { LinearGradient(stops: [.init(color: .clear, location: 0), .init(color: .black, location: 0.14), .init(color: .black, location: 0.86), .init(color: .clear, location: 1)], startPoint: .leading, endPoint: .trailing) }
                if peek { Loop().aspectRatio(16 / 9, contentMode: .fit).clipShape(.rect(cornerRadius: Brand.r)).padding(.horizontal, Brand.side) }
            }.frame(height: 300).padding(.horizontal, -Brand.side)
            VStack(spacing: 12) {
                HStack(spacing: 12) {
                    WideButton(title: peek ? "Show camera" : "Check picture") { if store.off { store.say("Switch the camera on first") } else { withAnimation { peek.toggle() } } }
                    WideButton(title: "Go live", fill: Brand.orange) { store.goingLive = nil; store.sheet = true }
                }
                HStack(spacing: 12) { gauge("Battery", "82%", 0.82); gauge("Room to record", "2 h 40", 0.88) }
                VStack(spacing: 0) { row("Internet", "Phone hotspot"); Divider(); row("Heat", "Normal"); Divider(); row("Last match", store.upload) }.padding(.horizontal, 16).card()
                WideButton(title: store.off ? "Switch on again" : "Save and switch off") { withAnimation { store.off.toggle(); peek = false }; store.say(store.off ? "Now press the button out" : "Camera is ready") }
            }
            Text("Demo. No camera is connected yet, so these numbers are samples. The 3D model is our final design.").small().padding(.top, 24)
        }
    }
    private func gauge(_ t: String, _ v: String, _ p: Double) -> some View { VStack(alignment: .leading, spacing: 4) { Text(t).small(); Text(v).font(.title.bold()); GeometryReader { g in Capsule().fill(Color(white: 0.18)).overlay(alignment: .leading) { Capsule().fill(.white).frame(width: g.size.width * p) } }.frame(height: 6).padding(.top, 6) }.frame(maxWidth: .infinity, alignment: .leading).padding(16).card() }
    private func row(_ a: String, _ b: String) -> some View { HStack { Text(a); Spacer(); Text(b).foregroundStyle(Brand.mute) }.frame(height: 54) }
}

/// A short piece of the follow camera, again and again.
struct Loop: View {
    @State private var p = AVQueuePlayer()
    @State private var l: AVPlayerLooper?
    var body: some View { VideoLayer(player: p).background(.black).onAppear { p.isMuted = true; l = AVPlayerLooper(player: p, templateItem: AVPlayerItem(url: Brand.videos.appending(path: "v2/follow_003.mp4"))); p.play() }.onDisappear { p.pause() } }
}

struct GoLiveSheet: View {
    @Environment(Store.self) private var store
    @State private var who = 0
    private var all: [(team: Team, game: Game)] { store.c.teams.flatMap { t in t.planned.map { (team: t, game: $0) } }.sorted { $0.game.at < $1.game.at } }
    private var chosen: (team: Team, game: Game)? { all.first { $0.game.id == store.goingLive } ?? all.first }
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { Text("Go live").font(.title.bold()); Spacer(); Button { store.sheet = false } label: { Image(systemName: "xmark").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Close") }
            VStack(spacing: 0) { Menu { ForEach(all, id: \.game.id) { x in Button("\(x.game.opp), \(x.team.name)") { store.goingLive = x.game.id } } } label: { HStack { Text("Match").foregroundStyle(.secondary); Spacer(); Text(chosen?.game.opp ?? "No match planned").fontWeight(.semibold); if all.count > 1 { Image(systemName: "chevron.up.chevron.down").font(.footnote).foregroundStyle(.secondary) } }.frame(height: 54).contentShape(.rect) }.buttonStyle(Whole()).disabled(all.isEmpty); Divider(); row("Team", chosen?.team.name ?? "–"); Divider(); row("Camera", store.off ? "Off" : "Ready, 82%") }.padding(.horizontal, 16).background(.black.opacity(0.25), in: .rect(cornerRadius: Brand.r)).padding(.top, 14)
            Text("Who can watch").fontWeight(.semibold).padding(.top, 22).padding(.bottom, 10)
            Picker("Who can watch", selection: $who) { Text("Everyone").tag(0); Text("With the link").tag(1) }.pickerStyle(.segmented).controlSize(.large)
            Text(who == 0 ? "Shows on your YouTube channel and club page." : "Only people you send the link to can watch.").font(.subheadline).foregroundStyle(.secondary).padding(.top, 10)
            Spacer(minLength: 20)
            WideButton(title: "Go live", icon: "dot.radiowaves.left.and.right", fill: Brand.orange) { if store.off { store.sheet = false; store.say("Switch the camera on first") } else { store.goingLive = chosen?.game.id; store.sheet = false; Task { try? await Task.sleep(for: .milliseconds(450)); store.live = true } } }
        }.padding(22).presentationDetents([.height(490)]).presentationDragIndicator(.hidden)
    }
    private func row(_ a: String, _ b: String) -> some View { HStack { Text(a).foregroundStyle(.secondary); Spacer(); Text(b).fontWeight(.semibold) }.frame(height: 54) }
}

/// The match being sent. It rolls from start to end: no score, half-time or marks.
struct LivePage: View {
    @Environment(Store.self) private var store
    @State private var since = Date.now
    @State private var end = false
    var body: some View {
        ZStack {
            Pic(name: "last2.webp").blur(radius: 50).overlay(.black.opacity(0.5)).ignoresSafeArea()
            VStack(spacing: 0) {
                HStack {
                    TimelineView(.periodic(from: since, by: 1)) { t in HStack(spacing: 9) { Circle().fill(Brand.orange).frame(width: 10, height: 10); Text("Live \(clock(t.date.timeIntervalSince(since)))").monospacedDigit().fontWeight(.semibold) }.padding(.horizontal, 18).frame(height: 44).glassEffect() }
                    Spacer()
                    ShareLink(item: URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/dashboard.html#club/u13")!) { Image(systemName: "square.and.arrow.up").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Share the live link")
                }.padding(.horizontal, Brand.side)
                Spacer()
                Text("\(store.c.name)\n\(store.liveGame?.opp ?? "Training")").font(.title.bold()).multilineTextAlignment(.center).padding(.bottom, 24)
                Loop().aspectRatio(16 / 9, contentMode: .fit)
                Text("The camera follows the game by itself.\nYou can put your phone away.").font(.subheadline).multilineTextAlignment(.center).padding(.top, 16)
                Text("Demo, nothing is really sent.").small().padding(.top, 8)
                Spacer()
                HStack { fact("82%", "Battery"); fact("Good", "Internet"); fact("Normal", "Heat") }.frame(height: 76).glassEffect(in: .rect(cornerRadius: Brand.r)).padding(.horizontal, Brand.side)
                HStack(spacing: 12) {
                    big(end ? "Keep going" : store.mic ? "Sound on" : "Sound off", end ? nil : store.mic ? "mic.fill" : "mic.slash.fill", false) { if end { end = false } else { store.mic.toggle() } }
                    big(end ? "Yes, end it" : "End match", end ? nil : "stop.fill", true) { if end { store.endLive(); store.upload = "Uploading, 4%"; store.say("Saved. Uploading now") } else { end = true } }
                }.padding(.horizontal, Brand.side).padding(.top, 12)
            }.padding(.vertical, 6)
        }.onAppear { since = .now; UIApplication.shared.isIdleTimerDisabled = true }.onDisappear { UIApplication.shared.isIdleTimerDisabled = false }
    }
    private func fact(_ v: String, _ t: String) -> some View { VStack { Text(v).font(.headline); Text(t).font(.subheadline).foregroundStyle(.white.opacity(0.8)) }.frame(maxWidth: .infinity) }
    @ViewBuilder private func big(_ t: String, _ i: String?, _ white: Bool, _ act: @escaping () -> Void) -> some View {
        let l = HStack(spacing: 8) { if let i { Image(systemName: i) }; Text(t) }.font(.body.weight(.semibold)).frame(maxWidth: .infinity).frame(height: 60)
        if white { Button { withAnimation(.snappy) { act() } } label: { l.foregroundStyle(.black).background(.white, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()) } else { Button { withAnimation(.snappy) { act() } } label: { l }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .rect(cornerRadius: Brand.r)) }
    }
}

struct ToastView: View {
    @Environment(Store.self) private var store
    var body: some View { ZStack { if !store.toast.isEmpty { Text(store.toast).font(.subheadline.weight(.semibold)).padding(.horizontal, 20).frame(height: 46).glassEffect().transition(.opacity.combined(with: .move(edge: .bottom))) } }.animation(.snappy, value: store.toast).allowsHitTesting(false) }
}
