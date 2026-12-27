import CryptoKit
import Foundation

/// New matches, texts, numbers and pictures without a new version of the app.
/// ios/online.py lists the files with their fingerprint; the app fetches what changed from our site and uses it from then on.
/// Only content: Apple does not allow an app to download new program code of this kind, that goes through TestFlight or the App Store.
enum Online {
    struct Entry: Codable, Equatable { let path, sha: String }
    struct List: Codable, Equatable { let format: Int; let files: [String: Entry] }

    static var site: URL {
        #if DEBUG
        if let s = UserDefaults.standard.string(forKey: "site"), let u = URL(string: s) { return u }
        #endif
        return URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/")!
    }
    private static let home = URL.applicationSupportDirectory.appending(path: "online"), next = URL.applicationSupportDirectory.appending(path: "online-next")
    private static let fm = FileManager.default

    /// The newest copy of a file: fetched, or the one that came with the app.
    static func file(_ n: String) -> URL? {
        let u = home.appending(path: n)
        return fm.fileExists(atPath: u.path) ? u : Bundle.main.url(forResource: n, withExtension: nil)
    }
    private static func list(_ u: URL?) -> List? { u.flatMap { try? Data(contentsOf: $0) }.flatMap { try? JSONDecoder().decode(List.self, from: $0) } }

    /// At the start: a new version of the app brings its own files, so older fetched ones go.
    static func start() {
        let v = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? ""
        if UserDefaults.standard.string(forKey: "build") != v { try? fm.removeItem(at: home); UserDefaults.standard.set(v, forKey: "build") }
    }

    /// Looks for something new. All of it arrives whole and checked, or nothing changes.
    static func fetch() async -> Bool {
        func get(_ p: String) async -> Data? {
            var q = URLRequest(url: site.appending(path: p), cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 20)
            q.setValue("no-cache", forHTTPHeaderField: "Cache-Control")
            guard let (d, r) = try? await URLSession.shared.data(for: q), (r as? HTTPURLResponse)?.statusCode == 200 else { return nil }
            return d
        }
        guard let raw = await get("phone/online.json"), let new = try? JSONDecoder().decode(List.self, from: raw), new.format == 1, let own = list(Bundle.main.url(forResource: "online", withExtension: "json")) else { return false }
        let have = list(home.appending(path: "online.json"))
        if new == have ?? own { return false }
        try? fm.removeItem(at: next)
        guard (try? fm.createDirectory(at: next, withIntermediateDirectories: true)) != nil else { return false }
        for (n, e) in new.files where own.files[n] != e {
            guard !n.contains("/"), !n.hasPrefix("."), !e.path.contains("..") else { return false }
            var d = have?.files[n] == e ? try? Data(contentsOf: home.appending(path: n)) : nil
            if d == nil { d = await get(e.path) }
            guard let d, SHA256.hash(data: d).map({ String(format: "%02x", $0) }).joined() == e.sha, (try? d.write(to: next.appending(path: n))) != nil else { return false }
        }
        return (try? raw.write(to: next.appending(path: "online.json"))) != nil
    }
    /// Puts the fetched files in place.
    static func use() -> Bool { try? fm.removeItem(at: home); return (try? fm.moveItem(at: next, to: home)) != nil }
}
