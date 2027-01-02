import SwiftUI

/// The real match of 11 December: what the tracking found. Names, date and score are samples.
struct MatchData {
    struct Player { let no: String; let km, top: Double; let minutes: Int; let heat: [Int]; let views: [Double] }
    struct Moment: Identifiable { let id: Int; let t: Double; let shot, us: Bool; let player: String?; let speed: Int; let img: String }
    struct Part { let a, b: Double; let video, data: URL }
    struct Stretch { let a, b: Int; let id: String }

    var fps = 30.0, parts: [Part] = [], slots: [String] = [], who: [[Stretch]] = [], players: [Player] = [], moments: [Moment] = []
    /// Who has the ball: one team or nobody, never both. "spells" is exact. "hills" is the whole match, smoothed: above 0 we had it more, below 0 they did, 0 is disputed.
    enum Owner { case us, them, nobody }
    var hills: [Double] = [], pause = 0.0, spells: [(a: Double, b: Double, us: Bool)] = [], share = 0.5, count: [String: Int] = [:], shape: [CGPoint] = [], them = Color.gray
    var step = 15.0, cols = 14
    var length: Double { parts.last?.b ?? 1 }

    static var shared = MatchData()

    init() {
        func read(_ n: String) -> [String: Any] {
            guard let u = Online.file(n + ".json"), let d = try? Data(contentsOf: u) else { return [:] }
            return (try? JSONSerialization.jsonObject(with: d)) as? [String: Any] ?? [:]
        }
        func num(_ x: Any?) -> Double { (x as? NSNumber)?.doubleValue ?? 0 }
        let d = read("match11"), p = read("phone")
        fps = num(d["fps"])
        let halves = d["halves"] as? [[Int]] ?? [], starts = d["starts"] as? [String: [Int]] ?? [:]
        for (h, r) in halves.enumerated() {
            let s = starts["h\(h + 1)"] ?? []
            for (k, x) in s.enumerated() {
                let n = String(format: "%03d", k), end = k + 1 < s.count ? r[0] + s[k + 1] : r[1]
                parts.append(Part(a: Double(r[0] + x) / fps, b: Double(end) / fps, video: Brand.videos.appending(path: "v\(h + 1)/follow_\(n).mp4"), data: Brand.videos.appending(path: "c/h\(h + 1)_\(n).json")))
            }
        }
        slots = d["slots"] as? [String] ?? []
        for row in d["who"] as? [[Any]] ?? [] {
            who.append(stride(from: 0, to: row.count - 2, by: 3).map { Stretch(a: Int(num(row[$0])), b: Int(num(row[$0 + 1])), id: row[$0 + 2] as? String ?? "") })
        }
        let heat = d["heat"] as? [String: String] ?? [:], views = d["views"] as? [String: [Int]] ?? [:]
        for (id, v) in d["players"] as? [String: [String: Any]] ?? [:] where id.hasPrefix("A") {
            let c = Array(heat[id] ?? ""), runs = v["runs"] as? [[Any]] ?? []
            let cells = stride(from: 0, to: c.count - 1, by: 2).map { Int(String(c[$0...$0 + 1]), radix: 36) ?? 0 }
            players.append(Player(no: String(id.dropFirst()), km: num(v["m"]) / 1000, top: runs.map { num($0.last) }.max() ?? 0, minutes: Int((num(v["sec"]) / 60).rounded()), heat: cells, views: (views[id] ?? []).map { Double($0) / fps }))
        }
        players.sort { Int($0.no) ?? 0 < Int($1.no) ?? 0 }
        for (i, m) in (p["moments"] as? [[String: Any]] ?? []).enumerated() {
            moments.append(Moment(id: i, t: num(m["t"]), shot: m["k"] as? String == "shot", us: m["us"] as? Bool ?? true, player: m["p"] as? String, speed: Int(num(m["v"])), img: m["img"] as? String ?? ""))
        }
        if let s = p["step"] { step = num(s) }
        if let c = p["cols"] { cols = Int(num(c)) }
        let raw = d["spells"] as? [Any] ?? [], n = 240, l = length / Double(n)
        spells = stride(from: 0, to: raw.count - 2, by: 3).map { (num(raw[$0]) / fps, num(raw[$0 + 1]) / fps, raw[$0 + 2] as? String == "A") }
        var raws = [Double](repeating: 0, count: n)
        for s in spells { for k in 0..<n where Double(k + 1) * l > s.a && Double(k) * l < s.b { raws[k] += (s.us ? 1 : -1) * max(0, min(s.b, Double(k + 1) * l) - max(s.a, Double(k) * l)) / l } }
        let soft = 22 / l, far = Int(3 * soft) + 1, bell = (-far...far).map { exp(-Double($0 * $0) / (2 * soft * soft)) }
        let net = (0..<n).map { k in (-far...far).reduce(0.0) { $0 + (raws.indices.contains(k + $1) ? raws[k + $1] * bell[$1 + far] : 0) } }, most = max(0.001, net.map(abs).max() ?? 1)
        hills = net.map { v in let x = max(0, abs(v) / most - 0.05) / 0.95; return (v < 0 ? -1 : 1) * pow(x, 0.8) }
        pause = halves.count > 1 ? num(halves[1][0]) / fps : 0
        let s = d["share"] as? [String: Any] ?? [:]
        share = num(s["A"]) / max(1, num(s["A"]) + num(s["B"]))
        for e in d["events"] as? [[Any]] ?? [] where e.count > 2 { count[(e[1] as? String ?? "") + String((e[2] as? String ?? " ").prefix(1)), default: 0] += 1 }
        let a1 = (d["shape"] as? [String: Any])?["A1"] as? [String: Any]
        shape = (a1?["pos"] as? [[Any]] ?? []).map { CGPoint(x: 53.5 + num($0[0]), y: 36 + num($0[1])) }
        them = MatchData.shirt((d["kit"] as? [String: String])?["B"] ?? "#808080")
    }

