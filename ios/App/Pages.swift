import AVKit
import SwiftUI

struct MatchesPage: View {
    @Environment(Store.self) private var store
    var viewer = false          // only watches: nothing to film or change
    private var fan: Bool { viewer || !store.runs }
    var stats: (() -> Void)?
    let open: () -> Void
    @State private var every = false      // all earlier games under each other
    @State private var edit: Game?
    @State private var own: Game?
    var body: some View {
        let t = store.team, seen = t.played.filter { !fan || $0.films == nil || $0.yt != nil }, big = seen.first(where: hasVideo), going = t.games.filter { $0.done && $0.keep == true }, rest = seen.filter { $0.id != big?.id }
        let hero = big != nil && going.isEmpty && (store.real || Sample.t.news.isEmpty) && !t.games.contains { $0.live == true && !$0.done }
        Page(title: "Matches", teams: true, hero: hero) {
            if !fan { RoundButton(icon: "plus", name: "New match") { edit = Game(opp: "", at: Calendar.current.date(bySettingHour: 11, minute: 0, second: 0, of: .now.addingTimeInterval(7 * 86400)) ?? .now) } }
        } content: {
            if !Sample.t.news.isEmpty, !store.real { Text(Sample.t.news).fontWeight(.semibold).padding(.vertical, 12) }
            ForEach(t.games.filter { $0.live == true && !$0.done }) { LiveCard(g: $0).padding(.top, 8) }
            if !going.isEmpty { Title("On the way to your club"); Rows(list: going) { g in Row(icon: "arrow.up.circle.fill", title: g.opp, note: Account.shared.sent[g.id] == nil ? Account.shared.stop.isEmpty ? "Waits for Wi-Fi, app open" : Account.shared.stop : "Sending, keep the app open", value: Account.shared.sent[g.id].map { "\(Int($0 * 100))%" } ?? "", arrow: false) } }
            if let g = big { if hero { large(g) } else { Title("Last match"); latest(g) } }
            if let g = t.planned.first { Title("Next match"); next(g) }
            if t.games.isEmpty, !fan {
                VStack(spacing: 6) { Text("No matches yet").font(.head(17)); Text("Plan the first one, then the camera is ready for it.").small().multilineTextAlignment(.center); WideButton(title: "Plan a match", fill: Brand.cream, ink: .black) { edit = Game(opp: "", at: .now.addingTimeInterval(7 * 86400)) }.padding(.top, 14) }.frame(maxWidth: .infinity).padding(.top, 40)
            }
            if t.planned.count > 1 { Title("Coming up"); Rows(list: Array(t.planned.dropFirst())) { g in if fan { planned(g) } else { Button { edit = g } label: { planned(g) }.buttonStyle(Whole()) } } }
            if !rest.isEmpty { Title("Earlier", more: rest.count > 2 ? every ? "Show less" : "See all" : "") { withAnimation(.snappy) { every.toggle() } } }
            if !rest.isEmpty, !every { ScrollView(.horizontal) { LazyHStack(alignment: .top, spacing: 12) { ForEach(rest) { small($0) } } }.scrollIndicators(.hidden).scrollClipDisabled() }
            if !rest.isEmpty, every { if !season(t).isEmpty { Text(season(t)).small() }; VStack(spacing: 0) { ForEach(Array(rest.enumerated()), id: \.element.id) { i, g in if i > 0 { Divider() }; result(g).padding(.vertical, 12) } }.group() }
            if t.games.isEmpty, fan { VStack(spacing: 6) { Text("No matches yet").font(.head(17)); Text("They appear here as soon as the coach plans one.").small() }.frame(maxWidth: .infinity).padding(.top, 60) }
            if !store.real { Text(Sample.t.foot).small().padding(.top, 28) }
        }
        .sheet(item: $edit) { GameEdit(g: $0) }
        .fullScreenCover(item: $own) { OwnFilm(g: $0) }
    }
    private func next(_ g: Game) -> some View {
        VStack(spacing: 8) {
            if fan { planned(g); RemindButton(g: g).padding(.bottom, 16) } else {
                HStack(spacing: 10) {
                    Button { edit = g } label: { planned(g, arrow: false) }.buttonStyle(Whole()).accessibilityLabel("Next match, \(g.opp), change")
                    Button { store.film(g) } label: { HStack(spacing: 7) { Image(systemName: "video.fill").font(.system(size: 14, weight: .bold)); Text("Film") }.font(.head(16)).foregroundStyle(Brand.cream).padding(.horizontal, 16).frame(height: 44).background(Brand.orange, in: .capsule) }.buttonStyle(Press()).fixedSize().accessibilityLabel("Film this match")
                }.padding(.vertical, 4)
            }
        }.group()
    }
    /// The day on the left, then who and when. The same line for the next match and the ones after it.
    private func planned(_ g: Game, arrow: Bool = true) -> some View {
        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: -2) { Mark(g.at.formatted(.dateTime.day().locale(Game.uk)), 25); Text(g.at.formatted(.dateTime.month(.abbreviated).locale(Game.uk))).small() }.frame(width: 48, alignment: .leading)
            VStack(alignment: .leading, spacing: 1) { Text(g.opp).font(.head(17)); Text("\(g.at.formatted(.dateTime.weekday(.wide).locale(Game.uk))) \(g.time), \(g.home ? "home" : "away")").small() }
            Spacer(minLength: 8); if !fan, arrow { Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(Brand.mute).accessibilityHidden(true) }
        }.lineLimit(1).frame(height: 62).contentShape(.rect)
    }
    private func hasVideo(_ g: Game) -> Bool { g.img != nil || g.yt != nil || g.films != nil || g.cloud ?? 0 > 0 }
    private func watch(_ g: Game) { if g.real { open() } else if let y = g.yt, let u = URL(string: "https://youtu.be/" + y) { UIApplication.shared.open(u) } else if g.films != nil || g.cloud ?? 0 > 0 { own = g } else if g.score == nil, !fan { edit = g } else { store.say(store.real ? "There is no video of this match" : "Sample, only the match of 17 December has video") } }
    /// The newest match as the top of the page: the picture goes up behind the title, the score lies on it.
    private func large(_ g: Game) -> some View {
        let opp = g.real ? Sample.opp : g.opp, score = g.real ? Sample.score : g.score ?? ""
        return VStack(spacing: 0) {
            Color.clear.frame(height: 96)
            HStack(spacing: 10) { Text("Last match, \(g.day)").font(.text(15)); Eyes(n: g.views) }.foregroundStyle(Brand.cream.opacity(0.85))
            HStack(spacing: 6) {
                half(store.c.name, store.c.colour, nil)
                Mark(score.isEmpty ? "–" : score, 54).fixedSize().frame(maxWidth: .infinity)
                half(opp, 1, g.real ? MatchData.shared.them : Color(white: 0.36))
            }.padding(.top, 10).accessibilityElement(children: .ignore).accessibilityLabel("\(store.c.name) against \(opp), \(score)")
            HStack(spacing: 10) {
                WideButton(title: "Watch", icon: "play.fill", fill: Brand.cream, ink: .black) { watch(g) }.accessibilityLabel("Play \(opp), \(score)")
                if g.real, let stats { WideButton(title: "Match stats", fill: .white.opacity(0.16)) { stats() } } else if score.isEmpty, !fan { WideButton(title: "Add score", fill: .white.opacity(0.16)) { edit = g } }
            }.padding(.top, 20)
        }
        .background {
            Color.clear.overlay { shot(g) }.clipped()
                .overlay { LinearGradient(stops: [.init(color: Brand.back.opacity(0.85), location: 0.15), .init(color: Brand.back.opacity(0.12), location: 0.5), .init(color: Brand.back.opacity(0.8), location: 0.8)], startPoint: .top, endPoint: .bottom) }
                .mask { LinearGradient(stops: [.init(color: .black, location: 0.68), .init(color: .clear, location: 1)], startPoint: .top, endPoint: .bottom) }
                .padding(.top, -220).padding(.bottom, -24).padding(.horizontal, -Brand.side).allowsHitTesting(false).accessibilityHidden(true)
        }
        .contextMenu { change(g) }
    }
    private func half(_ n: String, _ c: Int, _ paint: Color?) -> some View { VStack(spacing: 7) { Badge(name: n, colour: c, size: 54, paint: paint); Text(n).font(.head(15)).lineLimit(2).multilineTextAlignment(.center).minimumScaleFactor(0.8) }.frame(width: 104) }
    @ViewBuilder private func change(_ g: Game) -> some View { if !g.real, !fan { if let k = g.link { ShareLink("Share the link", item: Game.address(k)) }; Button("Change", systemImage: "pencil") { edit = g } } }
    /// An earlier match as a picture.
    private func small(_ g: Game) -> some View {
        Button { watch(g) } label: {
            VStack(alignment: .leading, spacing: 1) {
                shot(g).frame(width: 164, height: 94).overlay(alignment: .bottomLeading) { ZStack(alignment: .bottomLeading) { LinearGradient(colors: [.clear, .black.opacity(0.6)], startPoint: .center, endPoint: .bottom); Mark(g.score ?? "", 18).padding(.leading, 11).padding(.bottom, 7) } }.clipShape(.rect(cornerRadius: Brand.r2)).padding(.bottom, 7)
                Text(g.opp).font(.text(16, "SemiBold")); HStack(spacing: 8) { Text(g.score == nil && !fan ? "Add score" : g.day).small(); Eyes(n: g.views) }
            }.lineLimit(1).frame(width: 164, alignment: .leading).contentShape(.rect)
        }.buttonStyle(Press()).accessibilityElement(children: .ignore).accessibilityAddTraits(.isButton).accessibilityLabel("Play \(g.opp), \(g.score ?? "no score")").contextMenu { change(g) }
    }
    /// The newest match, smaller, when something else is at the top. The one with the real video takes its texts from our site.
    private func latest(_ g: Game) -> some View {
        let opp = g.real ? Sample.opp : g.opp, score = g.real ? Sample.score : g.score ?? "", day = g.real ? Sample.day : g.when
        return Button { watch(g) } label: {
            let film = hasVideo(g)
            VStack(spacing: 0) {
                if film { Color.clear.aspectRatio(16 / 9, contentMode: .fit).overlay { shot(g) }.score(score).overlay { Image(systemName: "play.fill").font(.title2).foregroundStyle(.black).frame(width: 60, height: 60).background(Brand.cream, in: .circle) }.clipShape(.rect(cornerRadius: Brand.r)) }
                HStack(spacing: 12) { VStack(alignment: .leading, spacing: 2) { Text(opp).font(.head(17)); HStack(spacing: 10) { Text(day).small(); Eyes(n: g.views) } }.lineLimit(1); Spacer(); if score.isEmpty { Text(fan ? "" : "Add score").font(.head(16)) } else if !film { Mark(score, 22) } }.padding(film ? 0 : 16).padding(.top, film ? 12 : 0)
            }.background(film ? .clear : Brand.card, in: .rect(cornerRadius: Brand.r)).contentShape(.rect)
        }.buttonStyle(Press()).accessibilityLabel(score.isEmpty ? "\(opp), add score" : "Play \(opp), \(score)").contextMenu { if !g.real, !fan { if let k = g.link { ShareLink("Share the link", item: Game.address(k)) }; Button("Change", systemImage: "pencil") { edit = g } } }
    }
    /// The picture of a match: our own, or the one YouTube makes of a live match.
    @ViewBuilder private func shot(_ g: Game) -> some View {
        if let i = g.img { Pic(name: i) } else if let y = g.yt { Color.clear.overlay { AsyncImage(url: URL(string: "https://i.ytimg.com/vi/\(y)/hqdefault.jpg")) { $0.resizable().scaledToFill() } placeholder: { Brand.card2 } }.clipped() } else { Brand.card2.overlay { Image(systemName: "video.fill").foregroundStyle(Brand.mute) } }
    }
    /// The season in one line next to the heading.
    private func season(_ t: Team) -> String {
        let l = t.played.compactMap { g in g.us.flatMap { a in g.them.map { a - $0 } } }
        return l.isEmpty ? "" : "\(l.filter { $0 > 0 }.count) won, \(l.filter { $0 == 0 }.count) drawn, \(l.filter { $0 < 0 }.count) lost"
    }
    private func result(_ g: Game) -> some View {
        Button { watch(g) } label: {
            HStack(spacing: 14) {
                shot(g).frame(width: 112, height: 63).clipShape(.rect(cornerRadius: Brand.r2))
                VStack(alignment: .leading, spacing: 2) { Text(g.opp).fontWeight(.semibold); HStack(spacing: 10) { Text("\(g.day), \(g.home ? "home" : "away")").small(); Eyes(n: g.views) } }.lineLimit(1)
                Spacer(minLength: 4); Group { if let s = g.score { Mark(s, 20) } else { Text(fan ? "" : "Add score").font(.text(15, "SemiBold")) } }.frame(minWidth: 48, alignment: .trailing)
            }.contentShape(.rect)
        }.buttonStyle(Press()).contextMenu { if !g.real, !fan { if let k = g.link { ShareLink("Share the link", item: Game.address(k)) }; Button("Change", systemImage: "pencil") { edit = g } } }
    }
}

