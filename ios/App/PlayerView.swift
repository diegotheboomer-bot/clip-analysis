import AVFoundation
import SwiftUI

struct VideoLayer: UIViewRepresentable {
    final class V: UIView { override class var layerClass: AnyClass { AVPlayerLayer.self } }
    let player: AVPlayer
    func makeUIView(context: Context) -> V { let v = V(); let l = v.layer as! AVPlayerLayer; l.player = player; l.videoGravity = .resize; v.isUserInteractionEnabled = false; return v }
    func updateUIView(_ v: V, context: Context) {}
}

/// Our own video player. Tap: controls. Double tap left or right: 10 seconds. Slide: through the match. Hold: twice as fast. Pinch: closer.
struct PlayerView: View {
    let film: Film
    let big: Bool
    let back: () -> Void
    let turn: () -> Void
    @Binding var drag: Double?
    private static let beat = Timer.publish(every: 0.25, on: .main, in: .common).autoconnect()     // one for good: the page is redrawn with every picture
    private static let mark = Bundle.main.path(forResource: "hauk-mark", ofType: "png").flatMap { UIImage(contentsOfFile: $0) } ?? UIImage()     // a loose file: Image("name") does not find it
    @State private var show = true
    @State private var hideAt = Date.distantFuture
    @State private var note = ""
    @State private var hop = (n: 0, right: true, at: Date.distantPast)
    @State private var lastTap = (side: 0, at: Date.distantPast)
    @State private var from: Double?
    @State private var pan: CGPoint?
    @State private var pinch: (z: Double, at: CGPoint)?
    @State private var fast = false
    @State private var ri = 0
    private let rates: [(Float, String)] = [(1, "1×"), (1.5, "1.5×"), (2, "2×"), (0.5, "½×")]
    private var d: MatchData { film.d }

