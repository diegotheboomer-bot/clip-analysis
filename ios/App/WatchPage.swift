import SwiftUI

/// Everything there is to watch, like YouTube: live first, the teams somebody follows before all others. No account needed.
/// Other clubs are here only when they switched on "Everyone can watch our games".
struct WatchPage: View {
    @Environment(Store.self) private var store
    var run: (() -> Void)?      // only for who has no team yet
    let open: () -> Void
    private let a = Account.shared
    @State private var side: Server.Side?
    @State private var film: Game?
    @State private var word = ""
    @State private var found: [Server.Side]?
    var body: some View {
        let l = a.feed, live = l.filter(\.live), old = l.filter { !$0.live }
        Page(title: "Watch") { Word(width: 88) } content: {
            HStack(spacing: 10) {
                Image(systemName: "magnifyingglass").foregroundStyle(Brand.mute).accessibilityHidden(true)
                TextField("Find a team or club", text: $word).autocorrectionDisabled().submitLabel(.search)
                if !word.isEmpty { Button { word = "" } label: { Image(systemName: "xmark.circle.fill").foregroundStyle(Brand.mute).frame(width: 44, height: 54) }.accessibilityLabel("Clear") }
            }.frame(height: 54).padding(.leading, 16).padding(.trailing, word.isEmpty ? 16 : 0).card().padding(.top, 4)
            if let run, word.isEmpty {
                Button(action: run) {
                    HStack(spacing: 0) {
                        VStack(alignment: .leading, spacing: 3) { Text("Film your own team").font(.title3.bold()); Text("Start with your iPhone").font(.subheadline) }.multilineTextAlignment(.leading).fixedSize()
                        Spacer(minLength: 0)
                    }.foregroundStyle(.white).padding(.leading, 18).frame(height: 116)
                        .background(alignment: .trailing) { FrontCam().frame(width: 200).offset(x: 62) }.background(Brand.orange).clipShape(.rect(cornerRadius: Brand.r)).contentShape(.rect)
                }.buttonStyle(Press()).accessibilityElement(children: .combine).padding(.top, 14)
            }
            if word.count > 1 {
                if let found { if found.isEmpty { empty("No team with that name", "Only teams that show their games to everyone are here.") } else { Title("Teams"); Rows(list: found) { t in Button { side = t } label: { SideRow(t: t) }.buttonStyle(Whole()) } } }
            } else {
                if !a.teams.isEmpty {
                    Title("Teams you follow")
                    ScrollView(.horizontal) { HStack(alignment: .top, spacing: 18) { ForEach(a.teams) { t in Button { side = t } label: { VStack(spacing: 6) { Badge(name: t.club, colour: t.colour, size: 60); Text(t.club).font(.footnote.weight(.semibold)).lineLimit(2).multilineTextAlignment(.center) }.frame(width: 76) }.buttonStyle(Press()).accessibilityLabel("\(t.club) \(t.name)") } } }.scrollIndicators(.hidden).scrollClipDisabled()
                }
                part("Live from your teams", live.filter(\.following)); part("Live now", live.filter { !$0.following })
                part("Latest from your teams", old.filter(\.following)); part("New games", old.filter { !$0.following })
                if l.isEmpty { empty("No games yet", "Games show up here by themselves.") }
            }
            if a.sample { Text("Sample games. With the club accounts these are real, and only from clubs that want to be seen.").small().padding(.top, 28) }
        }
        .task { await a.watch(); if UserDefaults.standard.bool(forKey: "side") { side = a.feed.first { !$0.mine }?.side } }      // "-side YES": for the pictures of the build
        .task(id: word) { found = nil; guard word.count > 1 else { return }; try? await Task.sleep(for: .milliseconds(300)); if Task.isCancelled { return }; let w = await a.find(word); if !Task.isCancelled { found = w } }
        .fullScreenCover(item: $side) { SidePage(t: $0, open: open) }
        .fullScreenCover(item: $film) { OwnFilm(g: $0) }
    }
    private func empty(_ a: String, _ b: String) -> some View { VStack(spacing: 6) { Text(a).font(.headline); Text(b).small().multilineTextAlignment(.center) }.frame(maxWidth: .infinity).padding(.vertical, 50) }
    @ViewBuilder private func part(_ t: String, _ l: [Server.Show]) -> some View {
        if !l.isEmpty { Title(t); VStack(spacing: 26) { ForEach(l) { x in ShowCard(x: x, side: { side = x.side }) { x.play(store, $film, open) } } } }
    }
}

