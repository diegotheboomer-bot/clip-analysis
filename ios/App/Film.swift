import AVFoundation
import SwiftUI

/// Where everybody is in the picture, for one two-minute piece of the video.
final class Piece {
    struct Track { var f: [Double] = [], v: [[Double]] = [] }
    private struct Raw: Decodable { let n: Int; let path: [Double]; let bf: [Double]; let b: [[Double]]; let pf: [Double]; let p: [[Double]] }
    let n: Int, path: [Double]
    var box: [Int: Track] = [:], pos: [Int: Track] = [:]
    init(_ d: Data) throws {
        let r = try JSONDecoder().decode(Raw.self, from: d)
        n = r.n; path = r.path
        for (f, a) in zip(r.bf, r.b) { for j in stride(from: 0, to: a.count - 5, by: 6) { box[Int(a[j]), default: Track()].f.append(f); box[Int(a[j]), default: Track()].v.append(Array(a[j + 1 ... j + 5])) } }
        for (f, a) in zip(r.pf, r.p) { for j in stride(from: 0, to: a.count - 3, by: 4) { pos[Int(a[j]), default: Track()].f.append(f); pos[Int(a[j]), default: Track()].v.append([a[j + 1] / 10, a[j + 2] / 10, a[j + 3]]) } }
    }
    /// One row at frame f, blended between its neighbours; nothing across a gap.
    static func at(_ t: Track?, _ f: Double, _ gap: Double) -> [Double]? {
        guard let t else { return nil }
        var lo = 0, hi = t.f.count
        while lo < hi { let m = (lo + hi) / 2; if t.f[m] <= f { lo = m + 1 } else { hi = m } }
        let a = lo - 1
        guard a >= 0, f - t.f[a] <= gap else { return nil }
        guard lo < t.f.count, t.f[lo] - t.f[a] <= gap else { return t.v[a] }
        let u = (f - t.f[a]) / (t.f[lo] - t.f[a])
        return zip(t.v[a], t.v[lo]).map { $0 + ($1 - $0) * u }
    }
    /// A box in the picture of the follow camera, 0...1.
    func view(_ q: [Double], _ f: Double) -> CGRect {
        let k = min(max(0, Int(f.rounded())), path.count / 3 - 1) * 3, w = path[k + 2], h = w * 9 / 16
        return CGRect(x: (q[0] - path[k]) / w, y: (q[1] - path[k + 1]) / h, width: (q[2] - q[0]) / w, height: (q[3] - q[1]) / h)
    }
    func speed(_ s: Int, _ f: Double) -> Double? {
        guard let a = Piece.at(pos[s], max(0, f - 15), 6), let b = Piece.at(pos[s], min(Double(n - 1), f + 15), 6), a[2] == 0, b[2] == 0 else { return nil }
        let v = hypot(a[0] - b[0], a[1] - b[1]) * 3.6
        return v < 32 ? v : nil
    }
}

struct Seen { let id: String; let slot: Int; let box: CGRect; let speed: Double? }

/// The match is stored in two-minute files. This makes them play and seek like one video, and keeps the picture close to the play.
@MainActor @Observable final class Film: NSObject {
    let d = MatchData.shared
    @ObservationIgnored let player = AVQueuePlayer()
    @ObservationIgnored let store: Store
    var now = 0.0 { didSet { let s = Int(now); if s != sec { sec = s } } }
    var sec = 0        // whole seconds, for what need not change with every picture
    var playing = false
    var busy = false
    var zoom = 1.6
    var z = 1.6
    var focus = CGPoint(x: 0.5, y: 0.5)
    var seen: [Seen] = []
    var pick: String?
    var byHand = false
    @ObservationIgnored var rate: Float = 1
    @ObservationIgnored private var aim: Double?
    @ObservationIgnored private var sent = false
    @ObservationIgnored private var token = 0
    @ObservationIgnored private var link: CADisplayLink?
    @ObservationIgnored private var partOf: [ObjectIdentifier: Int] = [:]
    @ObservationIgnored private var pieces: [Int: Piece] = [:]
    @ObservationIgnored private var loading: [Int: Task<Piece?, Never>] = [:]
    @ObservationIgnored private var tries = 0
    @ObservationIgnored private var waited = 0

    init(_ s: Store) { store = s; super.init(); player.isMuted = true; zoom = s.s.close ? 1.6 : 1; z = zoom }

