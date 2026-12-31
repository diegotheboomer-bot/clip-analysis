import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/// Talks to the accounts server (pitchcam/cloud/club/worker.js). The app always works with its own copy of the club; what changed there is sent as small orders.
struct Server {
    struct Op: Codable, Equatable { let how, path: String; var body: Data? }
    enum Trouble: Error, Equatable { case offline, signIn, said(Int, String)
        var words: String {
            switch self {
            case .offline: "No answer. Check the internet and try again."
            case .signIn: "Sign in again."
            case .said(_, "wrong code"): "That code is not right, or it is too old."
            case .said(_, "bad email"): "That is not an email address."
            case .said(_, "too often"): "Too many tries. Wait an hour, or sign in with Google."
            case .said(_, "invite"): "This invitation does not work any more. Ask for a new one."
            case .said(_, "other email"): "This invitation is for another email address. Sign in with that one."
            case .said(_, "no parents"): "This team is for players only."
            case .said(_, "no games left"): "All games of the plan are used this month."
            case .said(_, "last admin"): "You are the only admin. Make somebody else admin first."
            case .said(_, "end the plan first"): "The club still has a plan. End it on the website first."
            case .said(501, _): "This way to sign in is not ready yet."
            case .said(403, _): "You may not change that."
            default: "That did not work. Try again."
            }
        }
    }
    struct Me: Codable { let id, name, email: String; let clubs: [C]
        struct C: Codable { let id, name: String; let colour: Int; let admin: Bool; let teams: [T]; var plan: String?; var games, used: Int?; var admins: [P]? }
        struct T: Codable { let id, name, role, no: String; let waiting: Bool; var matches: [M]?; var squad: [S]?; var parents, first, open: Bool?; var people, asks: [P]? }
        struct P: Codable { let id, name: String; var email, role, no: String? }
        struct S: Codable { let id, no, name, pos: String }
        struct M: Codable { let id, opp, comp: String; let at: Double; let home, done, live: Bool; let films: Int; var us, them: Int?; var yt: String?; var open, air: Bool?; var link: String?; var views: Int? }
    }

    /// The page of a team, like a channel: everybody finds it when the club shows its games to everybody.
    struct Side: Codable, Identifiable, Equatable { let id, name, club: String; let colour: Int; var following: Bool; var mine: Bool?; var games: [Show]? }
    /// Something to watch: a match of a team one belongs to or follows, or of a club that shows its games to everybody.
    struct Show: Codable, Identifiable, Equatable { let id, team, teamName, club, opp: String; let colour: Int; let at: Double; let home, live, mine, open: Bool; var following: Bool; var us, them: Int?; var yt: String?; var img: String?; var films: Int?; var air: Bool?; var views, now: Int?       // now: how many watch it live; air: the live picture is at Hauk itself
        var side: Side { Side(id: team, name: teamName, club: club, colour: colour, following: following, mine: mine) }
        var title: String { home ? "\(club) – \(opp)" : "\(opp) – \(club)" }
        var score: String? { if let us, let them { home ? "\(us)–\(them)" : "\(them)–\(us)" } else { nil } }
    }

    let base: String
    var token: String?

    func send(_ how: String, _ path: String, _ body: Data? = nil, wifi: Bool = false, wait: Double = 20) async throws -> Data {
        guard let u = URL(string: base + path) else { throw Trouble.offline }
        var q = URLRequest(url: u, timeoutInterval: wifi ? 120 : wait); q.httpMethod = how; q.httpBody = body
        if let token { q.setValue("Bearer " + token, forHTTPHeaderField: "Authorization") }
        #if !canImport(FoundationNetworking)
        q.allowsExpensiveNetworkAccess = !wifi
        #endif
        guard let (d, r) = try? await URLSession.shared.data(for: q), let s = (r as? HTTPURLResponse)?.statusCode else { throw Trouble.offline }
        if (200..<300).contains(s) { return d }
        let why = ((try? JSONSerialization.jsonObject(with: d)) as? [String: Any])?["error"] as? String
        if s == 401, why == "sign in" { throw Trouble.signIn }
        if s >= 500, s != 501, why != "email" { throw Trouble.offline }       // our server is not well: try again later, lose nothing
        throw Trouble.said(s, why ?? "error")
    }
    func ask(_ how: String, _ path: String, _ body: [String: Any]? = nil) async throws -> [String: Any] {
        let d = try await send(how, path, body.map { try JSONSerialization.data(withJSONObject: $0) })
        return (try? JSONSerialization.jsonObject(with: d)) as? [String: Any] ?? [:]
    }

    // MARK: From the server to the app

