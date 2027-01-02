import SwiftUI

struct MatchView: View {
    @Environment(Store.self) private var store
    @Environment(\.verticalSizeClass) private var tall
    @State private var film: Film
    @State private var tab: Int
    @State private var drag: Double?
    @State private var sel = "20"
    @State private var seenAt: [String: Int] = [:]
    @State private var quiz: (s: Int, a: Int, b: Int)?
    @State private var left: [(s: Int, a: Int, b: Int)]?
    @State private var ask = "Finding a player without a number."
    @State private var asked = 0
    let start: Double?, plays: Bool, fan: Bool
    let leave: () -> Void
    private var d: MatchData { film.d }

    init(_ s: Store, fan: Bool = false, tab: Int = 0, start: Double? = nil, plays: Bool, leave: @escaping () -> Void) { _film = State(initialValue: Film(s)); _tab = State(initialValue: fan ? 0 : tab); self.fan = fan; self.start = start; self.plays = plays; self.leave = leave }

    var body: some View {
        let big = tall == .compact
        VStack(spacing: 0) {
            PlayerView(film: film, big: big, back: leave, turn: { Turn.to(big ? .portrait : .landscapeRight) }, drag: $drag)
                .aspectRatio(big ? nil : 16 / 9, contentMode: .fit).ignoresSafeArea(edges: big ? .all : [])
            if !big {
                VStack(spacing: 6) {
                    EndScore(us: store.c.name, them: Sample.opp, score: Sample.score, paint: d.them).accessibilityElement(children: .ignore).accessibilityLabel("\(Sample.opp), \(Sample.score), \(Sample.day)")
                    if !fan { Tabs(names: ["Watch", "Team", "Players"], at: $tab) }
                }.padding(.horizontal, Brand.side).padding(.top, 14)
                ScrollView {
                    VStack(alignment: .leading, spacing: 0) {
                        switch tab { case 0: Watch(film: film, onlyMoments: fan, drag: $drag); case 1: team; default: people }
                    }.padding(.horizontal, Brand.side).padding(.bottom, Brand.side)
                }.scrollIndicators(.hidden)
            }
        }
        .background(Brand.back.ignoresSafeArea()).statusBarHidden(big).persistentSystemOverlays(big ? .hidden : .automatic)
        .onAppear { Turn.mask = .allButUpsideDown; film.open(at: start); if plays { film.play(true) } }
        .onDisappear { film.close(); Turn.to(.portrait) }
        .onReceive(NotificationCenter.default.publisher(for: UIDevice.orientationDidChangeNotification)) { _ in      // after the full screen button, turning the phone works again
            let o = UIDevice.current.orientation
            if big ? o.isLandscape : o == .portrait { Turn.mask = .allButUpsideDown }
        }
        .onChange(of: tab) { if tab != 2, sel == "?" { sel = "20"; film.pick = nil } }
        .onReceive(NotificationCenter.default.publisher(for: UIApplication.willResignActiveNotification)) { _ in film.play(false) }
        .overlay(alignment: .bottom) { ToastView().padding(.bottom, 20) }
    }

    private func facts(_ p: MatchData.Player) -> some View { Facts(list: [(String(format: "%.1f", p.km), "km covered"), (p.top > 0 ? "\(Int(p.top.rounded()))" : "–", "km/h top"), ("\(p.minutes)", "min tracked")]) }
    /// Every tap the next moment where this player is well in the picture, with the ring on.
    private func see(_ p: MatchData.Player) {
        guard !p.views.isEmpty else { return }
        let k = ((seenAt[p.no] ?? -1) + 1) % p.views.count; seenAt[p.no] = k; film.pick = "A" + p.no; film.go(p.views[k] - 1); film.play(true)
    }

    // MARK: Team
    @ViewBuilder private var team: some View {
        let us = Int((d.share * 100).rounded())
        VStack(spacing: 14) {
            HStack(alignment: .firstTextBaseline) { Mark("\(us)%", 36); Spacer(); Text("Possession").foregroundStyle(Brand.mute); Spacer(); Mark("\(100 - us)%", 36).foregroundStyle(d.them) }
            GeometryReader { g in HStack(spacing: 4) { Capsule().fill(Brand.cream).frame(width: (g.size.width - 4) * d.share); Capsule().fill(d.them) } }.frame(height: 10).padding(.bottom, 4)
            ForEach([("Passes found", "pass"), ("Balls won", "won"), ("Shots found", "shot")], id: \.1) { t, k in
                HStack { Text("\(d.count[k + "A"] ?? 0)").frame(width: 60, alignment: .leading); Spacer(); Text(t).fontWeight(.regular).foregroundStyle(Brand.mute); Spacer(); Text("\(d.count[k + "B"] ?? 0)").foregroundStyle(d.them).frame(width: 60, alignment: .trailing) }.fontWeight(.semibold)
            }
        }.padding(.top, 20)
        Text("Possession counts only the time when one team had the ball.").small().padding(.top, 10)
        Title("How we stood")
        Pitch(dots: d.shape.map { ($0, 1.9) }).padding(.top, 12).accessibilityLabel("Average places of our outfield players in the first half")
        Text("First half, average places. We attack to the right.").small().padding(.top, 10)
    }

