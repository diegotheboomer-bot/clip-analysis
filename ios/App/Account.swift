import AVFoundation
import AuthenticationServices
import SwiftUI

/// Who is signed in, and what goes to and from the accounts server. Without a server address in content.json the app is the demo it always was.
@MainActor @Observable final class Account {
    static let shared = Account()
    var me: Server.Me?
    var busy = false
    var trouble = ""
    var invite = UserDefaults.standard.string(forKey: "invite") { didSet { UserDefaults.standard.set(invite, forKey: "invite") } }      // an invitation that was opened; it stays while somebody looks for the code in their mail
    var sent: [String: Double] = [:]          // how much of a recording is on its way, by match, 0...1
    var feed: [Server.Show] = []
    var teams: [Server.Side] = []             // the public teams somebody follows
    /// Without an account the followed teams are kept on this phone; they move along when somebody signs in.
    private var mine: [String] = Account.read("follows") ?? [] { didSet { Account.write("follows", mine) } }
    /// The sample club: there is no server, or somebody without an account looks around.
    var sample: Bool { base == nil || me == nil && UserDefaults.standard.bool(forKey: "demo") }
    var stop = ""                             // why recordings are not going up
    @ObservationIgnored private weak var store: Store?
    @ObservationIgnored private var box: [Server.Op] = Account.read("box") ?? [] { didSet { Account.write("box", box) } }
    @ObservationIgnored private var sending = false
    @ObservationIgnored private var uploading = false
    @ObservationIgnored private var quiet = false
    @ObservationIgnored private var token: String?

    /// The address of the server comes with the texts from our site, like the ID at Google.
    var base: String? {
        #if DEBUG
        if let t = UserDefaults.standard.string(forKey: "server") { return t }
        #endif
        guard let s = Sample.t.server, s.hasPrefix("https://") else { return nil }
        return s
    }
    private var server: Server? { base.map { Server(base: $0, token: token) } }
    var club: Server.Me.C? { let p = UserDefaults.standard.string(forKey: "clubNow"); let l = me?.clubs ?? []; return l.first { $0.id == p } ?? l.first { $0.admin || $0.teams.contains { !$0.waiting } } ?? l.first }
    /// The teams that still have to let this person in.
    var waiting: [String] { me?.clubs.flatMap { c in c.teams.filter(\.waiting).map { "\($0.name), \(c.name)" } } ?? [] }
    /// May recordings of this club be kept at Hauk?
    var keeps: Bool { store?.real == true && (store?.c.games ?? 0) > 0 }

    // MARK: Signing in and out