/// A recording that is only on this phone.
struct OwnFilm: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    let g: Game
    @State private var p = AVQueuePlayer()
    @State private var sure = false
    @State private var far: [URL]?          // the ones at Hauk
    @State private var eyes: Int?
    private func play(_ l: [URL]) { for f in l { p.insert(AVPlayerItem(url: f), after: nil) }; p.play() }
    private var files: [URL] { (g.films ?? []).map { Air.folder.appending(path: $0) }.filter { FileManager.default.fileExists(atPath: $0.path) } }
    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 10) {
                RoundButton(icon: "chevron.left", name: "Back") { dismiss() }
                VStack(alignment: .leading, spacing: 0) { Text(g.opp).font(.head(17)); if g.live == true { HStack(spacing: 10) { LiveTag(); Eyes(n: eyes) } } else { HStack(spacing: 10) { Text(g.day).small(); Eyes(n: eyes ?? g.views) } } }.lineLimit(1); Spacer()
                if let k = g.link { ShareLink(item: Game.address(k)) { Image(systemName: "link").font(.body.weight(.bold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Share the link") }
                if !files.isEmpty { ShareLink(items: files) { Image(systemName: "square.and.arrow.up").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Save or share the video")
                RoundButton(icon: "trash", name: "Delete the video") { sure = true } }
            }.padding(.horizontal, Brand.side).frame(height: 60)
            if files.isEmpty, g.cloud ?? 0 > 0, far == nil { ProgressView().frame(maxHeight: .infinity) } else if files.isEmpty, far ?? [] == [] { Text(g.live == true ? "The live picture does not open. Try again in a moment." : g.cloud ?? 0 > 0 ? "The video does not open. Check the internet and try again." : "The video is no longer on this phone.").frame(maxHeight: .infinity) } else { VideoPlayer(player: p) }
        }.background(Brand.back.ignoresSafeArea())
            .onAppear { try? AVAudioSession.sharedInstance().setCategory(.playback); Turn.mask = .allButUpsideDown; play(files) }
            .task { if files.isEmpty, g.cloud ?? 0 > 0 { far = await Account.shared.films(g) ?? []; play(far ?? []) } }
            .task { guard g.cloud ?? 0 > 0 else { return }; while !Task.isCancelled { if let n = await Account.shared.eyes(g.id, watching: true) { eyes = g.live == true ? n.now : n.all }; try? await Task.sleep(for: .seconds(30)) } }
            .onDisappear { p.pause(); Turn.to(.portrait) }
            .confirmationDialog("Delete this video from the phone?", isPresented: $sure, titleVisibility: .visible) { Button("Delete video", role: .destructive) {
                for f in files { try? FileManager.default.removeItem(at: f) }
                for t in store.c.teams.indices { for k in store.c.teams[t].games.indices where store.c.teams[t].games[k].id == g.id { store.c.teams[t].games[k].films = nil; store.c.teams[t].games[k].keep = nil } }
                dismiss()
            } }
    }
}

/// A match: film it now, or plan it for later. Also to change one that is there.
struct GameEdit: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var g: Game
    @State var now = false
    @State private var picked: Who?
    @State private var kit: Int?       // the shirts of the other team, for the score in the live picture
    private var who: Who { get { picked ?? g.who ?? Who.last(store.team) } nonmutating set { picked = newValue } }
    var body: some View {
        let old = store.team.games.contains { $0.id == g.id }, named = !g.opp.trimmingCharacters(in: .whitespaces).isEmpty
        NavigationStack {
            Form { Group {
                if !old { Picker("When", selection: $now.animation()) { Text("Film now").tag(true); Text("Plan for later").tag(false) }.pickerStyle(.segmented).controlSize(.large).listRowInsets(EdgeInsets()).listRowBackground(Color.clear) }
                Section("Match") {
                    TextField(now ? "Opponent, empty for a training" : "Opponent", text: $g.opp).autocorrectionDisabled()
                    if named, !g.done { Shirts(at: Binding(get: { kit ?? Kit.of(g.opp) }, set: { kit = $0 })) }
                    Picker("Team", selection: Binding(get: { store.c.cur }, set: { store.c.cur = $0 })) { ForEach(store.c.teams) { Text($0.name).tag($0.id) } }.disabled(old)
                    Picker("Where", selection: $g.home) { Text("Home").tag(true); Text("Away").tag(false) }
                    if !now { DatePicker("When", selection: $g.at).environment(\.locale, Game.uk) }
                    Picker("Kind", selection: $g.comp) { ForEach(["League", "Cup", "Friendly"], id: \.self) { Text($0).tag($0) } }
                }
                Section {
                    WhoRows(who: Binding(get: { who }, set: { w in who = w; g.show(w) }))
                    if !now, let k = g.link { ShareLink(item: Game.address(k)) { Label("Share the link", systemImage: "square.and.arrow.up.fill").fontWeight(.semibold).frame(minHeight: 40) } }
                } header: { Text("Who can watch") } footer: { Text(who.says(store.team, tube: g.yt != nil)) }
                if now { Places(who: nil, team: store.team, only: who == .team) }
                if g.done { Section("Score") { Stepper("\(store.c.name): \(g.us ?? 0)", value: Binding(get: { g.us ?? 0 }, set: { g.us = $0; g.them = g.them ?? 0 }), in: 0...30); Stepper("\(g.opp): \(g.them ?? 0)", value: Binding(get: { g.them ?? 0 }, set: { g.them = $0; g.us = g.us ?? 0 }), in: 0...30) } }
                if old { Button("Delete match", role: .destructive) { store.team.games.removeAll { $0.id == g.id }; dismiss() } }
            }.listRowBackground(Brand.card) }.scrollContentBackground(.hidden).background(Brand.back)
            .navigationTitle(g.done ? "Match" : old ? "Planned match" : "New match").navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                if !now { ToolbarItem(placement: .confirmationAction) { Button("Save") { g.show(who); Kit.keep(kit, g.opp); store.save(g); dismiss() }.disabled(!named) } }
            }
            .safeAreaInset(edge: .bottom) { if now { WideButton(title: "Open the camera", icon: "video.fill", fill: Brand.orange) { film(named) }.padding(.horizontal, Brand.side).padding(.bottom, 8) } }
        }.presentationDragIndicator(.visible)
    }
    private func film(_ named: Bool) {
        let w = who; w.keep(store.team); g.show(w)
        if named { g.at = .now; Kit.keep(kit, g.opp); store.save(g) }
        let x = named ? g : nil
        dismiss(); Task { try? await Task.sleep(for: .milliseconds(450)); store.film(x, w) }
    }
}

