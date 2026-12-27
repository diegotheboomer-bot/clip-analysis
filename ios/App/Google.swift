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

    func page(state: String, proof: String) -> URL {
        var u = URLComponents(string: auth)!
        u.queryItems = ["client_id": id, "redirect_uri": back, "response_type": "code", "scope": Google.scope, "state": state, "code_challenge": Google.fingerprint(proof), "code_challenge_method": "S256", "prompt": "select_account consent"].sorted { $0.key < $1.key }.map { URLQueryItem(name: $0.key, value: $0.value) }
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

    private func form(_ u: String, _ f: [String: String]) async throws -> [String: Any] {
        var ok = CharacterSet.alphanumerics; ok.insert(charactersIn: "-._~")
        var q = URLRequest(url: URL(string: u)!, timeoutInterval: 20); q.httpMethod = "POST"
        q.setValue("application/x-www-form-urlencoded", forHTTPHeaderField: "Content-Type")
        q.httpBody = Data(f.map { "\($0.key)=\($0.value.addingPercentEncoding(withAllowedCharacters: ok) ?? "")" }.joined(separator: "&").utf8)
        let (d, s) = try await send(q)
        if s == 200 { return d }
        throw d["error"] as? String == "invalid_grant" ? Trouble.again : Trouble.other(d["error_description"] as? String ?? d["error"] as? String ?? "error \(s)")
    }
    private func ask(_ path: String, _ f: [String: String], _ p: Pass) async throws -> [String: Any] {
        var u = URLComponents(string: api + "/" + path)!; u.queryItems = f.map { URLQueryItem(name: $0.key, value: $0.value) }
        var q = URLRequest(url: u.url!, timeoutInterval: 20); q.setValue("Bearer " + p.access, forHTTPHeaderField: "Authorization")
        let (d, s) = try await send(q)
        if s == 200 { return d }
        if s == 401 { throw Trouble.again }
        let e = d["error"] as? [String: Any]
        throw Trouble.other(((e?["errors"] as? [[String: Any]])?.first?["reason"] as? String) ?? "error \(s)")
    }
    private func send(_ q: URLRequest) async throws -> ([String: Any], Int) {
        guard let (d, r) = try? await URLSession.shared.data(for: q) else { throw Trouble.offline }
        return ((try? JSONSerialization.jsonObject(with: d)) as? [String: Any] ?? [:], (r as? HTTPURLResponse)?.statusCode ?? 0)
    }
}