    func start(_ s: Store) {
        store = s
        #if DEBUG
        if let t = UserDefaults.standard.string(forKey: "token") { token = t }
        #endif
        token = token ?? Key.read()
        if token != nil, base != nil { me = Account.read("me"); if me != nil { take(Account.read("realClub")) } }
    }
    private func signed(_ ask: @escaping (Server) async throws -> [String: Any]) async {
        guard let s = server, !busy else { return }
        busy = true; trouble = ""; defer { busy = false }
        do {
            guard let t = try await ask(s)["token"] as? String else { throw Server.Trouble.said(0, "") }
            token = t; Key.save(t); try await load()
        } catch is CancellationError { return
        } catch Google.Trouble.offline { trouble = Server.Trouble.offline.words
        } catch let e as Server.Trouble { trouble = e.words
        } catch let e as ASWebAuthenticationSessionError where e.code == .canceledLogin { return
        } catch { trouble = "That did not work. Try again." }
    }
    func google(_ open: @escaping (URL, String) async throws -> URL) async {
        guard let g = YouTube.shared.google else { return }
        await signed { s in
            let state = Google.random(), proof = Google.random()
            guard let code = try g.code(await open(g.page(state: state, proof: proof, scope: "openid email profile", ask: "select_account"), g.scheme), state: state) else { throw CancellationError() }
            return try await s.ask("POST", "/login", ["google": try await g.identity(code: code, proof: proof)])
        }
    }
    /// Sends a code by email. True: it is on its way.
    func code(_ mail: String) async -> Bool {
        guard let s = server, !busy else { return false }
        busy = true; trouble = ""; defer { busy = false }
        do { _ = try await s.ask("POST", "/code", ["email": mail]); return true } catch { trouble = (error as? Server.Trouble)?.words ?? ""; return false }
    }
    func email(_ mail: String, _ code: String) async { await signed { try await $0.ask("POST", "/login", ["email": mail, "code": code]) } }
    func out() async {
        if let s = server { _ = try? await s.ask("POST", "/logout") }
        forget()
    }
    private func forget() {
        token = nil; Key.save(nil); me = nil; feed = []; teams = []; box = []; sent = [:]; stop = ""
        for k in ["me", "realClub", "clubNow"] { UserDefaults.standard.removeObject(forKey: k) }
        leaveClub()
    }
    /// Back to the sample. Which recordings on this phone belong to which match is remembered, so that they are there again after signing in.
    private func leaveClub() {
        guard let store else { return }
        if store.real { note(films: store.c) }
        store.changed = nil; store.real = false; store.demo()
    }
    private func note(films c: Club) {
        var l: [String: [String]] = Account.read("filmsHere") ?? [:]
        for g in c.teams.flatMap(\.games) { l[g.id] = g.films }
        Account.write("filmsHere", l)
    }
    /// Takes the account away for good. The answer says why not, when it cannot go.
    func delete() async -> String? {
        guard let s = server else { return nil }
        do { _ = try await s.ask("DELETE", "/me"); forget(); return nil } catch { return (error as? Server.Trouble)?.words ?? "That did not work. Try again." }
    }

    // MARK: The club, both ways

    /// Shows a club. "quiet" keeps this from being sent back as a change.
    private func take(_ c: Club?) {
        guard let store, let c else { return }
        quiet = true; defer { quiet = false }
        store.changed = { a, b in MainActor.assumeIsolated { Account.shared.note(a, b) } }
        store.real = true; store.c = c; Account.write("realClub", c)
    }
    private func note(_ a: Club, _ b: Club) {
        guard !quiet else { return }
        Account.write("realClub", b)
        let o = Server.changes(a, b); if o.isEmpty { return }
        box += o; Task { await sync() }
    }
    private func load() async throws {
        guard let s = server, token != nil else { return }
        let d = try await s.send("GET", "/me")
        guard box.isEmpty, let m = try? JSONDecoder().decode(Server.Me.self, from: d) else { return }      // changed again in the meantime: that goes first
        me = m; Account.write("me", m)
        show(m)
        for t in mine { do { _ = try await s.ask("PUT", "/teams/\(t)/follow", [:]) } catch Server.Trouble.offline { break } catch {}; mine.removeAll { $0 == t } }
        await watch()
    }
    private func show(_ m: Server.Me) {
        guard let k = club else { if store?.real == true { leaveClub() }; return }
        var c = Server.club(k, me: m, old: store?.real == true && store?.c.id == k.id ? store?.c : nil)
        let here: [String: [String]] = Account.read("filmsHere") ?? [:]
        for t in c.teams.indices { for g in c.teams[t].games.indices where c.teams[t].games[g].films == nil && c.teams[t].games[g].cloud ?? 0 == 0 {
            guard let f = here[c.teams[t].games[g].id]?.filter({ FileManager.default.fileExists(atPath: Air.folder.appending(path: $0).path) }), !f.isEmpty else { continue }
            c.teams[t].games[g].films = f; if c.teams[t].games[g].yt == nil { c.teams[t].games[g].keep = true }
        } }
        take(c)
    }
    /// Sends what is waiting, then looks what is new. Without internet everything waits: nothing typed at the pitch is lost.
    func sync() async {
        if token == nil { await watch() }
        guard !sending, token != nil, let s = server else { return }
        sending = true; defer { sending = false }
        while let o = box.first {
            do { _ = try await s.send(o.how, o.path, o.body) } catch Server.Trouble.offline { return } catch Server.Trouble.signIn { forget(); return } catch {
                if !(o.how == "DELETE" && (error as? Server.Trouble) == .said(404, "match")) { store?.say((error as? Server.Trouble)?.words ?? "") }
            }
            if !box.isEmpty { box.removeFirst() }
        }
        do { try await load() } catch Server.Trouble.signIn { forget() } catch {}
        Task { await upload() }
    }
    func pick(_ id: String) { UserDefaults.standard.set(id, forKey: "clubNow"); if store?.real == true, let c = store?.c { note(films: c) }; if let m = me { show(m) } }