/// The shirt colour of another team. It is kept on this phone by the name of the team, so the next match against them knows it already.
enum Kit {
    private static func key(_ t: String) -> String { "kit-" + t.trimmingCharacters(in: .whitespaces).lowercased() }
    static func of(_ t: String) -> Int? { UserDefaults.standard.object(forKey: key(t)) as? Int }
    static func keep(_ k: Int?, _ t: String) { if let k { UserDefaults.standard.set(k, forKey: key(t)) } }
}
struct Shirts: View {
    @Binding var at: Int?
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("Their shirts")
            HStack(spacing: 0) { ForEach(Club.colours.indices, id: \.self) { i in
                Button { at = i } label: { Circle().fill(Club.colours[i]).overlay { Circle().strokeBorder(.white.opacity(0.25)) }.frame(width: 30, height: 30).padding(4).overlay { if at == i { Circle().strokeBorder(Brand.cream, lineWidth: 2) } }.frame(maxWidth: .infinity, minHeight: 44).contentShape(.rect) }.buttonStyle(.plain).accessibilityLabel("Colour \(i + 1)").accessibilityAddTraits(at == i ? .isSelected : [])
            } }.padding(.horizontal, -4)
        }.padding(.top, 4)
    }
}

/// Where the video goes: tick one or more. The same choice before a match and on the camera page.
struct Places: View {
    let who: Binding<Who>?          // nil: it is asked above already
    let team: Team
    var only = false                // only the team
    @AppStorage("toYouTube") private var tube = true
    @AppStorage("toHauk") private var hauk = true
    @Environment(Store.self) private var store
    @AppStorage("liveHalf") private var half = 30
    @State private var sheet = false
    var body: some View {
        let c = YouTube.shared.channel, keeps = Account.shared.keeps, shut = only || who?.wrappedValue == .team, y = tube && c != nil && !shut, h = keeps && hauk
        if let who { Section { WhoRows(who: who) } header: { Text("Who can watch") } footer: { Text(who.wrappedValue.says(team)) } }
        Section {
            tick("shield.fill", "Hauk", store.real ? keeps ? "Live in the app and on the website, and kept" : "Needs a plan" : "Comes with the club accounts", h) { hauk.toggle(); Air.shared.m.keep = hauk }.disabled(!keeps).opacity(keeps ? 1 : 0.45)
            tick("play.rectangle.fill", "YouTube", shut ? "Not possible for only the team" : c?.name ?? "Connect your channel once", y) { if c == nil { sheet = true } else { tube.toggle() } }.disabled(shut).opacity(shut ? 0.45 : 1)
            tick("iphone", "This iPhone", "Always recorded, also without internet", true) {}.allowsHitTesting(false)
        } header: { Text("Where the video goes") } footer: { Text(y ? "Players under 16? YouTube wants an adult to be seen in the video too." : h ? "" : "Nobody can watch live like this. It is only recorded, you find it under Matches.") }
        .sheet(isPresented: $sheet) { YouTubeSheet() }
        Section { Picker("Length", selection: $half) { ForEach([20, 25, 30, 35, 40, 45], id: \.self) { Text("2 × \($0) minutes").tag($0) } } }
    }
    private func tick(_ i: String, _ a: String, _ b: String, _ on: Bool, _ act: @escaping () -> Void) -> some View {
        Button(action: act) {
            HStack(spacing: 14) { Tile(icon: i, on: on); VStack(alignment: .leading, spacing: 1) { Text(a).fontWeight(.semibold); Text(b).small() }.lineLimit(1).minimumScaleFactor(0.85); Spacer(); Image(systemName: on ? "checkmark.circle.fill" : "circle").font(.title2).foregroundStyle(on ? Brand.orange : Brand.mute) }.frame(minHeight: 48).contentShape(.rect)
        }.buttonStyle(Whole()).accessibilityLabel(a).accessibilityValue(on ? "On" : "Off")
    }
}

