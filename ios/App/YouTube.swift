import AuthenticationServices
import SwiftUI

/// The YouTube channel of the club, really connected. The permission lies in the iPhone's keychain and goes nowhere else.
@MainActor @Observable final class YouTube {
    static let shared = YouTube()
    var channel: Google.Channel? = UserDefaults.standard.data(forKey: "ytChannel").flatMap { try? JSONDecoder().decode(Google.Channel.self, from: $0) }
    var live: Bool?
    var busy = false
    var trouble = ""

    /// The public ID of our app at Google comes with the texts from our site, so it can be switched on without a new version.
    var google: Google? {
        #if DEBUG
        if let t = UserDefaults.standard.string(forKey: "google") { return Google(id: "1-test.apps.googleusercontent.com", test: t) }
        #endif
        guard let i = Sample.t.google, !i.isEmpty else { return nil }
        return Google(id: i)
    }

    func connect(_ open: (URL, String) async throws -> URL) async {
        guard let g = google, !busy else { return }
        busy = true; trouble = ""; defer { busy = false }
        do {
            let state = Google.random(), proof = Google.random()
            guard let code = try g.code(await open(g.page(state: state, proof: proof), g.scheme), state: state) else { return }
            let p = try await g.pass(code: code, proof: proof)
            let c = try await g.channel(p)
            Key.save(p.refresh); keep(c); kept = nil
            live = try? await g.mayGoLive(p)
        } catch let e as Google.Trouble { trouble = e.words
        } catch let e as ASWebAuthenticationSessionError where e.code == .canceledLogin { return
        } catch { trouble = "Google’s page did not open. Try again." }
    }
    /// Is the permission still good? Asked every time the page is opened.
    func check() async {
        guard let g = google, channel != nil, !busy else { return }
        guard let r = Key.read() else { keep(nil); return }
        do { let p = try await g.pass(refresh: r); keep(try await g.channel(p)); live = try? await g.mayGoLive(p); trouble = "" } catch let e as Google.Trouble { if e == .again { Key.save(nil); keep(nil) }; trouble = e.words } catch {}
    }
    /// A fresh pass for asking YouTube something. It lasts an hour, a match can take longer.
    @ObservationIgnored private var kept: (pass: Google.Pass, until: Date)?
    func pass() async throws -> (Google, Google.Pass) {
        guard let g = google, let r = Key.read() else { throw Google.Trouble.again }
        if let k = kept, k.until > .now { return (g, k.pass) }
        do { let p = try await g.pass(refresh: r); kept = (p, .now + 2700); return (g, p) } catch Google.Trouble.again { Key.save(nil); keep(nil); throw Google.Trouble.again }
    }
    func leave() async {
        busy = true; kept = nil; defer { busy = false }
        if let g = google, let r = Key.read() { await g.forget(r) }
        Key.save(nil); keep(nil); live = nil; trouble = ""
    }
    private func keep(_ c: Google.Channel?) { channel = c; UserDefaults.standard.set(c.flatMap { try? JSONEncoder().encode($0) }, forKey: "ytChannel") }

    private enum Key {
        static let q: [CFString: Any] = [kSecClass: kSecClassGenericPassword, kSecAttrService: "youtube", kSecAttrAccount: "club"]
        static func save(_ s: String?) {
            SecItemDelete(q as CFDictionary)
            if let s { SecItemAdd(q.merging([kSecValueData: Data(s.utf8), kSecAttrAccessible: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly]) { $1 } as CFDictionary, nil) }
        }
        static func read() -> String? {
            var o: CFTypeRef?
            return SecItemCopyMatching(q.merging([kSecReturnData: true]) { $1 } as CFDictionary, &o) == errSecSuccess ? (o as? Data).flatMap { String(data: $0, encoding: .utf8) } : nil
        }
    }
}

struct YouTubeSheet: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.webAuthenticationSession) private var web
    private let yt = YouTube.shared
    var body: some View {
        ViewThatFits(in: .vertical) { all; ScrollView { all } }        // on its side the phone is low
        .presentationDetents([.height(400)]).task {
            await yt.check()
            #if DEBUG
            if UserDefaults.standard.integer(forKey: "youtube") == 2 { await yt.connect(page) }
            #endif
        }
    }
    private var all: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { Text("YouTube").font(.title.bold()); Spacer(); RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            if let c = yt.channel { connected(c) } else { empty }
        }.padding(22)
    }
    @ViewBuilder private var empty: some View {
        Text("Connect your club’s channel once. After that every live match goes there.").padding(.top, 12)
        Text("You sign in on Google’s own page. We never see your password.").small().padding(.top, 8)
        Text(yt.google == nil ? "Google sign-in is being set up. This button works as soon as that is done." : yt.trouble).font(.subheadline.weight(.semibold)).padding(.top, 14)
        Spacer(minLength: 12)
        WideButton(title: yt.busy ? "One moment" : "Connect YouTube", icon: "play.rectangle.fill", fill: .white, ink: .black) { Task { await yt.connect(page) } }.disabled(yt.google == nil || yt.busy).opacity(yt.google == nil ? 0.4 : 1)
        Text("By connecting you agree to the [YouTube terms](https://www.youtube.com/t/terms). Google’s [privacy policy](https://policies.google.com/privacy) applies.").font(.footnote).foregroundStyle(Brand.mute).tint(.white).padding(.top, 14)
    }
    @ViewBuilder private func connected(_ c: Google.Channel) -> some View {
        HStack(spacing: 14) {
            AsyncImage(url: c.pic) { $0.resizable().scaledToFill() } placeholder: { Image(systemName: "play.fill").frame(maxWidth: .infinity, maxHeight: .infinity).background(Brand.card2) }.frame(width: 56, height: 56).clipShape(.circle).accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 2) { Text(c.name).font(.title3.bold()); Text("Connected").small() }.lineLimit(1)
        }.padding(.top, 20)
        Text(yt.live == false ? "Live is not switched on for this channel yet. Do that once on YouTube, it can take 24 hours." : yt.live == true ? "Ready to go live." : "").padding(.top, 18)
        if yt.live == false { Link("Switch on live", destination: URL(string: "https://www.youtube.com/features")!).fontWeight(.semibold).underline().frame(height: 44) }
        if !yt.trouble.isEmpty { Text(yt.trouble).font(.subheadline.weight(.semibold)).padding(.top, 8) }
        Spacer(minLength: 12)
        Link(destination: URL(string: "https://www.youtube.com/channel/\(c.id)")!) { Text("Open channel").font(.body.weight(.semibold)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 54).background(.white, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press())
        Button("Disconnect") { Task { await yt.leave() } }.fontWeight(.semibold).foregroundStyle(Brand.mute).frame(maxWidth: .infinity, minHeight: 50).buttonStyle(Whole()).disabled(yt.busy)
    }
    /// Google's page in Apple's own sign-in window. Our checks talk to a stand-in, which gives the answer right away.
    private func page(_ u: URL, _ scheme: String) async throws -> URL {
        #if DEBUG
        if UserDefaults.standard.string(forKey: "google") != nil { let (d, _) = try await URLSession.shared.data(from: u); return URL(string: String(decoding: d, as: UTF8.self))! }
        #endif
        return try await web.authenticate(using: u, callback: .customScheme(scheme), preferredBrowserSession: nil, additionalHeaderFields: [:])
    }
}
