import SwiftUI

/// Everything there is to watch: live first, the teams somebody follows before all others.
/// Other clubs are here only when they switched on "Show live games to everyone".
struct WatchPage: View {
    @Environment(Store.self) private var store
    let open: () -> Void
    private let a = Account.shared
    @State private var sample = WatchPage.samples
    var body: some View {
        let l = store.real ? a.feed : sample, mine = l.filter { $0.live && $0.following }, others = l.filter { $0.live && !$0.following }, late = l.filter { !$0.live && $0.following }
        Page(title: "Watch") { EmptyView() } content: {
            Color.clear.frame(height: 0).padding(.bottom, -22)      // the first heading starts as high as on the other pages
            if !mine.isEmpty { Title("Live from your teams"); cards(mine) }
            if !others.isEmpty { Title(mine.isEmpty ? "Live now" : "More live games"); cards(others) }
            if mine.isEmpty, others.isEmpty { VStack(spacing: 6) { Text("Nothing is live right now").font(.headline); Text("Live games show up here by themselves.").small() }.frame(maxWidth: .infinity).padding(.vertical, 50) }
            if !late.isEmpty { Title("Latest from your teams"); cards(late) }
            if !store.real { Text("Sample games. With the club accounts these are real, and only from clubs that want to be seen.").small().padding(.top, 28) }
        }
    }
    private func cards(_ l: [Server.Show]) -> some View { VStack(spacing: 26) { ForEach(l) { card($0) } } }
    private func card(_ x: Server.Show) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Button { play(x) } label: {
                Color.clear.aspectRatio(16 / 9, contentMode: .fit).overlay { shot(x) }.clipShape(.rect(cornerRadius: Brand.r))
                    .overlay(alignment: .topLeading) { if x.live { HStack(spacing: 7) { Circle().fill(Brand.orange).frame(width: 9, height: 9); Text("Live") }.font(.subheadline.weight(.bold)).padding(.horizontal, 12).frame(height: 32).background(.black.opacity(0.75), in: .rect(cornerRadius: Brand.r2)).padding(10) } }
                    .overlay(alignment: .bottomTrailing) { if let s = x.score { Text(s).font(.headline).monospacedDigit().padding(.horizontal, 12).frame(height: 32).background(.black.opacity(0.75), in: .rect(cornerRadius: Brand.r2)).padding(10) } }
            }.buttonStyle(Press()).accessibilityLabel("\(x.live ? "Live, " : "")\(x.title)")
            HStack(spacing: 12) {
                Badge(name: x.club, colour: x.colour, size: 40)
                VStack(alignment: .leading, spacing: 1) { Text(x.title).fontWeight(.semibold); Text(x.live ? x.teamName : "\(x.teamName), \(Date(timeIntervalSince1970: x.at / 1000).formatted(.dateTime.day().month(.abbreviated).locale(Game.uk)))").small() }.lineLimit(1).minimumScaleFactor(0.75)
                Spacer(minLength: 4)
                if !x.mine { Button { follow(x) } label: { Text(x.following ? "Following" : "Follow").font(.subheadline.weight(.bold)).foregroundStyle(x.following ? .white : .black).padding(.horizontal, 14).frame(height: 40).background(x.following ? Brand.card2 : .white, in: .rect(cornerRadius: Brand.r2)) }.buttonStyle(Press()).accessibilityLabel("\(x.following ? "Stop following" : "Follow") \(x.club) \(x.teamName)") }
                if !x.mine { Menu { Button("Report this video", systemImage: "flag") { if store.real { Task { await a.report(x) } } else { sample.removeAll { $0.id == x.id }; store.say("You no longer see it") } } } label: { Image(systemName: "ellipsis").foregroundStyle(Brand.mute).frame(width: 28, height: 44).contentShape(.rect) }.accessibilityLabel("More") }
            }
        }
    }
    @ViewBuilder private func shot(_ x: Server.Show) -> some View {
        if let i = x.img { Pic(name: i) } else if let y = x.yt { AsyncImage(url: URL(string: "https://i.ytimg.com/vi/\(y)/hqdefault.jpg")) { $0.resizable().scaledToFill() } placeholder: { Brand.card2 } } else { Brand.card2 }
    }
    private func play(_ x: Server.Show) {
        if x.id == "real" { open() } else if let y = x.yt, let u = URL(string: "https://youtu.be/" + y) { UIApplication.shared.open(u) } else { store.say("A sample, there is no video behind it") }
    }
    private func follow(_ x: Server.Show) {
        if store.real { Task { await a.follow(x) } } else { withAnimation(.snappy) { for i in sample.indices where sample[i].team == x.team { sample[i].following.toggle() } } }
    }
    private static var samples: [Server.Show] {
        let now = Date.now.timeIntervalSince1970 * 1000
        func s(_ id: String, _ club: String, _ team: String, _ opp: String, _ c: Int, _ img: String, _ a: Int, _ b: Int, live: Bool = true, mine: Bool = false, days: Double = 0) -> Server.Show { .init(id: id, team: club + team, teamName: team, club: club, opp: opp, colour: c, at: now - days * 864e5, home: true, live: live, mine: mine, open: true, following: mine, us: a, them: b, yt: nil, img: img) }
        return [s("s1", "Northvale FC", "U13 Boys", "Westgate Colts", 0, "g2.jpg", 2, 1, mine: true), s("s2", "Fairmont", "Women", "Lakeside", 1, "g3.jpg", 0, 0), s("s3", "Harbour Town", "First team", "Elm Park", 2, "g6.jpg", 1, 3), s("s4", "St. Aldric", "U18", "Northgate", 3, "g1.jpg", 1, 1),
                s("real", "Northvale FC", "U13 Boys", "Riverside Rovers", 0, "last2.webp", 1, 1, live: false, mine: true, days: 12)]
    }
}