struct CameraPage: View {
    @Environment(Store.self) private var store
    @State private var peek = false
    @State private var practice = false
    var body: some View {
        Page(title: "Camera", low: 150) {
            HStack(spacing: 8) { Circle().fill(store.off ? .gray : .green).frame(width: 9, height: 9); Text(store.off ? "Off" : "Ready").fontWeight(.semibold) }
        } content: {
            ZStack {
                Camera3D().opacity(peek ? 0 : store.off ? 0.35 : 1)
                    .mask { LinearGradient(stops: [.init(color: .clear, location: 0), .init(color: .black, location: 0.1), .init(color: .black, location: 0.8), .init(color: .clear, location: 1)], startPoint: .top, endPoint: .bottom) }
                    .mask { LinearGradient(stops: [.init(color: .clear, location: 0), .init(color: .black, location: 0.14), .init(color: .black, location: 0.86), .init(color: .clear, location: 1)], startPoint: .leading, endPoint: .trailing) }
                if peek { Loop().aspectRatio(16 / 9, contentMode: .fit).clipShape(.rect(cornerRadius: Brand.r)).padding(.horizontal, Brand.side) }
            }.frame(height: 300).padding(.horizontal, -Brand.side)
            VStack(spacing: 12) {
                WideButton(title: "Film a match", icon: "video.fill", fill: Brand.orange) { store.sheet = true }
                WideButton(title: peek ? "Show camera" : "Check picture") { if store.off { store.say("Switch the camera on first") } else { withAnimation { peek.toggle() } } }
                if !store.real { WideButton(title: "Try the live page") { practice = true } }
            }
            Facts(list: [("82%", "battery"), ("2 h 40", "left to film"), ("Normal", "heat")]).padding(.top, 28)
            Title("Recording"); VStack(spacing: 0) { row("Internet", "Phone hotspot"); Divider(); row("Last match", store.upload) }.group()
            WideButton(title: store.off ? "Switch on again" : "Save and switch off") { withAnimation { store.off.toggle(); peek = false }; store.say(store.off ? "Now press the button out" : "Camera is ready") }.padding(.top, 20)
            Text("Filming and going live are real, for now with the camera of this iPhone. The numbers above are samples until your Hauk Cam is connected.").small().padding(.top, 24)
        }.fullScreenCover(isPresented: $practice) { CamLive() }.onAppear { if UserDefaults.standard.integer(forKey: "camlive") > 0 { practice = true } }
    }
    private func row(_ a: String, _ b: String) -> some View { HStack { Text(a); Spacer(); Text(b).foregroundStyle(Brand.mute) }.frame(height: 54) }
}

