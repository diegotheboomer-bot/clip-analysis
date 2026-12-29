import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
#if canImport(CryptoKit)
import CryptoKit
#endif

/// Talks to Google and YouTube for the app: signs in on Google's own page, then asks which channel it is and whether it may go live.
/// An iPhone app has no secret at Google: the ID is public, and every sign-in proves itself with a fresh one-time code (PKCE).
struct Google {
    struct Channel: Codable, Equatable { let id, name: String; let pic: URL? }
    struct Pass { let access: String; let refresh: String? }
    /// What went wrong, in words for the person.
    enum Trouble: Error, Equatable { case again, noTick, noChannel, offline, other(String)
        var words: String {
            switch self {
            case .again: "YouTube wants you to connect again."
            case .noTick: "Tick the box for YouTube on Google’s page, then it works."
            case .noChannel: "This Google account has no YouTube channel yet. Make one on youtube.com, then connect again."
            case .offline: "No answer from YouTube. Check the internet and try again."
            case .other("liveStreamingNotEnabled"): "Live is not switched on for this channel yet. Do that once on YouTube, it can take 24 hours."
            case .other("quotaExceeded"): "YouTube’s free daily limit for our app is used up. It starts again tomorrow."
            case .other("userRequestsExceedRateLimit"), .other("rateLimitExceeded"): "Too many live videos in a short time. Wait a few minutes and try again."
            case .other(let s): "YouTube says: \(s)"
            }
        }
    }

    static let scope = "https://www.googleapis.com/auth/youtube"
    let id: String
    var test: String?         // only for our own checks: the address of a stand-in for Google
    private var auth: String { test.map { $0 + "/auth" } ?? "https://accounts.google.com/o/oauth2/v2/auth" }
    private var token: String { test.map { $0 + "/token" } ?? "https://oauth2.googleapis.com/token" }
    private var gone: String { test.map { $0 + "/revoke" } ?? "https://oauth2.googleapis.com/revoke" }
    private var api: String { test.map { $0 + "/yt" } ?? "https://www.googleapis.com/youtube/v3" }

    /// Google's address for this app, backwards: 123-abc.apps.googleusercontent.com becomes com.googleusercontent.apps.123-abc
    var scheme: String { id.split(separator: ".").reversed().joined(separator: ".") }
    var back: String { scheme + ":/oauth2redirect" }

    static func random() -> String { (0..<64).map { _ in String("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789".randomElement()!) }.joined() }
    static func fingerprint(_ s: String) -> String {
        #if canImport(CryptoKit)
        Data(SHA256.hash(data: Data(s.utf8))).base64EncodedString().replacingOccurrences(of: "+", with: "-").replacingOccurrences(of: "/", with: "_").replacingOccurrences(of: "=", with: "")
        #else
        s
        #endif
    }

    func page(state: String, proof: String, scope: String = Google.scope, ask: String = "select_account consent") -> URL {
        var u = URLComponents(string: auth)!
        u.queryItems = ["client_id": id, "redirect_uri": back, "response_type": "code", "scope": scope, "state": state, "code_challenge": Google.fingerprint(proof), "code_challenge_method": "S256", "prompt": ask].sorted { $0.key < $1.key }.map { URLQueryItem(name: $0.key, value: $0.value) }
        return u.url!
    }
    /// Google comes back to the app with a one-time code. Nil: the person said no.
    func code(_ u: URL, state: String) throws -> String? {
        let q = URLComponents(url: u, resolvingAgainstBaseURL: false)?.queryItems ?? []
        func v(_ n: String) -> String? { q.first { $0.name == n }?.value }
        guard v("state") == state else { throw Trouble.other("this sign-in does not belong to this phone") }
        if v("error") == "access_denied" { return nil }
        guard let c = v("code") else { throw Trouble.other(v("error") ?? "no answer") }
        return c
    }
    func pass(code: String, proof: String) async throws -> Pass {
        let d = try await form(token, ["client_id": id, "code": code, "code_verifier": proof, "grant_type": "authorization_code", "redirect_uri": back])
        guard ((d["scope"] as? String) ?? "").split(separator: " ").contains(Substring(Google.scope)) else { throw Trouble.noTick }
        guard let a = d["access_token"] as? String, let r = d["refresh_token"] as? String else { throw Trouble.other("no permission given") }
        return Pass(access: a, refresh: r)
    }
    /// Only who somebody is, for signing in to the club. This gives no way into their Google account.
    func identity(code: String, proof: String) async throws -> String {
        let d = try await form(token, ["client_id": id, "code": code, "code_verifier": proof, "grant_type": "authorization_code", "redirect_uri": back])
        guard let t = d["id_token"] as? String else { throw Trouble.other("no answer") }
        return t
    }
    func pass(refresh: String) async throws -> Pass {
        let d = try await form(token, ["client_id": id, "refresh_token": refresh, "grant_type": "refresh_token"])
        guard let a = d["access_token"] as? String else { throw Trouble.other("no permission given") }
        return Pass(access: a, refresh: nil)
    }
    func forget(_ t: String) async { _ = try? await form(gone, ["token": t]) }