extension Server.Show {
    @MainActor func play(_ store: Store, _ film: Binding<Game?>, _ open: () -> Void) {
        if id == "real" { open() }
        else if live, air == true { var g = Game(opp: title, at: Date(timeIntervalSince1970: at / 1000)); g.id = id; g.live = true; g.cloud = 1; film.wrappedValue = g }
        else if !live, films ?? 0 > 0 { var g = Game(opp: title, at: Date(timeIntervalSince1970: at / 1000)); g.id = id; g.cloud = films; film.wrappedValue = g }
        else if let y = yt, let u = URL(string: "https://youtu.be/" + y) { UIApplication.shared.open(u) } else { store.say("A sample, there is no video behind it") }
    }
    var day: String { Date(timeIntervalSince1970: at / 1000).formatted(.dateTime.day().month(.abbreviated).locale(Game.uk)) }
}
extension Server.Side { var link: URL { URL(string: Online.site.absoluteString + "my.html?team=" + id)! } }
extension Store { var side: Server.Side { Server.Side(id: real ? team.id : c.name + team.name, name: team.name, club: c.name, colour: c.colour, following: true, mine: true) } }

struct ShowShot: View {
    let x: Server.Show
    var body: some View {
        Color.clear.aspectRatio(16 / 9, contentMode: .fit).overlay {
            if let i = x.img { Pic(name: i) } else if let y = x.yt { AsyncImage(url: URL(string: "https://i.ytimg.com/vi/\(y)/hqdefault.jpg")) { $0.resizable().scaledToFill() } placeholder: { Brand.card2 } } else { Brand.card2.overlay { Image(systemName: "play.fill").foregroundStyle(Brand.mute) } }
        }.clipped()
    }
}
/// One game, large. The picture plays it, the club under it opens the page of the team.
struct ShowCard: View {
    let x: Server.Show
    var side: (() -> Void)?
    let play: () -> Void
    private let a = Account.shared
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Button(action: play) {
                ShowShot(x: x).clipShape(.rect(cornerRadius: Brand.r))
                    .overlay(alignment: .topLeading) { if x.live { HStack(spacing: 7) { Circle().fill(Brand.orange).frame(width: 9, height: 9); Text("Live") }.font(.subheadline.weight(.bold)).padding(.horizontal, 12).frame(height: 32).background(.black.opacity(0.75), in: .rect(cornerRadius: Brand.r2)).padding(10) } }
                    .overlay(alignment: .bottomTrailing) { if let s = x.score { Text(s).font(.headline).monospacedDigit().padding(.horizontal, 12).frame(height: 32).background(.black.opacity(0.75), in: .rect(cornerRadius: Brand.r2)).padding(10) } }
            }.buttonStyle(Press()).accessibilityLabel("\(x.live ? "Live, " : "")\(x.title)")
            if let side {
                HStack(spacing: 12) {
                    Button(action: side) {
                        HStack(spacing: 12) { Badge(name: x.club, colour: x.colour, size: 40); VStack(alignment: .leading, spacing: 1) { Text(x.title).fontWeight(.semibold).lineLimit(2).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true); Text(x.live ? x.teamName : "\(x.teamName), \(x.day)").small().lineLimit(1) }; Spacer(minLength: 4) }.contentShape(.rect)
                    }.buttonStyle(Whole()).accessibilityHint("Opens the team page")
                    if !x.mine {
                        FollowButton(t: x.side, on: x.following)
                        Menu { Button("Report this video", systemImage: "flag") { Task { await a.report(x) } } } label: { Image(systemName: "ellipsis").foregroundStyle(Brand.mute).frame(width: 28, height: 44).contentShape(.rect) }.accessibilityLabel("More")
                    }
                }
            }
        }
    }
}
struct FollowButton: View {
    let t: Server.Side
    let on: Bool
    var wide = false
    var done: (Bool) -> Void = { _ in }
    var body: some View {
        Button { Task { let v = !on; if await Account.shared.follow(t, v) { done(v) } } } label: {
            Text(on ? "Following" : "Follow").font(wide ? .body.weight(.semibold) : .subheadline.weight(.bold)).foregroundStyle(on ? .white : .black).padding(.horizontal, 14).frame(maxWidth: wide ? .infinity : nil).frame(height: wide ? 54 : 40).background(on ? Brand.card2 : .white, in: .rect(cornerRadius: wide ? Brand.r : Brand.r2))
        }.buttonStyle(Press()).accessibilityLabel("\(on ? "Stop following" : "Follow") \(t.club) \(t.name)")
    }
}
struct SideRow: View {
    let t: Server.Side
    var body: some View {
        HStack(spacing: 12) { Badge(name: t.club, colour: t.colour, size: 40); VStack(alignment: .leading, spacing: 1) { Text(t.club).fontWeight(.semibold); Text(t.name).small() }.lineLimit(1); Spacer(minLength: 8); Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(Brand.mute).accessibilityHidden(true) }.frame(height: 62).contentShape(.rect)
    }
}