    /// One club as the app shows it. What only this phone knows (recordings that are not sent yet) comes from the old copy.
    static func club(_ c: Me.C, me: Me, old: Club?) -> Club {
        let was = Dictionary((old?.teams.flatMap(\.games) ?? []).map { ($0.id, $0) }, uniquingKeysWith: { a, _ in a })
        func person(_ p: Me.P, _ r: String?) -> Person { Person(id: p.id, name: p.name, role: Role(key: r ?? "") ?? .player, no: p.no ?? "", me: p.id == me.id, mail: p.email) }
        let bosses = (c.admins ?? []).map { person($0, "admin") }
        var o = Club(name: c.name, colour: c.colour, me: me.name, teams: [], games: c.games ?? 0)
        o.id = c.id; o.boss = c.admin; o.used = c.used ?? 0; o.plan = c.plan
        o.teams = c.teams.filter { !$0.waiting }.map { t in
            var x = Team(id: t.id, name: t.name)
            x.squad = (t.squad ?? []).map { Shirt(id: $0.id, no: $0.no, name: $0.name, pos: $0.pos) }.sorted { (Int($0.no) ?? 999) < (Int($1.no) ?? 999) }
            x.people = bosses + (t.people ?? []).map { person($0, $0.role) }.filter { p in !bosses.contains { $0.id == p.id } }
            x.asks = (t.asks ?? []).map { person($0, $0.role) }
            x.parents = t.parents ?? true; x.first = t.first ?? true; x.open = t.open; x.mine = Role(key: t.role); x.no = t.no
            x.games = (t.matches ?? []).map { m in
                var g = Game(id: m.id, opp: m.opp, at: Date(timeIntervalSince1970: m.at / 1000), home: m.home, comp: m.comp, us: m.us, them: m.them, done: m.done)
                g.yt = m.yt; g.live = m.live; g.open = m.open; g.cloud = m.films; g.air = m.air; g.link = m.link; g.views = m.views; g.films = was[m.id]?.films; g.keep = was[m.id]?.keep
                return g
            }
            return x
        }
        o.cur = o.teams.contains { $0.id == old?.cur } ? old!.cur : o.teams.first?.id ?? ""
        return o
    }

    // MARK: From the app to the server

    private static func body(_ t: Team, _ club: String) -> NSDictionary { ["club": club, "name": t.name, "parents": t.parents, "first": t.first, "open": t.open ?? false] }
    private static func body(_ s: Shirt) -> NSDictionary { ["no": s.no, "name": s.name, "pos": s.pos] }
    private static func body(_ g: Game, _ team: String) -> NSDictionary {
        ["team": team, "opp": g.opp, "at": Int((g.at.timeIntervalSince1970 * 1000).rounded()), "home": g.home, "comp": g.comp, "us": g.us as Any? ?? NSNull(), "them": g.them as Any? ?? NSNull(), "done": g.done, "yt": g.yt as Any? ?? NSNull(), "live": g.live ?? false, "open": g.open ?? true, "link": g.link as Any? ?? NSNull()]
    }
    /// What has to be sent after a change. First what is new, in the order the server needs it, then what went away.
    static func changes(_ a: Club, _ b: Club) -> [Op] {
        guard let club = b.id, a.id == club else { return [] }
        var put: [Op] = [], gone: [Op] = []
        func op(_ how: String, _ path: String, _ d: NSDictionary? = nil) -> Op { Op(how: how, path: path, body: d.flatMap { try? JSONSerialization.data(withJSONObject: $0, options: .sortedKeys) }) }
        if a.name != b.name || a.colour != b.colour { put.append(op("PATCH", "/clubs/\(club)", ["name": b.name, "colour": b.colour])) }
        if a.me != b.me { put.append(op("PATCH", "/me", ["name": b.me])) }
        for t in b.teams {
            let o = a.teams.first { $0.id == t.id }, was = o ?? Team(id: t.id, name: "")
            if o.map({ body($0, club) != body(t, club) }) ?? true { put.append(op("PUT", "/teams/\(t.id)", body(t, club))) }
            for s in t.squad where was.squad.first(where: { $0.id == s.id }).map({ body($0) != body(s) }) ?? true { put.append(op("PUT", "/teams/\(t.id)/squad/\(s.id)", body(s))) }
            for g in t.games where was.games.first(where: { $0.id == g.id }).map({ body($0, t.id) != body(g, t.id) }) ?? true { put.append(op("PUT", "/matches/\(g.id)", body(g, t.id))) }
            for p in t.people where p.role != .admin {
                if let q = was.people.first(where: { $0.id == p.id }) { if q.role != p.role || q.no != p.no { put.append(op("PATCH", "/teams/\(t.id)/people/\(p.id)", ["role": p.role.key, "no": p.no])) } }
                else if was.asks.contains(where: { $0.id == p.id }) { put.append(op("PATCH", "/teams/\(t.id)/people/\(p.id)", ["role": p.role.key, "no": p.no])) }
            }
            for p in was.asks + was.people where p.role != .admin && !t.asks.contains(where: { $0.id == p.id }) && !t.people.contains(where: { $0.id == p.id }) { gone.append(op("DELETE", "/teams/\(t.id)/people/\(p.id)")) }
            for s in was.squad where !t.squad.contains(where: { $0.id == s.id }) { gone.append(op("DELETE", "/teams/\(t.id)/squad/\(s.id)")) }
            for g in was.games where !b.teams.contains(where: { $0.games.contains { $0.id == g.id } }) { gone.append(op("DELETE", "/matches/\(g.id)")) }
        }
        for t in a.teams where !b.teams.contains(where: { $0.id == t.id }) { gone.append(op("DELETE", "/teams/\(t.id)")) }
        func bosses(_ c: Club) -> Set<String> { Set(c.teams.flatMap(\.people).filter { $0.role == .admin }.map(\.id)) }
        if !b.teams.isEmpty { for p in bosses(a).subtracting(bosses(b)).sorted() { gone.append(op("DELETE", "/clubs/\(club)/admins/\(p)")) } }
        return put + gone
    }
}