    func channel(_ p: Pass) async throws -> Channel {
        let d = try await ask("channels", ["part": "snippet", "mine": "true"], p)
        guard let c = (d["items"] as? [[String: Any]])?.first, let i = c["id"] as? String, let s = c["snippet"] as? [String: Any] else { throw Trouble.noChannel }
        let t = s["thumbnails"] as? [String: [String: Any]]
        return Channel(id: i, name: s["title"] as? String ?? "Your channel", pic: ((t?["medium"] ?? t?["default"])?["url"] as? String).flatMap(URL.init))
    }
    /// May this channel go live? YouTube wants that switched on once, and takes up to a day for it.
    func mayGoLive(_ p: Pass) async throws -> Bool {
        do { _ = try await ask("liveBroadcasts", ["part": "id", "mine": "true", "maxResults": "1"], p); return true } catch Trouble.other("liveStreamingNotEnabled") { return false }
    }

    // Going live. Each step asks YouTube directly, there is no server of ours in between.
    struct Show: Codable, Equatable { let id, to, key: String }
    /// Makes the live video on the channel. It opens by itself when the picture arrives, and never closes by itself: YouTube would end the match after a minute without internet.
    /// "door" is the way in for this one phone, so two teams can film at the same time.
    func open(_ title: String, about: String, all: Bool, door: String, _ p: Pass) async throws -> Show {
        let list = try await ask("liveStreams", ["part": "id,snippet,cdn", "mine": "true", "maxResults": "50"], p)
        func named(_ d: [String: Any]) -> Bool { (d["snippet"] as? [String: Any])?["title"] as? String == door }
        var way = (list["items"] as? [[String: Any]])?.first(where: named)
        if way == nil { way = try await ask("liveStreams", ["part": "id,snippet,cdn,contentDetails"], p, "POST", ["snippet": ["title": door], "cdn": ["ingestionType": "rtmp", "frameRate": "variable", "resolution": "variable"], "contentDetails": ["isReusable": true]]) }
        guard let w = way?["id"] as? String, let i = (way?["cdn"] as? [String: Any])?["ingestionInfo"] as? [String: Any], let key = i["streamName"] as? String else { throw Trouble.other("no way in for the video") }
        let b = try await ask("liveBroadcasts", ["part": "id,snippet,status,contentDetails"], p, "POST", [
            "snippet": ["title": String(title.filter { $0 != "<" && $0 != ">" }.prefix(100)), "description": about, "scheduledStartTime": ISO8601DateFormatter().string(from: .now + 30)],
            "status": ["privacyStatus": all ? "public" : "unlisted", "selfDeclaredMadeForKids": false],
            "contentDetails": ["enableAutoStart": true, "enableAutoStop": false, "latencyPreference": "low", "monitorStream": ["enableMonitorStream": false]]])
        guard let id = b["id"] as? String else { throw Trouble.other("no live video") }
        do { _ = try await ask("liveBroadcasts/bind", ["id": id, "streamId": w, "part": "id"], p, "POST") } catch { _ = try? await ask("liveBroadcasts", ["id": id], p, "DELETE"); throw error }
        return Show(id: id, to: i["rtmpsIngestionAddress"] as? String ?? "rtmps://a.rtmps.youtube.com/live2", key: key)
    }
    /// How the live video is doing: "ready", "live", "complete", or nothing when it is gone. And when it really began.
    func look(_ id: String, _ p: Pass) async throws -> (how: String, began: Date?) {
        let b = (try await ask("liveBroadcasts", ["id": id, "part": "status,snippet"], p)["items"] as? [[String: Any]])?.first
        return ((b?["status"] as? [String: Any])?["lifeCycleStatus"] as? String ?? "", ((b?["snippet"] as? [String: Any])?["actualStartTime"] as? String).flatMap { t in ISO8601DateFormatter().date(from: t.replacingOccurrences(of: #"\.\d+"#, with: "", options: .regularExpression)) })
    }
    func push(_ id: String, _ p: Pass) async throws { _ = try await ask("liveBroadcasts/transition", ["id": id, "broadcastStatus": "live", "part": "id"], p, "POST") }
    func watching(_ id: String, _ p: Pass) async throws -> Int? {
        let v = (try await ask("videos", ["id": id, "part": "liveStreamingDetails"], p)["items"] as? [[String: Any]])?.first
        return ((v?["liveStreamingDetails"] as? [String: Any])?["concurrentViewers"] as? String).flatMap { Int($0) }
    }
    /// Closes the live video. True: there is a video to watch. When it never went live, the empty page is taken away again.
    func close(_ id: String, _ p: Pass) async throws -> Bool {
        switch try await look(id, p).how {
        case "": return false
        case "complete": return true
        case "created", "ready": _ = try await ask("liveBroadcasts", ["id": id], p, "DELETE"); return false
        default: _ = try await ask("liveBroadcasts/transition", ["id": id, "broadcastStatus": "complete", "part": "id"], p, "POST"); return true
        }
    }
    /// The goals under the video, with times to press.
    func write(_ id: String, _ text: String, _ p: Pass) async throws {
        guard let v = (try await ask("videos", ["id": id, "part": "snippet"], p)["items"] as? [[String: Any]])?.first?["snippet"] as? [String: Any] else { return }
        var s: [String: Any] = ["title": v["title"] ?? "Match", "categoryId": v["categoryId"] ?? "17", "description": text]
        for k in ["tags", "defaultLanguage", "defaultAudioLanguage"] { if let x = v[k] { s[k] = x } }
        _ = try await ask("videos", ["part": "snippet"], p, "PUT", ["id": id, "snippet": s])
    }

    private func form(_ u: String, _ f: [String: String]) async throws -> [String: Any] {
        var ok = CharacterSet.alphanumerics; ok.insert(charactersIn: "-._~")
        var q = URLRequest(url: URL(string: u)!, timeoutInterval: 20); q.httpMethod = "POST"
        q.setValue("application/x-www-form-urlencoded", forHTTPHeaderField: "Content-Type")
        q.httpBody = Data(f.map { "\($0.key)=\($0.value.addingPercentEncoding(withAllowedCharacters: ok) ?? "")" }.joined(separator: "&").utf8)
        let (d, s) = try await send(q)
        if s == 200 { return d }
        throw d["error"] as? String == "invalid_grant" ? Trouble.again : Trouble.other(d["error_description"] as? String ?? d["error"] as? String ?? "error \(s)")
    }
    private func ask(_ path: String, _ f: [String: String], _ p: Pass, _ how: String = "GET", _ body: [String: Any]? = nil) async throws -> [String: Any] {
        var u = URLComponents(string: api + "/" + path)!; u.queryItems = f.map { URLQueryItem(name: $0.key, value: $0.value) }
        var q = URLRequest(url: u.url!, timeoutInterval: 20); q.setValue("Bearer " + p.access, forHTTPHeaderField: "Authorization")
        q.httpMethod = how
        if let body { q.setValue("application/json", forHTTPHeaderField: "Content-Type"); q.httpBody = try JSONSerialization.data(withJSONObject: body) }
        let (d, s) = try await send(q)
        if (200..<300).contains(s) { return d }
        if s == 401 { throw Trouble.again }
        let e = d["error"] as? [String: Any]
        throw Trouble.other(((e?["errors"] as? [[String: Any]])?.first?["reason"] as? String) ?? "error \(s)")
    }
    private func send(_ q: URLRequest) async throws -> ([String: Any], Int) {
        guard let (d, r) = try? await URLSession.shared.data(for: q) else { throw Trouble.offline }
        return ((try? JSONSerialization.jsonObject(with: d)) as? [String: Any] ?? [:], (r as? HTTPURLResponse)?.statusCode ?? 0)
    }
}