/// The page of a team, like a channel: who they are, Follow, and all their games.
struct SidePage: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var t: Server.Side
    let open: () -> Void
    @State private var film: Game?
    @State private var gone = false
    var body: some View {
        let l = t.games ?? [], live = l.filter(\.live), old = l.filter { !$0.live }
        Page(title: t.club) { RoundButton(icon: "xmark", name: "Close") { dismiss() } } content: {
            HStack(spacing: 16) {
                Badge(name: t.club, colour: t.colour, size: 72)
                VStack(alignment: .leading, spacing: 2) { Text(t.name).font(.title3.bold()); if t.games != nil { Text(l.count == 1 ? "1 game" : "\(l.count) games").small() } }
                Spacer()
                if !Account.shared.sample { ShareLink(item: t.link) { Image(systemName: "square.and.arrow.up").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.accessibilityLabel("Share this team") }
            }.padding(.top, 8)
            if t.mine != true { FollowButton(t: t, on: t.following, wide: true) { t.following = $0 }.padding(.top, 18) }
            if !live.isEmpty { Title("Live now"); VStack(spacing: 16) { ForEach(live) { x in ShowCard(x: x) { play(x) } } } }
            if !old.isEmpty { Title("All games"); VStack(spacing: 0) { ForEach(Array(old.enumerated()), id: \.element.id) { i, x in if i > 0 { Divider() }; row(x).padding(.vertical, 12) } }.group() }
            if t.games == nil { Group { if gone { Text("This page does not open. Check the internet and try again.") } else { ProgressView() } }.frame(maxWidth: .infinity).padding(.top, 60) }
            else if l.isEmpty { VStack(spacing: 6) { Text("No games yet").font(.headline); Text("Follow the team, then you see the first one.").small() }.frame(maxWidth: .infinity).padding(.top, 60) }
        }
        .task { if let x = await Account.shared.page(t) { let m = t.mine; t = x; if m == true { t.mine = true } } else { gone = true } }
        .fullScreenCover(item: $film) { OwnFilm(g: $0) }
        .overlay(alignment: .bottom) { ToastView().padding(.bottom, 20) }
    }
    private func play(_ x: Server.Show) {
        if x.id == "real" { dismiss(); Task { try? await Task.sleep(for: .milliseconds(500)); open() } } else { x.play(store, $film, open) }
    }
    private func row(_ x: Server.Show) -> some View {
        Button { play(x) } label: {
            HStack(spacing: 14) {
                ShowShot(x: x).frame(width: 112, height: 63).clipShape(.rect(cornerRadius: Brand.r2))
                VStack(alignment: .leading, spacing: 2) { Text(x.opp).fontWeight(.semibold); Text("\(x.day), \(x.home ? "home" : "away")").small() }.lineLimit(1)
                Spacer(minLength: 4); Text(x.score ?? "").font(.title3.bold()).monospacedDigit()
            }.contentShape(.rect)
        }.buttonStyle(Press())
    }
}

extension Server.Show {
    /// For looking around without an account server.
    static var samples: [Server.Show] {
        let now = Date.now.timeIntervalSince1970 * 1000
        func s(_ id: String, _ club: String, _ team: String, _ opp: String, _ c: Int, _ img: String, _ a: Int, _ b: Int, days: Double = 0) -> Server.Show { let mine = club == "Northvale FC"; return .init(id: id, team: club + team, teamName: team, club: club, opp: opp, colour: c, at: now - days * 864e5, home: true, live: days == 0, mine: mine, open: true, following: mine, us: a, them: b, yt: nil, img: img) }
        return [s("s1", "Northvale FC", "U13 Boys", "Westgate Colts", 0, "g2.jpg", 2, 1), s("s2", "Fairmont", "Women", "Lakeside", 1, "g3.jpg", 0, 0), s("s3", "Harbour Town", "First team", "Elm Park", 2, "g6.jpg", 1, 3), s("s4", "St. Aldric", "U18", "Northgate", 3, "g1.jpg", 1, 1),
                s("real", "Northvale FC", "U13 Boys", "Riverside Rovers", 0, "last2.webp", 1, 1, days: 12), s("n2", "Northvale FC", "U13 Boys", "Brookfield", 0, "g2.jpg", 2, 1, days: 19), s("n3", "Northvale FC", "U13 Boys", "St. Aldric", 0, "g4.jpg", 3, 0, days: 26),
                s("f2", "Fairmont", "Women", "Oakfield", 1, "g5.jpg", 4, 2, days: 3), s("h2", "Harbour Town", "First team", "Brookfield", 2, "g4.jpg", 2, 0, days: 5), s("f3", "Fairmont", "Women", "Riverside Rovers", 1, "g1.jpg", 1, 1, days: 10), s("f4", "Fairmont", "Women", "Elm Park", 1, "g6.jpg", 0, 2, days: 17), s("a2", "St. Aldric", "U18", "Westgate Colts", 3, "g3.jpg", 3, 3, days: 8)]
    }
}