    // MARK: Players
    @ViewBuilder private var people: some View {
        ScrollView(.horizontal) {
            HStack(spacing: 8) {
                ForEach(["?"] + d.players.map(\.no), id: \.self) { n in
                    Button { sel = n; if n == "?" { left = nil; next() } else { quiz = nil; film.pick = "A" + n } } label: { Text(n).font(.head(16)).frame(width: 48, height: 48).foregroundStyle(sel == n ? .black : Brand.cream).background(sel == n ? Brand.cream : Brand.card2, in: .circle) }
                        .buttonStyle(Press()).accessibilityLabel(n == "?" ? "Number not read" : "Number \(n)").accessibilityAddTraits(sel == n ? .isSelected : [])
                }
            }.padding(.horizontal, Brand.side)
        }.scrollIndicators(.hidden).padding(.horizontal, -Brand.side).padding(.top, 18)
        if sel == "?" {
            Text("Who has the ring?").font(.head(19)).padding(.top, 20)
            Text(ask).small().padding(.top, 3)
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 8), count: 6), spacing: 8) {
                ForEach(d.players, id: \.no) { p in
                    Button { guard let q = quiz else { return }; store.s.named.append(.init(slot: q.s, a: q.a, b: q.b, id: "A" + p.no)); store.say("Saved as number \(p.no)"); next() } label: { Text(p.no).font(.head(16)).frame(maxWidth: .infinity).frame(height: 50).background(Brand.card2, in: .rect(cornerRadius: Brand.r2)) }.buttonStyle(Press()).accessibilityLabel("Number \(p.no)")
                }
            }.padding(.vertical, 14)
            WideButton(title: "Skip this one") { next() }
        } else if let p = d.players.first(where: { $0.no == sel }) {
            HStack(spacing: 20) {
                Mark(sel, 70).fixedSize().accessibilityLabel("Number \(sel)")
                VStack(alignment: .leading, spacing: 2) { TextField("Add a name", text: Binding(get: { store.typed(sel) }, set: { store.setName(sel, $0) })).font(.head(24)).submitLabel(.done).autocorrectionDisabled(); Text("Against \(Sample.opp)").small().lineLimit(1) }
            }.padding(.top, 18)
            facts(p).padding(.top, 14)
            Title("Where \(store.name(sel)) played", note: "Attack →")
            Pitch(heat: Heat.of(p)).accessibilityLabel("Heat map of number \(p.no)")
            HStack(spacing: 10) { Text("Less time"); Capsule().fill(LinearGradient(colors: Heat.colours, startPoint: .leading, endPoint: .trailing)).frame(height: 6); Text("More time") }.small().padding(.vertical, 6).accessibilityHidden(true)
            WideButton(title: "See in the video", icon: "play.fill", fill: Brand.cream, ink: .black) { see(p) }.padding(.top, 8)
            let runs = d.moments.filter { !$0.shot && $0.player == "A" + sel }
            if !runs.isEmpty {
                Title("Fast runs")
                VStack(spacing: 0) { ForEach(Array(runs.enumerated()), id: \.element.id) { i, m in
                    if i > 0 { Divider() }
                    Button { film.pick = m.player; film.go(m.t - 2); film.play(true) } label: { HStack { Mark(clock(m.t), 20).frame(width: 84, alignment: .leading); Text("\(m.speed) km/h").fontWeight(.semibold); Spacer(); Image(systemName: "play.fill").font(.footnote).foregroundStyle(Brand.mute) }.frame(height: 56).contentShape(.rect) }.buttonStyle(Whole()).accessibilityLabel("Fast run at \(clock(m.t)), \(m.speed) kilometres per hour")
                } }.group()
            }
        }
    }
    /// Shows the next player whose shirt could not be read.
    private func next() {
        asked += 1; let my = asked; quiz = nil; film.pick = nil; ask = "Finding a player without a number."
        if left == nil { let t = film.now * d.fps; left = film.unread().sorted { abs(Double($0.a) - t) < abs(Double($1.a) - t) } }
        Task {
            while let q = left?.first {
                left?.removeFirst()
                let t = await film.moment(q)
                guard my == asked, sel == "?", tab == 2 else { return }
                if let t { quiz = q; film.pick = "A?" + film.d.slots[q.s].dropFirst(); film.go(t); film.play(true); ask = "We could not read this shirt. Look at the ring and tap the number."; return }
            }
            ask = "Nobody left to name here."
        }
    }
}