    func open(at t: Double?) {
        if link == nil { let l = CADisplayLink(target: self, selector: #selector(tick)); l.add(to: .main, forMode: .common); link = l }
        go(t ?? (store.s.at > d.length - 20 ? 0 : store.s.at))
    }
    /// Where the 16:9 picture lies, zoomed around the focus and never past its own edge.
    func rect(_ s: CGSize) -> CGRect {
        let w0 = min(s.width, s.height * 16 / 9), w = w0 * z, h = w * 9 / 16
        let x = w > s.width ? min(0, max(s.width - w, s.width / 2 - focus.x * w)) : (s.width - w) / 2
        let y = h > s.height ? min(0, max(s.height - h, s.height / 2 - focus.y * h)) : (s.height - h) / 2
        return CGRect(x: x, y: y, width: w, height: h)
    }
    func close() { play(false); store.s.at = now; link?.invalidate(); link = nil; token += 1; player.removeAllItems() }

    private func item(_ n: Int) -> AVPlayerItem { let i = AVPlayerItem(url: d.parts[n].video); partOf[ObjectIdentifier(i)] = n; return i }
    private var current: Int? { player.currentItem.flatMap { partOf[ObjectIdentifier($0)] } }

    func go(_ t: Double) {
        let t = min(max(0.05, t), d.length - 0.3), n = d.part(at: t)
        token += 1; aim = t; sent = false; now = t; waited = 0
        if current != n || player.currentItem?.status == .failed {
            player.pause(); player.removeAllItems(); partOf = [:]
            player.insert(item(n), after: nil)
        }
        Task { _ = await piece(n); if !playing { look(jump: true) } }
    }
    func play(_ on: Bool) {
        playing = on
        UIApplication.shared.isIdleTimerDisabled = on
        if on, now > d.length - 1 { go(0) }
        if !on { player.pause() } else if aim == nil { player.playImmediately(atRate: rate) }
    }
    func speed(_ r: Float) { rate = r; if playing, aim == nil { player.rate = r } }

    @objc private func tick() {
        guard let i = player.currentItem, let n = current else { return }
        if i.status == .failed {      // no internet for a moment: try again, then say so
            tries += 1; let t = now
            if tries < 4 { go(t) } else if tries == 4 { play(false); store.say("The video did not load. Check the internet") }
            return
        }
        if let t = aim {
            waited += 1
            if busy != (waited > 20) { busy = waited > 20 }
            if i.status == .readyToPlay, !sent {
                sent = true; let my = token
                player.seek(to: CMTime(seconds: t - d.parts[n].a, preferredTimescale: 600), toleranceBefore: .zero, toleranceAfter: .zero) { [weak self] _ in
                    Task { @MainActor in
                        guard let self, self.token == my else { return }
                        self.aim = nil; self.tries = 0
                        if self.playing { self.player.playImmediately(atRate: self.rate) }
                        self.look(jump: true)
                    }
                }
            }
        } else {
            let wait = playing && player.timeControlStatus == .waitingToPlayAtSpecifiedRate, t = min(d.length, d.parts[n].a + player.currentTime().seconds)
            if busy != wait { busy = wait }
            if now != t { now = t }        // only a change redraws the page
            if player.items().count == 1, n + 1 < d.parts.count, d.parts[n].b - now < 30 { player.insert(item(n + 1), after: i); Task { _ = await piece(n + 1) } }
            if playing, n + 1 == d.parts.count, now > d.length - 0.4 { play(false) }
            if playing { look(jump: false) }
        }
        if abs(z - zoom) > 0.002 { z += (zoom - z) * 0.16 }
    }

    func piece(_ n: Int) async -> Piece? {
        if let p = pieces[n] { return p }
        if let t = loading[n] { return await t.value }
        let u = d.parts[n].data
        let t = Task.detached(priority: .userInitiated) { () -> Piece? in
            guard let (data, _) = try? await URLSession.shared.data(from: u) else { return nil }
            return try? Piece(data)
        }
        loading[n] = t
        let p = await t.value
        loading[n] = nil
        if let p { if pieces.count > 4, let far = pieces.keys.max(by: { abs($0 - n) < abs($1 - n) }) { pieces[far] = nil }; pieces[n] = p }
        return p
    }

    /// The shirt number of a tracking slot at frame f: read from the video, named by a person, or a question mark.
    func who(_ s: Int, _ f: Int) -> String {
        let id = d.slots[s]
        if id.hasPrefix("GK") { return id }
        if let w = d.who[s].first(where: { $0.a <= f && f <= $0.b }) { return w.id }
        return store.s.named.last { $0.slot == s && $0.a <= f && f <= $0.b }?.id ?? "\(id.prefix(1))?\(id.dropFirst())"
    }
    func look(jump: Bool) {
        let n = d.part(at: now)
        guard let p = pieces[n] else { seen = []; return }
        let f = min(max(0, (now - d.parts[n].a) * d.fps), Double(p.n - 1)), g = Int((now * d.fps).rounded())
        seen = p.box.compactMap { s, t in
            guard s < d.slots.count, d.slots[s] != "REF", let q = Piece.at(t, f, 6), q[4] < 0.5 else { return nil }
            let id = who(s, g)
            return Seen(id: id, slot: s, box: p.view(q, f), speed: id == pick ? p.speed(s, f) : nil)
        }
        guard !byHand else { return }
        let c = seen.filter { $0.box.minX > 0.12 && $0.box.maxX < 0.88 }.map { Double($0.box.midY) }
        if c.count > 2 { let y = min(max(0.42, c.reduce(0, +) / Double(c.count) + 0.04), 0.68); focus.y += (y - focus.y) * (jump ? 1 : 0.03) }
    }

    /// Stretches of our own players whose shirt could not be read.
    func unread() -> [(s: Int, a: Int, b: Int)] {
        d.slots.indices.filter { d.slots[$0].hasPrefix("A") }.flatMap { s -> [(s: Int, a: Int, b: Int)] in
            var end = 0, o: [(s: Int, a: Int, b: Int)] = []
            for w in d.who[s] { if w.a - end > 240 { o.append((s, end + 1, w.a - 1)) }; end = w.b }
            return o
        }.filter { who($0.s, $0.a).contains("?") }
    }
    /// The first moment of a stretch where that player is well in the picture for three seconds.
    func moment(_ q: (s: Int, a: Int, b: Int)) async -> Double? {
        let n = d.part(at: Double(q.a) / d.fps + 0.1), base = d.parts[n].a * d.fps
        guard let p = await piece(n) else { return nil }
        var run = 0, f = max(0, Double(q.a) - base)
        while f < min(Double(p.n - 1), Double(q.b) - base) {
            if let x = Piece.at(p.box[q.s], f, 6), x[4] < 0.5, case let r = p.view(x, f), r.minX > 0.24, r.maxX < 0.76, r.height > 0.07 { run += 1; if run >= 6 { return (base + f - 75) / d.fps } } else { run = 0 }
            f += 15
        }
        return nil
    }
}