    var body: some View {
        GeometryReader { g in
            let size = g.size
            ZStack(alignment: .topLeading) {
                Picture(film: film)
                Image(uiImage: PlayerView.mark).resizable().frame(width: big ? 104 : 68, height: (big ? 104 : 68) * 70 / 228).padding(.trailing, big ? 22 : 7).padding(.bottom, show ? (big ? 84 : 58) : big ? 14 : 6)       // our name, always there: above the buttons when they show
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing).opacity(drag == nil ? 1 : 0).allowsHitTesting(false).accessibilityHidden(true)
                Color.clear.contentShape(.rect)
                    .gesture(tap(size)).simultaneousGesture(slide(size)).simultaneousGesture(zoom(size))
                    .onLongPressGesture(minimumDuration: 0.42, maximumDistance: 9, perform: { if film.playing { fast = true; film.speed(2); note = "2× speed"; show = false } }, onPressingChanged: { if !$0, fast { fast = false; film.speed(rates[ri].0); note = "" } })
                    .accessibilityLabel("Match video").accessibilityAddTraits(.isButton)
                if hop.n > 0 { hopView(size) }
                controls(size).opacity(show && drag == nil ? 1 : 0).allowsHitTesting(show && drag == nil)
                if !note.isEmpty { Text(note).font(.subheadline.weight(.semibold)).padding(.horizontal, 14).frame(height: 34).glassEffect().frame(maxWidth: .infinity).padding(.top, 14).transition(.opacity) }
                Line(film: film, big: big, show: show, drag: $drag, drop: drop)
                if !big { arrow("Back to matches", back).foregroundStyle(.white).padding(.leading, 12).padding(.top, 10) }      // always there: one tap leaves the match, also while it plays
            }
            .frame(width: size.width, height: size.height, alignment: .topLeading).clipped()
            .animation(.easeOut(duration: 0.2), value: show).animation(.easeOut(duration: 0.15), value: drag == nil)
        }
        .onReceive(PlayerView.beat) { t in
            if film.playing, !film.busy, show, t > hideAt { show = false }
            if hop.n > 0, t.timeIntervalSince(hop.at) > 0.7 { withAnimation { hop.n = 0 } }
        }
        .onChange(of: film.playing) { stay(film.playing ? 1 : 3600) }
        .onChange(of: big) { if !film.byHand { film.zoom = film.zoom > 1.05 ? closer : 1 }; stay(2.6) }
        .sensoryFeedback(.selection, trigger: hop.n)
    }

    private var closer: Double { big ? 1.35 : 1.6 }
    private func stay(_ s: Double) { show = true; hideAt = .now + s }
    private func jump(_ by: Double) { film.go(film.now + by) }

    // MARK: fingers
    private func tap(_ s: CGSize) -> some Gesture {
        SpatialTapGesture().onEnded { e in
            let side = e.location.x < s.width * 0.36 ? -1 : e.location.x > s.width * 0.64 ? 1 : 0, twice = side != 0 && side == lastTap.side && Date.now.timeIntervalSince(lastTap.at) < 0.32
            lastTap = (side, .now)
            if twice { hop = (hop.n > 0 && hop.right == (side > 0) ? hop.n + 10 : 10, side > 0, .now); show = false; jump(Double(side * 10)) } else if show { show = false } else { stay(2.6) }
        }
    }
    private func slide(_ s: CGSize) -> some Gesture {
        DragGesture(minimumDistance: 10).onChanged { e in
            guard !fast, pinch == nil else { return }
            if film.byHand, film.z > 1.05 {
                let p = pan ?? film.focus; pan = p
                let r = film.rect(s); film.focus = clamp(CGPoint(x: p.x - e.translation.width / r.width, y: p.y - e.translation.height / r.height), s)
            } else if from != nil || abs(e.translation.width) > abs(e.translation.height) * 1.3 {
                let t = from ?? film.now; from = t
                drag = min(max(0, t + e.translation.width / s.width * 180), d.length - 0.5)
            }
        }.onEnded { _ in pan = nil; from = nil; drop() }
    }
    private func zoom(_ s: CGSize) -> some Gesture {
        MagnifyGesture().onChanged { e in
            if pinch == nil { let r = film.rect(s); pinch = (film.z, CGPoint(x: (e.startLocation.x - r.minX) / r.width, y: (e.startLocation.y - r.minY) / r.height)); film.byHand = true; drag = nil; from = nil }
            guard let p = pinch else { return }
            film.z = min(max(1, p.z * e.magnification), 4); film.zoom = film.z
            let r = film.rect(s); film.focus = CGPoint(x: p.at.x + (s.width / 2 - e.startLocation.x) / r.width, y: p.at.y + (s.height / 2 - e.startLocation.y) / r.height)
        }.onEnded { _ in
            pinch = nil; film.focus = clamp(film.focus, s)
            if film.zoom < 1.08 { film.zoom = 1; film.byHand = false; film.focus.x = 0.5; film.look(jump: true) }
        }
    }
    private func clamp(_ p: CGPoint, _ s: CGSize) -> CGPoint { let r = film.rect(s), a = min(0.5, s.width / 2 / r.width), b = min(0.5, s.height / 2 / r.height); return CGPoint(x: min(max(a, p.x), 1 - a), y: min(max(b, p.y), 1 - b)) }
    private func drop() { guard let t = drag else { return }; drag = nil; film.go(t); stay(2.6) }

    // MARK: what lies on the picture
    private func controls(_ s: CGSize) -> some View {
        let edge: CGFloat = big ? 28 : 14
        return ZStack {
            LinearGradient(stops: [.init(color: .black.opacity(0.42), location: 0), .init(color: .black.opacity(0.12), location: 0.35), .init(color: .black.opacity(0.12), location: 0.58), .init(color: .black.opacity(0.6), location: 1)], startPoint: .top, endPoint: .bottom).allowsHitTesting(false)
            HStack(spacing: big ? 52 : 26) {
                Button { jump(-10); stay(2.6) } label: { Image(systemName: "gobackward.10").font(.title).frame(width: 48, height: 48) }.accessibilityLabel("Back 10 seconds")
                Button { film.play(!film.playing) } label: {
                    Image(systemName: film.playing ? "pause.fill" : "play.fill").font(.system(size: big ? 32 : 27)).contentTransition(.symbolEffect(.replace)).frame(width: big ? 76 : 64, height: big ? 76 : 64)
                        .overlay { if film.busy { ProgressView().controlSize(.large).tint(.white).scaleEffect(1.9).opacity(0.8) } }
                }.glassEffect(.regular.interactive(), in: .circle).accessibilityLabel(film.playing ? "Pause" : "Play")
                Button { jump(10); stay(2.6) } label: { Image(systemName: "goforward.10").font(.title).frame(width: 48, height: 48) }.accessibilityLabel("Forward 10 seconds")
            }
            VStack {
                HStack(spacing: 14) {
if big { arrow("Leave full screen", turn) } else { Color.clear.frame(width: 44, height: 44) }
                    if big { Text("\(Sample.opp)  \(Sample.score)").font(.headline) }
                    Spacer()
                    ShareNow(film: film).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Share this moment")
                }.padding(.horizontal, big ? 22 : 12).padding(.top, big ? 18 : 10)
                Spacer()
                HStack(spacing: 0) {
                    TimeNow(film: film).font(big ? .callout : .footnote).monospacedDigit()
                    Spacer()
                    if let p = film.pick { Button { film.pick = nil } label: { HStack(spacing: 5) { Text(p.contains("?") ? "?" : String(p.dropFirst())); Image(systemName: "xmark").font(.caption2.weight(.bold)) }.font(.footnote.weight(.semibold)).padding(.horizontal, 12).frame(height: 34) }.glassEffect(.regular.interactive()).accessibilityLabel("Take the ring off") }
                    Button { ri = (ri + 1) % rates.count; film.speed(rates[ri].0); stay(2.6) } label: { Text(rates[ri].1).font(.footnote.weight(.bold)).frame(width: 44, height: 44) }.accessibilityLabel("Speed \(rates[ri].1)")
                    Button { let on = film.zoom <= 1.05; film.store.s.close = on; film.byHand = false; film.focus.x = 0.5; film.zoom = on ? closer : 1; film.look(jump: true); stay(2.6) } label: { Image(systemName: film.zoom > 1.05 ? "minus.magnifyingglass" : "plus.magnifyingglass").frame(width: 44, height: 44) }.accessibilityLabel(film.zoom > 1.05 ? "Full picture" : "Closer to the play")
                    Button(action: turn) { Image(systemName: big ? "arrow.down.right.and.arrow.up.left" : "arrow.up.left.and.arrow.down.right").frame(width: 44, height: 44) }.accessibilityLabel(big ? "Leave full screen" : "Full screen")
                }.padding(.leading, edge).padding(.trailing, edge - 10).padding(.bottom, big ? 34 : 14)
            }
        }.foregroundStyle(.white).buttonStyle(Whole())
    }

    private func arrow(_ t: String, _ act: @escaping () -> Void) -> some View {
        Button(action: act) { Image(systemName: "chevron.left").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel(t)
    }
    private func hopView(_ s: CGSize) -> some View {
        Text("\(hop.n) s").font(.headline).foregroundStyle(.white).frame(width: s.width * 0.36, height: s.height)
            .background(RadialGradient(colors: [.white.opacity(0.26), .clear], center: hop.right ? .trailing : .leading, startRadius: 0, endRadius: s.width * 0.3))
            .offset(x: hop.right ? s.width * 0.64 : 0).allowsHitTesting(false).transition(.opacity)
    }

}