struct Watch: View {
    @Environment(Store.self) private var store
    let film: Film
    var onlyMoments = false
    @Binding var drag: Double?
    private var d: MatchData { film.d }
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
        if !onlyMoments { VStack(alignment: .leading, spacing: 12) {
            let o = d.owner(at: Double(film.sec))
            HStack { Text("Possession").font(.head(19)); Spacer(); HStack(spacing: 7) { Circle().fill(Owners.colour(o, d.them)).frame(width: 10, height: 10); Text(o == .us ? "We have it" : o == .them ? "They have it" : "Disputed").font(.text(15, "SemiBold")) }.accessibilityElement(children: .combine).accessibilityLabel("Now") }
            let us = Int((d.share * 100).rounded())
            HStack(spacing: 12) { Mark("\(us)%", 22).fixedSize(); GeometryReader { g in HStack(spacing: 3) { Capsule().fill(Brand.cream).frame(width: (g.size.width - 3) * d.share); Capsule().fill(d.them) } }.frame(height: 8); Mark("\(100 - us)%", 22).fixedSize().foregroundStyle(d.them) }.accessibilityElement(children: .ignore).accessibilityLabel("Us \(us) per cent, them \(100 - us)")
            Owners(film: film, drag: $drag).frame(height: 130)
            HStack(spacing: 16) { key("Us", Brand.cream); key("Them", d.them); Spacer(); Text("Flat: disputed").small() }
        }.padding(.top, 20) }
        Title("Moments", note: "\(d.moments.count) found")
        ScrollView(.horizontal) { HStack(alignment: .top, spacing: 12) {
            ForEach(d.moments) { m in
                let on = Double(film.sec) >= m.t - 5 && Double(film.sec) < m.t + 9
                Button { film.pick = m.player; film.go(m.t - (m.shot ? 5 : 2)); film.play(true) } label: {
                    VStack(alignment: .leading, spacing: 1) {
                        Pic(name: m.img).frame(width: 164, height: 94).overlay(alignment: .bottomLeading) { ZStack(alignment: .bottomLeading) { LinearGradient(colors: [.clear, .black.opacity(0.6)], startPoint: .center, endPoint: .bottom); Mark(clock(m.t), 18).padding(.leading, 11).padding(.bottom, 7) } }.clipShape(.rect(cornerRadius: Brand.r2)).overlay { if on { RoundedRectangle(cornerRadius: Brand.r2).strokeBorder(Brand.orange, lineWidth: 2.5) } }.padding(.bottom, 7)
                        Text(m.shot ? "Shot" : "Fast run").font(.text(16, "SemiBold")); Text(m.shot ? (m.us ? "Ours" : Sample.opp) : "\(store.name(String(m.player?.dropFirst() ?? ""))), \(m.speed) km/h").small().minimumScaleFactor(0.8)
                    }.lineLimit(1).frame(width: 164, alignment: .leading).contentShape(.rect)
                }.buttonStyle(Press()).accessibilityElement(children: .combine)
            }
        } }.scrollIndicators(.hidden).scrollClipDisabled()
        }
    }
    private func key(_ t: String, _ c: Color) -> some View { HStack(spacing: 6) { Circle().fill(c).frame(width: 9, height: 9); Text(t) }.small() }
}