    /// A new club, or the first team of one.
    func make(_ name: String, _ team: String, open: Bool) async {
        guard let s = server, !busy else { return }
        busy = true; trouble = ""; defer { busy = false }
        do {
            var id = me?.clubs.first { $0.admin && $0.teams.isEmpty }?.id
            if id == nil { id = try await s.ask("POST", "/clubs", ["name": name])["id"] as? String }
            guard let id else { return }
            _ = try await s.ask("PUT", "/teams/\(UUID().uuidString)", ["club": id, "name": team, "parents": true, "first": true, "open": open])
            UserDefaults.standard.set(id, forKey: "clubNow"); try await load()
        } catch { trouble = (error as? Server.Trouble)?.words ?? "That did not work. Try again." }
    }

    // MARK: Following

    private var f: String { mine.isEmpty ? "" : "f=" + mine.joined(separator: ",") }
    private func get<T: Decodable>(_ path: String) async throws -> T { guard let s = server else { throw Server.Trouble.offline }; return try JSONDecoder().decode(T.self, from: try await s.send("GET", path)) }
    /// Everything there is to watch. Needs no account.
    func watch() async {
        if sample { if feed.first?.id != "s1" { feed = Server.Show.samples; teams = [] }; return }
        let who = me?.id
        if let l: [Server.Show] = try? await get("/feed?" + f), who == me?.id { feed = l }
        if let l: [Server.Side] = try? await get("/teams?" + f), who == me?.id { teams = l }
    }
    func find(_ t: String) async -> [Server.Side] {
        if sample { var seen = Set<String>(); return feed.map(\.side).filter { "\($0.club) \($0.name)".localizedCaseInsensitiveContains(t) && seen.insert($0.id).inserted } }
        return (try? await get("/teams?q=" + (t.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? "") + (f.isEmpty ? "" : "&" + f))) ?? []
    }
    /// The page of a team with all its games. Nothing: no internet, or the club took it away.
    func page(_ t: Server.Side) async -> Server.Side? {
        if sample { var x = t; x.games = feed.filter { $0.team == t.id }; x.following = x.games?.first?.following ?? t.following; return x }
        return try? await get("/teams/\(t.id)/page?" + f)
    }
    /// Shown at once, sent behind it. When that fails it goes back, and says why.
    func follow(_ t: Server.Side, _ on: Bool) async -> Bool {
        func set(_ v: Bool) {
            for i in feed.indices where feed[i].team == t.id { feed[i].following = v }
            teams.removeAll { $0.id == t.id }; if v { var x = t; x.following = true; x.games = nil; teams.append(x) }
        }
        set(on)
        if sample { return true }
        if token == nil { mine.removeAll { $0 == t.id }; if on { mine.append(t.id) }; return true }
        do { _ = try await server?.ask(on ? "PUT" : "DELETE", "/teams/\(t.id)/follow", on ? [:] : nil); return true } catch { set(!on); store?.say((error as? Server.Trouble)?.words ?? ""); return false }
    }
    func report(_ x: Server.Show) async {
        if sample { feed.removeAll { $0.id == x.id }; store?.say("You no longer see it"); return }
        if token == nil { store?.say("Sign in first, on the page You"); return }
        do { _ = try await server?.ask("POST", "/matches/\(x.id)/report", [:]); feed.removeAll { $0.id == x.id }; store?.say("Thank you. You no longer see it") } catch { store?.say((error as? Server.Trouble)?.words ?? "") }
    }