// The parts that change with every picture are views of their own. The buttons are not redrawn with them, so no tap gets lost.

private struct Picture: View {
    let film: Film
    var body: some View {
        GeometryReader { g in
            let r = film.rect(g.size)
            Color.black.overlay(alignment: .topLeading) {        // an overlay: the picture may be larger than the player without pushing the controls away
                ZStack { film.d.preview(film.now).resizable(); VideoLayer(player: film.player) }.frame(width: r.width, height: r.height).offset(x: r.minX, y: r.minY)
            }
            Canvas { c, s in ring(&c, s, r) }
        }.allowsHitTesting(false)
    }
    /// A ring on the grass around the chosen player, with number and speed.
    private func ring(_ c: inout GraphicsContext, _ s: CGSize, _ r: CGRect) {
        guard let p = film.pick, let q = film.seen.first(where: { $0.id == p }) else { return }
        let b = CGRect(x: r.minX + q.box.minX * r.width, y: r.minY + q.box.minY * r.height, width: q.box.width * r.width, height: q.box.height * r.height), rx = max(8, b.height * 0.4), ry = rx * 0.3
        let e = CGRect(x: b.midX - rx, y: b.maxY - ry, width: rx * 2, height: ry * 2)
        c.stroke(Path(ellipseIn: e.offsetBy(dx: 0, dy: 1)), with: .color(.black.opacity(0.3)), lineWidth: 3)
        c.stroke(Path(ellipseIn: e), with: .linearGradient(Gradient(colors: [.white.opacity(0.05), .white]), startPoint: CGPoint(x: e.midX, y: e.minY), endPoint: CGPoint(x: e.midX, y: e.maxY)), lineWidth: 2.4)
        let known = !p.contains("?"), n = c.resolve(Text(known ? String(p.dropFirst()) : "?").font(.system(size: 10, weight: .bold)).foregroundStyle(known ? .black : .white)), v = q.speed.map { c.resolve(Text("\(Int($0.rounded())) km/h").font(.system(size: 11, weight: .semibold)).foregroundStyle(.white)) }
        let vw = v?.measure(in: s).width ?? 0, w = 20 + (v == nil ? 0 : vw + 12), x = min(max(4, b.midX - w / 2), s.width - w - 4), y = b.minY - 26 > 4 ? b.minY - 26 : min(s.height - 24, e.maxY + 6)
        c.fill(Path(roundedRect: CGRect(x: x, y: y, width: w, height: 20), cornerRadius: 10), with: .color(.black.opacity(0.72)))
        let k = Path(ellipseIn: CGRect(x: x, y: y, width: 20, height: 20).insetBy(dx: known ? 0 : 1, dy: known ? 0 : 1))
        if known { c.fill(k, with: .color(.white)) } else { c.stroke(k, with: .color(.white), lineWidth: 1.4) }
        c.draw(n, at: CGPoint(x: x + 10, y: y + 10))
        if let v { c.draw(v, at: CGPoint(x: x + 25 + vw / 2, y: y + 10)) }
    }
}