/// Three numbers next to each other with a thin line between them.
struct Facts: View {
    let list: [(String, String)]
    var body: some View {
        HStack(spacing: 0) {
            ForEach(list.indices, id: \.self) { i in
                VStack(alignment: .leading, spacing: 3) { Mark(list[i].0, 22).minimumScaleFactor(0.6).frame(height: 28); Text(list[i].1).font(.text(14)).foregroundStyle(Brand.mute).lineLimit(1).minimumScaleFactor(0.8) }.frame(maxWidth: .infinity, alignment: .leading).padding(.leading, i > 0 ? 14 : 0)
                    .overlay(alignment: .leading) { if i > 0 { Rectangle().fill(.white.opacity(0.14)).frame(width: 1) } }.accessibilityElement(children: .combine)
            }
        }
    }
}

/// A short piece of the follow camera, again and again.
struct Loop: View {
    @State private var p = AVQueuePlayer()
    @State private var l: AVPlayerLooper?
    var body: some View { VideoLayer(player: p).background(.black).onAppear { p.isMuted = true; l = AVPlayerLooper(player: p, templateItem: AVPlayerItem(url: Brand.videos.appending(path: "v2/follow_003.mp4"))); p.play() }.onDisappear { p.pause() } }
}

struct ToastView: View {
    @Environment(Store.self) private var store
    var body: some View { ZStack { if !store.toast.isEmpty { Text(store.toast).font(.text(15, "SemiBold")).padding(.horizontal, 20).frame(height: 46).glassEffect().transition(.opacity.combined(with: .move(edge: .bottom))) } }.animation(.snappy, value: store.toast).allowsHitTesting(false) }
}