    // MARK: Invitations

    /// hauk://join/<code> from the link, or the link or code itself, pasted.
    static func code(in t: String) -> String? { t.firstMatch(of: #/[0-9a-f]{20,32}/#).map { String($0.output) } }
    func open(_ u: URL) { if u.scheme == "hauk", let c = Account.code(in: u.absoluteString) { invite = c } }
    struct Invited { let club: String, team: String?, role: String?, parents: Bool }
    func look(_ code: String) async -> Invited? {
        trouble = ""
        do {
            let d = try await server?.ask("GET", "/invites/" + code) ?? [:]
            return Invited(club: d["club"] as? String ?? "", team: d["team"] as? String, role: d["role"] as? String, parents: d["parents"] as? Bool ?? true)
        } catch { trouble = (error as? Server.Trouble)?.words ?? ""; return nil }
    }
    func join(_ code: String, _ role: Role?) async {
        guard let s = server, !busy else { return }
        busy = true; trouble = ""; defer { busy = false }
        do { _ = try await s.ask("POST", "/join", role.map { ["code": code, "role": $0.key] } ?? ["code": code]); invite = nil; try await load() } catch { trouble = (error as? Server.Trouble)?.words ?? "" }
    }
    /// The link for the group chat of a team, or for one new admin or coach.
    func link(team: String?, role: Role? = nil, mail: String = "") async -> URL? {
        guard let s = server, let club = store?.c.id else { return nil }
        await sync(); trouble = ""
        var d: [String: Any] = ["club": club]
        if let team { d["team"] = team }
        if let role { d["role"] = role.key; d["email"] = mail }
        do { return (try await s.ask("POST", "/invites", d)["code"] as? String).flatMap { URL(string: Online.site.absoluteString + "join.html?code=" + $0) } } catch { trouble = (error as? Server.Trouble)?.words ?? ""; return nil }
    }

    // MARK: Recordings

    /// Addresses of the recordings of a match. They work for some hours.
    func films(_ g: Game) async -> [URL]? {
        guard let s = server else { return nil }
        if g.live == true { return (try? await s.ask("GET", "/matches/\(g.id)/air")["url"] as? String).flatMap { URL(string: $0) }.map { [$0] } }
        guard let d = try? await s.send("GET", "/matches/\(g.id)/films") else { return nil }
        struct F: Decodable { let url: URL }
        return (try? JSONDecoder().decode([F].self, from: d))?.map(\.url)
    }
    /// How many watch, and how many have. Who watches is counted with a random number of this phone, no name. The one who films only asks.
    func eyes(_ match: String, watching: Bool) async -> (now: Int, all: Int)? {
        guard let s = server else { return nil }
        if UserDefaults.standard.string(forKey: "eye") == nil { UserDefaults.standard.set(Game.key(), forKey: "eye") }
        guard let d = try? await s.ask(watching ? "POST" : "GET", "/matches/\(match)/seen", watching ? ["who": UserDefaults.standard.string(forKey: "eye") ?? ""] : nil), let n = d["now"] as? Int, let a = d["all"] as? Int else { return nil }
        return (n, a)
    }
    /// One piece of a match that is live at Hauk (OwnLive.swift).
    func air(_ match: String, _ name: String, _ d: Data) async throws { guard let s = server, token != nil else { throw Server.Trouble.signIn }; _ = try await s.send("PUT", "/matches/\(match)/air/\(name)", d, wait: 40) }
    private struct Up: Codable { let id: String; var parts: [Part] = []; struct Part: Codable { let partNumber: Int; let etag: String } }
    /// Sends the recordings that wait, over Wi-Fi, in pieces. It goes on where it was. The copy on the phone goes only when the server has all of it.
    func upload() async {
        guard !uploading, box.isEmpty, let store, store.real, let s = server else { return }
        uploading = true; defer { uploading = false }
        for g in store.c.teams.filter({ $0.mine?.staff == true }).flatMap(\.games) where g.done && g.keep == true {
            let files = (g.films ?? []).map { Air.folder.appending(path: $0) }.filter { FileManager.default.fileExists(atPath: $0.path) }
            for (n, f) in files.enumerated() {
                do { try await send(f, n, of: files.count, g.id) } catch {
                    stop = error as? Server.Trouble == .offline ? "Waits for Wi-Fi" : (error as? Server.Trouble)?.words ?? "Tries again soon"
                    return
                }
            }
            if !files.isEmpty { _ = try? await s.ask("DELETE", "/matches/\(g.id)/air") }        // the better recording is there now, the live pieces can go
            stop = ""; sent[g.id] = nil
            for t in store.c.teams.indices { for i in store.c.teams[t].games.indices where store.c.teams[t].games[i].id == g.id { store.c.teams[t].games[i].films = nil; store.c.teams[t].games[i].keep = nil; store.c.teams[t].games[i].cloud = files.count } }
            for f in files { try? FileManager.default.removeItem(at: f) }
        }
    }
    private func send(_ f: URL, _ n: Int, of all: Int, _ game: String) async throws {
        guard let s = server, let size = try f.resourceValues(forKeys: [.fileSizeKey]).fileSize, size > 0 else { return }
        let piece = 16 << 20, key = "up-" + f.lastPathComponent, long = (try? await AVURLAsset(url: f).load(.duration).seconds) ?? 0
        let d = try await s.ask("POST", "/matches/\(game)/film/new", ["size": size, "n": n, "seconds": long.isFinite ? Int(long) : 0])
        guard d["ready"] as? Bool != true, let id = d["id"] as? String else { return }
        var up: Up = Account.read(key) ?? Up(id: id); if up.id != id { up = Up(id: id) }
        let h = try FileHandle(forReadingFrom: f); defer { try? h.close() }
        while up.parts.count * piece < size {
            try h.seek(toOffset: UInt64(up.parts.count * piece))
            guard let b = try h.read(upToCount: piece), let r = try JSONSerialization.jsonObject(with: try await s.send("PUT", "/matches/\(game)/film/\(id)/\(up.parts.count + 1)", b, wifi: true)) as? [String: Any], let e = r["etag"] as? String else { throw Server.Trouble.offline }
            up.parts.append(.init(partNumber: up.parts.count + 1, etag: e)); Account.write(key, up); stop = ""
            sent[game] = (Double(n) + min(1, Double(up.parts.count * piece) / Double(size))) / Double(all)
        }
        do { _ = try await s.send("POST", "/matches/\(game)/film/\(id)/done", try JSONEncoder().encode(["parts": up.parts])) } catch Server.Trouble.said(410, let w) { UserDefaults.standard.removeObject(forKey: key); throw Server.Trouble.said(410, w) }
        UserDefaults.standard.removeObject(forKey: key)
    }

    private static func read<T: Decodable>(_ k: String) -> T? { UserDefaults.standard.data(forKey: k).flatMap { try? JSONDecoder().decode(T.self, from: $0) } }
    private static func write<T: Encodable>(_ k: String, _ v: T) { UserDefaults.standard.set(try? JSONEncoder().encode(v), forKey: k) }
    private enum Key {
        static let q: [CFString: Any] = [kSecClass: kSecClassGenericPassword, kSecAttrService: "hauk", kSecAttrAccount: "me"]
        static func save(_ s: String?) { SecItemDelete(q as CFDictionary); if let s { SecItemAdd(q.merging([kSecValueData: Data(s.utf8), kSecAttrAccessible: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly]) { $1 } as CFDictionary, nil) } }
        static func read() -> String? { var o: CFTypeRef?; return SecItemCopyMatching(q.merging([kSecReturnData: true]) { $1 } as CFDictionary, &o) == errSecSuccess ? (o as? Data).flatMap { String(data: $0, encoding: .utf8) } : nil }
    }
}