/// The match from left to right as hills: up is ours, down is theirs, flat is disputed. Never both at the same moment.
struct Owners: View {
    static let grey = Color(white: 0.34)
    static func colour(_ o: MatchData.Owner, _ them: Color) -> Color { o == .us ? Brand.cream : o == .them ? them : grey }
    let film: Film
    @Binding var drag: Double?
    var body: some View {
        GeometryReader { g in
            let w = g.size.width, len = film.d.length, x = (drag ?? film.now) / len * w
            ZStack(alignment: .leading) {
                strip.opacity(0.4)
                strip.mask(alignment: .leading) { Rectangle().frame(width: x) }
                Capsule().fill(Brand.orange).frame(width: 3).padding(.vertical, -5).offset(x: x - 1.5)
            }.contentShape(.rect)
                .gesture(DragGesture(minimumDistance: 8).onChanged { e in if drag != nil || abs(e.translation.width) > abs(e.translation.height) { drag = min(max(0, e.location.x / w), 1) * (len - 0.5) } }.onEnded { _ in if let t = drag { drag = nil; film.go(t) } })
                .simultaneousGesture(SpatialTapGesture().onEnded { film.go($0.location.x / w * len) })
        }.accessibilityElement().accessibilityLabel("Who had the ball over the whole match")
    }
    private var strip: some View {
        Canvas { c, s in
            let v = film.d.hills, y = s.height / 2, step = s.width / CGFloat(max(1, v.count))
            for (up, colour) in [(true, Brand.cream), (false, film.d.them)] {
                var line = Path(); line.move(to: CGPoint(x: 0, y: y))
                for (k, q) in v.enumerated() { line.addLine(to: CGPoint(x: (CGFloat(k) + 0.5) * step, y: y - CGFloat(up ? max(0, q) : min(0, q)) * (y - 3))) }
                line.addLine(to: CGPoint(x: s.width, y: y))
                c.fill(line, with: .color(colour.opacity(0.7)))
                c.stroke(line, with: .color(colour), style: StrokeStyle(lineWidth: 1.5, lineJoin: .round))
            }
            var half = Path(); let x = film.d.pause / film.d.length * s.width        // half-time
            half.move(to: CGPoint(x: x, y: 2)); half.addLine(to: CGPoint(x: x, y: s.height - 2))
            c.stroke(half, with: .color(.white.opacity(0.35)), style: StrokeStyle(lineWidth: 2.5, lineCap: .round, dash: [0.1, 12]))
            c.fill(Path(CGRect(x: 0, y: y - 0.5, width: s.width, height: 1)), with: .color(Owners.grey))
        }
    }
}

struct Pitch: View {
    var dots: [(CGPoint, CGFloat)] = []
    var heat: CGImage?
    var body: some View {
        Canvas { c, s in
            let edge = 0.4, k = s.width / (107 + edge * 2)           // the lines start and end with the text above
            c.scaleBy(x: k, y: k); c.translateBy(x: edge, y: edge)
            let field = Path(roundedRect: CGRect(x: 0, y: 0, width: 107, height: 72), cornerRadius: 4.2, style: .continuous)      // round corners, the owner's wish
            c.fill(field, with: .color(Brand.grass))      // the ground is the same shape as the line, so the corners are always the same curve
            if let heat { var h = c; h.clip(to: field); h.draw(Image(decorative: heat, scale: 1).interpolation(.high), in: CGRect(x: 0, y: 0, width: 107, height: 72)) }
            var p = field
            p.move(to: CGPoint(x: 53.5, y: 0)); p.addLine(to: CGPoint(x: 53.5, y: 72))
            p.addEllipse(in: CGRect(x: 44.35, y: 26.85, width: 18.3, height: 18.3))
            for (x, r) in [(0.0, 1.0), (107.0, -1.0)] {
                for (w, h) in [(16.5, 40.3), (5.5, 18.3)] { p.addRect(CGRect(x: r > 0 ? x : x - w, y: 36 - h / 2, width: w, height: h)) }
                let sx: Double = x + r * 11, a: Double = 53.05, mid: Double = r > 0 ? 0 : 180, ax: Double = sx + r * 5.5, ay: Double = r > 0 ? 28.69 : 43.31
                p.move(to: CGPoint(x: ax, y: ay))
                p.addArc(center: CGPoint(x: sx, y: 36), radius: 9.15, startAngle: .degrees(mid - a), endAngle: .degrees(mid + a), clockwise: false)
            }
            c.stroke(p, with: .color(.white.opacity(heat == nil ? 0.3 : 0.5)), lineWidth: 0.45)
            for (q, r) in dots { c.fill(Path(ellipseIn: CGRect(x: q.x - r, y: q.y - r, width: r * 2, height: r * 2)), with: .color(Brand.cream)) }
        }.aspectRatio(107.8 / 72.8, contentMode: .fit)
    }
}