private struct TimeNow: View {
    let film: Film
    var body: some View { Text("\(Text(clock(film.now)).fontWeight(.semibold)) \(Text("/ " + clock(film.d.length)).foregroundStyle(.white.opacity(0.75)))") }
}

private struct ShareNow: View {
    let film: Film
    var body: some View { Link(sec: film.sec).equatable() }
    struct Link: View, Equatable {
        let sec: Int
        var body: some View { ShareLink(item: URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/phone.html#match/\(sec)")!) { Image(systemName: "square.and.arrow.up").font(.body.weight(.semibold)).frame(width: 44, height: 44) } }
    }
}

private struct Line: View {
    let film: Film, big: Bool, show: Bool
    @Binding var drag: Double?
    let drop: () -> Void
    private var d: MatchData { film.d }
    var body: some View { GeometryReader { g in line(g.size) } }
    /// The line at the bottom: thin while watching, thicker under the finger, with a preview above it.
    private func line(_ s: CGSize) -> some View {
        let on = show || drag != nil, edge: CGFloat = on ? (big ? 28 : 14) : 0, w = s.width - edge * 2, t = drag ?? film.now, x = t / d.length * w, h: CGFloat = drag != nil ? 8 : on ? 4 : 3, up: CGFloat = on ? (big ? 26 : 9) : 0
        return ZStack(alignment: .bottomLeading) {
            if let t = drag {
                let m = d.moments.first { abs($0.t - t) < 9 }
                VStack(spacing: 6) {
                    d.preview(t).resizable().frame(width: 176, height: 99).clipShape(.rect(cornerRadius: Brand.r2)).overlay { RoundedRectangle(cornerRadius: Brand.r2).stroke(.white.opacity(0.85), lineWidth: 1.5) }
                    Text(clock(t) + (m.map { $0.shot ? "  Shot" : "  Fast run" } ?? "")).font(.footnote.weight(.semibold)).monospacedDigit().shadow(radius: 4)
                }.offset(x: min(max(10, edge + x - 88), s.width - 186), y: -(up + 18)).transition(.opacity)
            }
            ZStack(alignment: .leading) {
                Capsule().fill(.white.opacity(0.28)).frame(width: w, height: h)
                Capsule().fill(.white).frame(width: max(h, x), height: h)
                if on { ForEach(d.moments) { m in Circle().fill(.white).frame(width: 4, height: 4).overlay { Circle().stroke(.black.opacity(0.45), lineWidth: 1.5).padding(-1.5) }.offset(x: m.t / d.length * w - 2) } }
                Circle().fill(.white).frame(width: 14, height: 14).scaleEffect(drag != nil ? 1.3 : 1).opacity(on ? 1 : 0).offset(x: x - 7)
            }.frame(width: w, height: h).padding(.vertical, 14).contentShape(.rect)
                .gesture(DragGesture(minimumDistance: 0).onChanged { e in drag = min(max(0, e.location.x / w), 1) * (d.length - 0.5) }.onEnded { _ in drop() }, isEnabled: on)
                .offset(x: edge, y: 14 - up)
                .accessibilityElement().accessibilityLabel("Position in the match").accessibilityValue(clock(film.now)).accessibilityAdjustableAction { film.go(film.now + ($0 == .increment ? 10 : -10)) }
        }.frame(width: s.width, height: s.height, alignment: .bottomLeading)
    }
}