    /// The other team in its own measured shirt colour, lighter for the dark page; grey when it would look like our white or orange.
    static func shirt(_ hex: String) -> Color {
        let v = Int(hex.dropFirst(), radix: 16) ?? 0
        var h: CGFloat = 0, s: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
        UIColor(red: CGFloat(v >> 16 & 255) / 255, green: CGFloat(v >> 8 & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: 1).getHue(&h, saturation: &s, brightness: &b, alpha: &a)
        let grey = Color(white: 0.6), off = abs((h * 360 - 17 + 540).truncatingRemainder(dividingBy: 360) - 180)
        return s < 0.3 || off < 22 ? grey : Color(hue: h, saturation: 0.7, brightness: 0.86)
    }

    func owner(at t: Double) -> Owner { spells.last { $0.a <= t && t <= $0.b }.map { $0.us ? .us : .them } ?? .nobody }
    func part(at t: Double) -> Int { max(0, parts.lastIndex { t >= $0.a } ?? 0) }

    /// One small preview picture from the strip.
    @MainActor func preview(_ t: Double) -> Image {
        guard let c = Pic.load("strip.webp").cgImage else { return Image(systemName: "photo") }
        let k = Int((min(max(0, t), length) / step).rounded()), w = c.width / cols, h = w * 9 / 16
        guard let x = c.cropping(to: CGRect(x: k % cols * w, y: k / cols * h, width: w, height: h)) else { return Image(systemName: "photo") }
        return Image(decorative: x, scale: 1)
    }
}

/// The texts on the pages, from content.json.
struct Texts: Decodable {
    let opp, score, day, news, foot: String
    var google: String?       // the public ID of this app at Google, for Connect YouTube
    var server: String?       // the address of the accounts server; empty: everybody sees the sample club
    var email: Bool?         // false: no codes by email yet, that needs our own web address. Only Google then
    static func load() -> Texts {
        func read(_ u: URL?) -> Texts? { u.flatMap { try? Data(contentsOf: $0) }.flatMap { try? JSONDecoder().decode(Texts.self, from: $0) } }
        return read(Online.file("content.json")) ?? read(Bundle.main.url(forResource: "content", withExtension: "json")) ?? Texts(opp: "", score: "", day: "", news: "", foot: "")
    }
}
enum Sample {
    static var t = Texts.load()
    static var opp: String { t.opp }
    static var score: String { t.score }
    static var day: String { t.day }
}

/// What the app remembers on this phone.
@Observable final class Store {
    struct Named: Codable { let slot, a, b: Int; let id: String }
    struct Saved: Codable {
        var names = ["GK": "Theo Brandt", "12": "Adam Kerr", "20": "Kai Jensen", "28": "Luis Ramos", "35": "Rohan Nair", "36": "Finn Becker", "37": "Ben Clarke", "40": "Daniel Osei", "43": "Mateo Cruz", "65": "Eli Novak", "82": "Nils Lindqvist", "84": "Jonas Weber"]
        var named: [Named] = [], at = 0.0, close = true
    }
    var s = Saved() { didSet { if let d = try? JSONEncoder().encode(s) { UserDefaults.standard.set(d, forKey: "saved") } } }
    /// The club with its teams. Kept apart, so that names already typed in stay when this grows.
    var c = Club.sample(Saved().names) { didSet { if let changed { changed(oldValue, c) } else { keep() } } }
    @ObservationIgnored var changed: ((Club, Club) -> Void)?      // with a real account the server keeps the club
    var real = false
    private func keep() { if let d = try? JSONEncoder().encode(c) { UserDefaults.standard.set(d, forKey: "club") } }
    func demo() { if let d = UserDefaults.standard.data(forKey: "club"), let x = try? JSONDecoder().decode(Club.self, from: d), !x.teams.isEmpty { c = x } else { c = Club.sample(s.names) }; c.keepUp() }
    /// May this person change things: in the whole club, or in the team on the screen? The server checks it again.
    var boss: Bool { !real || c.boss == true }
    var runs: Bool { boss || team.mine?.staff == true }
    var watches: Bool { real && c.boss != true && !c.teams.contains { $0.mine?.staff == true } }
    var goingLive: String?
    var liveGame: Game? { c.teams.flatMap(\.games).first { $0.id == goingLive } }
    /// The match that was live moves to the results, with its score and its video.
    func endLive(_ m: Air.Match, video: String?) {
        let films = m.films
        for t in c.teams.indices {
            for g in c.teams[t].games.indices where c.teams[t].games[g].id == m.game {
                c.teams[t].games[g].done = true; c.teams[t].games[g].at = m.turns.first ?? .now; c.teams[t].games[g].yt = video; c.teams[t].games[g].films = films.isEmpty ? nil : films; c.teams[t].games[g].keep = m.keep == true && !films.isEmpty ? true : nil; c.teams[t].games[g].live = nil; if m.site == true { c.teams[t].games[g].cloud = 1 }; c.cur = c.teams[t].id
                if !m.turns.isEmpty || !m.goals.isEmpty { c.teams[t].games[g].us = m.count(true); c.teams[t].games[g].them = m.count(false) }
            }
            if m.game == nil, video != nil || !films.isEmpty, c.teams[t].name == m.team, video == nil || !c.teams[t].games.contains(where: { $0.yt == video }) { c.teams[t].games.append(Game(opp: "Training", at: .now, comp: "Friendly", done: true, yt: video, films: films.isEmpty ? nil : films, keep: m.keep == true && !films.isEmpty ? true : nil, open: false)); c.cur = c.teams[t].id }
        }
    }
    /// People can watch now: everybody in the team sees it, with the score. For our own live the match has to be at the server before the first picture.
    @MainActor func nowLive() {
        let a = Air.shared
        let y = a.onYouTube ? a.m.show?.id : nil
        guard y != nil && a.step == .on || a.m.site == true && [.ready, .starting, .on].contains(a.step) else { return }
        if a.m.game == nil { let g = Game(opp: "Training", at: .now, comp: "Friendly", open: false); guard let t = c.teams.firstIndex(where: { $0.name == a.m.team }) else { return }; c.teams[t].games.append(g); a.m.game = g.id }
        for t in c.teams.indices { for g in c.teams[t].games.indices where c.teams[t].games[g].id == a.m.game {
            var x = c.teams[t].games[g]; if x.live != true, let w = a.m.who { x.show(w) }; if let y { x.yt = y }; x.live = true; if a.m.site == true { x.air = true }
            if !a.m.them.isEmpty { x.us = a.m.count(true); x.them = a.m.count(false) }
            if x != c.teams[t].games[g] { c.teams[t].games[g] = x }
        } }
    }
    /// It did not start after all.
    @MainActor func notLive() { let id = Air.shared.m.game; for t in c.teams.indices { for g in c.teams[t].games.indices where c.teams[t].games[g].id == id && c.teams[t].games[g].live == true { c.teams[t].games[g].live = nil; c.teams[t].games[g].air = nil } } }
    /// Straight to the camera. What is ticked there stays as it was the last time.
    @MainActor func film(_ g: Game?, _ who: Who? = nil) {
        let t = c.teams.first { t in t.games.contains { $0.id == g?.id } } ?? team
        let d = UserDefaults.standard
        Air.shared.m = Air.Match(game: g?.id, team: t.name, us: c.name, them: g?.opp ?? "", home: g?.home ?? true, half: d.object(forKey: "liveHalf") as? Int ?? 30, tube: d.object(forKey: "toYouTube") as? Bool ?? true, keep: Account.shared.keeps && d.object(forKey: "toHauk") as? Bool ?? true, paint: c.colour)
        Air.shared.m.who = who ?? g?.who ?? Who.last(t)
        live = true
    }
    var toast = ""
    var sheet = false
    var live = false
    var fresh = 0
    var off = false
    var upload = "On the club page"
    @ObservationIgnored private var n = 0
    init() { if let d = UserDefaults.standard.data(forKey: "saved"), let x = try? JSONDecoder().decode(Saved.self, from: d) { s = x }; if let d = UserDefaults.standard.data(forKey: "club"), let x = try? JSONDecoder().decode(Club.self, from: d), !x.teams.isEmpty { c = x } else { c = Club.sample(s.names) }; c.keepUp() }
    func say(_ t: String) { n += 1; let my = n; toast = t; Task { @MainActor in try? await Task.sleep(for: .seconds(2)); if my == self.n { self.toast = "" } } }
}