/// A colour picture of where a player spent the time: blue is little, red is most.
@MainActor enum Heat {
    private static let steps: [(Double, [Double])] = [(0, [24, 40, 150]), (0.25, [0, 120, 230]), (0.45, [20, 195, 120]), (0.65, [245, 225, 50]), (0.83, [250, 125, 20]), (1, [225, 25, 30])]
    static let colours = steps.map { Color(red: $0.1[0] / 255, green: $0.1[1] / 255, blue: $0.1[2] / 255) }
    private static var kept: [String: CGImage] = [:]
    static func forget() { kept = [:] }
    static func of(_ p: MatchData.Player) -> CGImage? {
        if let i = kept[p.no] { return i }
        let i = draw(p.heat); kept[p.no] = i
        return i
    }
    private static func draw(_ v: [Int]) -> CGImage? {
        let w = 36, h = 24, k = 8
        guard v.count >= w * h else { return nil }
        var g = (-4...4).map { exp(-Double($0 * $0) / 3.645) }
        let sum = g.reduce(0, +); g = g.map { $0 / sum }
        func soft(_ v: [Double], _ dx: Int, _ dy: Int) -> [Double] {
            var o = [Double](repeating: 0, count: w * h)
            for y in 0..<h { for x in 0..<w { for i in -4...4 { let a = x + i * dx, b = y + i * dy; if a >= 0, a < w, b >= 0, b < h { o[y * w + x] += g[i + 4] * v[b * w + a] } } } }
            return o
        }
        let b = soft(soft(v.prefix(w * h).map(Double.init), 1, 0), 0, 1), top = max(0.0001, b.sorted()[Int(Double(b.count) * 0.985)])
        var px = [UInt8](repeating: 0, count: w * k * h * k * 4)
        for y in 0..<h * k { for x in 0..<w * k {
            let fx = min(max((Double(x) + 0.5) / Double(k) - 0.5, 0), Double(w) - 1.001), fy = min(max((Double(y) + 0.5) / Double(k) - 0.5, 0), Double(h) - 1.001)
            let i = Int(fx), j = Int(fy), a = fx - Double(i), c = fy - Double(j), n = j * w + i
            let up = b[n] * (1 - a) + b[n + 1] * a, down = b[n + w] * (1 - a) + b[n + w + 1] * a
            let t = pow(min(1, (up * (1 - c) + down * c) / top), 0.75), q = steps.firstIndex { t <= $0.0 } ?? 5, r = max(1, q)
            let u = (t - steps[r - 1].0) / (steps[r].0 - steps[r - 1].0), s = min(max((t - 0.06) / 0.34, 0), 1), alpha = 0.92 * s * s * (3 - 2 * s), o = ((h * k - 1 - y) * w * k + x) * 4      // the first row of the numbers is the side of the camera: it belongs at the bottom, like in the video
            for z in 0..<3 { px[o + z] = UInt8((steps[r - 1].1[z] + (steps[r].1[z] - steps[r - 1].1[z]) * u) * alpha) }
            px[o + 3] = UInt8(255 * alpha)
        } }
        guard let d = CGDataProvider(data: Data(px) as CFData) else { return nil }
        return CGImage(width: w * k, height: h * k, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * k * 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue), provider: d, decode: nil, shouldInterpolate: true, intent: .defaultIntent)
    }
}

/// The final score under the video: each team on its own colour, cut at the lean of our letters.
struct EndScore: View {
    let us: String, them: String, score: String, paint: Color
    private var n: [String] { score.components(separatedBy: "–") }
    var body: some View {
        HStack(spacing: 0) {
            HStack(spacing: 8) { Text(us).frame(maxWidth: .infinity, alignment: .leading); Mark(n.first ?? "", 36).fixedSize() }.padding(.leading, 16).padding(.trailing, 20).foregroundStyle(.black).frame(maxWidth: .infinity)
            HStack(spacing: 8) { Mark(n.last ?? "", 36).fixedSize(); Text(them).multilineTextAlignment(.trailing).frame(maxWidth: .infinity, alignment: .trailing) }.padding(.leading, 20).padding(.trailing, 16).foregroundStyle(.white).frame(maxWidth: .infinity)
        }.font(.head(15)).lineLimit(2).minimumScaleFactor(0.8).frame(height: 62)
            .background { Canvas { c, s in
                let lean = s.height * 0.249 / 2, m = s.width / 2, gap: CGFloat = 3
                c.fill(Path { p in p.addLines([CGPoint(x: 0, y: 0), CGPoint(x: m + lean - gap, y: 0), CGPoint(x: m - lean - gap, y: s.height), CGPoint(x: 0, y: s.height)]); p.closeSubpath() }, with: .color(Brand.cream))
                c.fill(Path { p in p.addLines([CGPoint(x: m + lean + gap, y: 0), CGPoint(x: s.width, y: 0), CGPoint(x: s.width, y: s.height), CGPoint(x: m - lean + gap, y: s.height)]); p.closeSubpath() }, with: .color(paint))
            } }.clipShape(.rect(cornerRadius: Brand.r2))
    }
}
