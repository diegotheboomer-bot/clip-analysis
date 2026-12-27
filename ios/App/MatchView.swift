import SwiftUI

struct MatchView: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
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
    let start: Double?
    private var d: MatchData { film.d }

    init(_ s: Store, tab: Int = 0, start: Double? = nil) { _film = State(initialValue: Film(s)); _tab = State(initialValue: tab); self.start = start }

    var body: some View {
        let big = tall == .compact
        VStack(spacing: 0) {
            PlayerView(film: film, big: big, back: { dismiss() }, turn: { Turn.to(big ? .portrait : .landscapeRight) }, drag: $drag)
                .aspectRatio(big ? nil : 16 / 9, contentMode: .fit).ignoresSafeArea(edges: big ? .all : [])
            if !big {
                ScrollView {
                    VStack(alignment: .leading, spacing: 0) {
                        HStack { Text(Sample.opp); Spacer(); Text(Sample.score) }.font(.title2.bold())
                        Text(Sample.day).small().padding(.top, 2)
                        switch tab { case 0: watch; case 1: team; default: people }
                    }.padding(Brand.side).padding(.top, 2)
                }.scrollIndicators(.hidden)
                .safeAreaInset(edge: .bottom) { Bar(names: ["Watch", "Team", "Players"], at: $tab).padding(.horizontal, Brand.side).padding(.bottom, 4) }
            }
        }
        .background(Brand.back.ignoresSafeArea()).statusBarHidden(big).persistentSystemOverlays(big ? .hidden : .automatic)
        .onAppear { Turn.mask = .allButUpsideDown; film.open(at: start); if start != nil { film.play(true) } }
        .onDisappear { film.close(); Turn.to(.portrait) }
        .onReceive(NotificationCenter.default.publisher(for: UIDevice.orientationDidChangeNotification)) { _ in      // after the full screen button, turning the phone works again
            let o = UIDevice.current.orientation
            if big ? o.isLandscape : o == .portrait { Turn.mask = .allButUpsideDown }
        }
        .onChange(of: tab) { if tab != 2, sel == "?" { sel = "20"; film.pick = nil } }
        .onReceive(NotificationCenter.default.publisher(for: UIApplication.willResignActiveNotification)) { _ in film.play(false) }
        .overlay(alignment: .bottom) { ToastView().padding(.bottom, big ? 20 : 84) }
    }

    // MARK: Watch
    @ViewBuilder private var watch: some View {
        HStack { Text("Who had the ball").font(.title3.bold()); Spacer(); key("Us", .white); key("Them", d.them) }.padding(.top, 22)
        Wave(film: film, drag: $drag).frame(height: 84).padding(.top, 8)
        Text("Moments").font(.title3.bold()).padding(.top, 22).padding(.bottom, 12)
        VStack(spacing: 8) {
            ForEach(d.moments) { m in
                let on = film.now >= m.t - 5 && film.now < m.t + 9
                Button { film.pick = m.player; film.go(m.t - (m.shot ? 5 : 2)); film.play(true) } label: {
                    HStack(spacing: 14) {
                        Pic(name: m.img).frame(width: 107, height: 60).clipShape(.rect(cornerRadius: 13))
                        VStack(alignment: .leading, spacing: 1) { Text(m.shot ? "Shot" : "Fast run").fontWeight(.semibold); Text(m.shot ? (m.us ? "Ours" : Sample.opp) : "\(store.name(String(m.player?.dropFirst() ?? ""))), \(m.speed) km/h").small().lineLimit(1).minimumScaleFactor(0.8) }
                        Spacer(); Text(clock(m.t)).fontWeight(.semibold).monospacedDigit()
                    }.padding(8).padding(.trailing, 8).background(on ? Color(white: 0.16) : Brand.card, in: .rect(cornerRadius: 20))
                }.buttonStyle(Press())
            }
        }
    }
    private func key(_ t: String, _ c: Color) -> some View { HStack(spacing: 6) { Circle().fill(c).frame(width: 9, height: 9); Text(t) }.small().padding(.leading, 8) }

    // MARK: Team
    @ViewBuilder private var team: some View {
        let us = Int((d.share * 100).rounded())
        VStack(spacing: 14) {
            HStack(alignment: .firstTextBaseline) { Text("\(us)%").font(.system(size: 44, weight: .bold)); Spacer(); Text("Ball").foregroundStyle(Brand.mute); Spacer(); Text("\(100 - us)%").font(.system(size: 44, weight: .bold)).foregroundStyle(d.them) }
            GeometryReader { g in HStack(spacing: 4) { Capsule().fill(.white).frame(width: (g.size.width - 4) * d.share); Capsule().fill(d.them) } }.frame(height: 10).padding(.bottom, 4)
            ForEach([("Passes found", "pass"), ("Balls won", "won"), ("Shots found", "shot")], id: \.1) { t, k in
                HStack { Text("\(d.count[k + "A"] ?? 0)").frame(width: 60, alignment: .leading); Spacer(); Text(t).fontWeight(.regular).foregroundStyle(Brand.mute); Spacer(); Text("\(d.count[k + "B"] ?? 0)").foregroundStyle(d.them).frame(width: 60, alignment: .trailing) }.fontWeight(.semibold)
            }
        }.padding(16).card().padding(.top, 18)
        Text("How we stood").font(.title3.bold()).padding(.top, 24)
        Pitch(dots: d.shape.map { ($0, 1.9) }).padding(.top, 12).accessibilityLabel("Average places of our outfield players in the first half")
        Text("First half, average places. We attack to the right.").small().padding(.top, 10)
    }

    // MARK: Players
    @ViewBuilder private var people: some View {
        ScrollView(.horizontal) {
            HStack(spacing: 8) {
                ForEach(["?"] + d.players.map(\.no), id: \.self) { n in
                    Button { sel = n; if n == "?" { left = nil; next() } else { quiz = nil; film.pick = "A" + n } } label: { Text(n).font(.body.bold()).frame(width: 48, height: 48).foregroundStyle(sel == n ? .black : .white).background(sel == n ? .white : Brand.card2, in: .circle) }
                        .buttonStyle(Press()).accessibilityLabel(n == "?" ? "Number not read" : "Number \(n)").accessibilityAddTraits(sel == n ? .isSelected : [])
                }
            }.padding(.horizontal, Brand.side)
        }.scrollIndicators(.hidden).padding(.horizontal, -Brand.side).padding(.top, 18)
        if sel == "?" {
            Text("Who has the ring?").font(.title3.bold()).padding(.top, 20)
            Text(ask).small().padding(.top, 3)
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 8), count: 6), spacing: 8) {
                ForEach(d.players, id: \.no) { p in
                    Button { guard let q = quiz else { return }; store.s.named.append(.init(slot: q.s, a: q.a, b: q.b, id: "A" + p.no)); store.say("Saved as number \(p.no)"); next() } label: { Text(p.no).font(.body.weight(.semibold)).frame(maxWidth: .infinity).frame(height: 50).background(Brand.card2, in: .rect(cornerRadius: 16)) }.buttonStyle(Press()).accessibilityLabel("Number \(p.no)")
                }
            }.padding(.vertical, 14)
            WideButton(title: "Skip this one") { next() }
        } else if let p = d.players.first(where: { $0.no == sel }) {
            @Bindable var st = store
            HStack { TextField("Add a name", text: Binding(get: { st.s.names[sel] ?? "" }, set: { st.s.names[sel] = $0 })).font(.title2.bold()).submitLabel(.done).autocorrectionDisabled(); Text("Number \(sel)").small() }.frame(height: 44).padding(.top, 14)
            WideButton(title: "See in the video", icon: "play.fill", fill: .white, ink: .black) {
                guard !p.views.isEmpty else { return }
                let k = ((seenAt[sel] ?? -1) + 1) % p.views.count; seenAt[sel] = k; film.pick = "A" + sel; film.go(p.views[k] - 1); film.play(true)
            }
            Pitch(dots: heat(p.heat)).padding(.top, 8).accessibilityLabel("Where this player was, bigger dots mean more time")
            HStack(spacing: 8) { fact(String(format: "%.1f", p.km), "km covered"); fact(p.top > 0 ? "\(Int(p.top.rounded()))" : "–", "km/h top"); fact("\(p.minutes)", "min tracked") }.padding(.top, 8)
        }
    }
    private func fact(_ v: String, _ t: String) -> some View { VStack(alignment: .leading, spacing: 2) { Text(v).font(.title.bold()); Text(t).small().lineLimit(1).minimumScaleFactor(0.8) }.frame(maxWidth: .infinity, alignment: .leading).padding(14).card() }
    private func heat(_ v: [Int]) -> [(CGPoint, CGFloat)] {
        guard v.count >= 864 else { return [] }
        let m = Double(max(1, v.sorted(by: >)[11])); var o: [(CGPoint, CGFloat)] = []
        for y in stride(from: 0, to: 24, by: 2) { for x in stride(from: 0, to: 36, by: 2) {
            let q = Double(v[y * 36 + x] + v[y * 36 + x + 1] + v[y * 36 + 36 + x] + v[y * 36 + 37 + x]), r = pow(min(1, q / (m * 3.2)), 0.8) * 2.5
            if r > 0.3 { o.append((CGPoint(x: x * 3 + 3, y: y * 3 + 3), r)) }
        } }
        return o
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

struct Wave: View {
    let film: Film
    @Binding var drag: Double?
    var body: some View {
        GeometryReader { g in
            let w = g.size.width, len = film.d.length, x = (drag ?? film.now) / len * w
            ZStack(alignment: .leading) {
                bars.opacity(0.32)
                bars.mask(alignment: .leading) { Rectangle().frame(width: x) }
                Capsule().fill(.white).frame(width: 2).offset(x: x - 1)
            }.contentShape(.rect)
                .gesture(DragGesture(minimumDistance: 8).onChanged { e in if drag != nil || abs(e.translation.width) > abs(e.translation.height) { drag = min(max(0, e.location.x / w), 1) * (len - 0.5) } }.onEnded { _ in if let t = drag { drag = nil; film.go(t) } })
                .simultaneousGesture(SpatialTapGesture().onEnded { film.go($0.location.x / w * len) })
        }.accessibilityElement().accessibilityLabel("Our spells on the ball point up, theirs point down")
    }
    private var bars: some View {
        Canvas { c, s in
            let v = film.d.wave, step = s.width / CGFloat(v.count), y = s.height / 2, st = StrokeStyle(lineWidth: 3.4, lineCap: .round)
            for (up, color) in [(true, Color.white), (false, film.d.them)] {
                var p = Path()
                for (k, q) in v.enumerated() { let x = (CGFloat(k) + 0.5) * step; p.move(to: CGPoint(x: x, y: y)); p.addLine(to: CGPoint(x: x, y: y + (up ? -1 : 1) * (3 + min(1, up ? q.us : q.them) * (y - 6)))) }
                c.stroke(p, with: .color(color), style: st)
            }
        }
    }
}

struct Pitch: View {
    let dots: [(CGPoint, CGFloat)]
    var body: some View {
        Canvas { c, s in
            c.scaleBy(x: s.width / 107, y: s.height / 72)
            var p = Path(CGRect(x: 0.5, y: 0.5, width: 106, height: 71))
            for (a, b) in [((53.5, 0.5), (53.5, 71.5))] { p.move(to: CGPoint(x: a.0, y: a.1)); p.addLine(to: CGPoint(x: b.0, y: b.1)) }
            for r in [CGRect(x: 0.5, y: 16, width: 16.5, height: 40), CGRect(x: 90, y: 16, width: 16.5, height: 40), CGRect(x: 0.5, y: 27, width: 5.5, height: 18), CGRect(x: 101, y: 27, width: 5.5, height: 18)] { p.addRect(r) }
            p.addEllipse(in: CGRect(x: 44.4, y: 26.9, width: 18.2, height: 18.2))
            c.stroke(p, with: .color(.white.opacity(0.26)), lineWidth: 0.45)
            for (q, r) in dots { c.fill(Path(ellipseIn: CGRect(x: q.x - r, y: q.y - r, width: r * 2, height: r * 2)), with: .color(.white)) }
        }.aspectRatio(107 / 72, contentMode: .fit).background(Brand.card).clipShape(.rect(cornerRadius: 22))
    }
}

/// A floating glass bar with one sliding highlight.
struct Bar: View {
    let names: [String]
    @Binding var at: Int
    var body: some View {
        HStack(spacing: 0) { ForEach(names.indices, id: \.self) { i in Button { withAnimation(.spring(duration: 0.4, bounce: 0.25)) { at = i } } label: { Text(names[i]).fontWeight(.semibold).frame(maxWidth: .infinity, maxHeight: .infinity).contentShape(.rect) }.buttonStyle(.plain).accessibilityAddTraits(at == i ? .isSelected : []) } }
            .background { GeometryReader { g in Capsule().fill(.white.opacity(0.17)).frame(width: g.size.width / CGFloat(names.count)).offset(x: g.size.width / CGFloat(names.count) * CGFloat(at)) } }
            .padding(5).frame(height: 60).glassEffect(.regular.interactive()).sensoryFeedback(.selection, trigger: at)
    }
}
