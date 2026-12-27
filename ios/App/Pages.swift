import AVKit
import SwiftUI

struct MatchesPage: View {
    @Environment(Store.self) private var store
    let open: () -> Void
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    if !Sample.t.news.isEmpty { Text(Sample.t.news).fontWeight(.semibold).frame(maxWidth: .infinity, alignment: .leading).padding(16).card().padding(.bottom, 14) }
                    Button(action: open) {
                        Pic(name: "last2.webp").frame(height: 290).overlay(alignment: .bottom) {
                            HStack(spacing: 12) {
                                VStack(alignment: .leading) { Text(Sample.opp).font(.headline); Text(Sample.day).font(.subheadline).foregroundStyle(.white.opacity(0.85)) }
                                Spacer(); Text(Sample.score).font(.title2.bold()); Image(systemName: "play.fill").font(.title3).foregroundStyle(.black).frame(width: 50, height: 50).background(.white, in: .circle)
                            }.padding(.leading, 18).padding(.trailing, 10).frame(height: 70).glassEffect(in: .capsule).padding(10)
                        }.clipShape(.rect(cornerRadius: 30))
                    }.buttonStyle(Press()).accessibilityLabel("Play \(Sample.opp), \(Sample.score)")
                    Text("Earlier").font(.title3.bold()).padding(.top, 28).padding(.bottom, 12)
                    LazyVGrid(columns: [GridItem(.flexible(), spacing: 12), GridItem(.flexible())], spacing: 18) {
                        ForEach(Sample.t.earlier) { m in
                            Button { store.say("Sample, only the top match has video") } label: {
                                VStack(alignment: .leading, spacing: 2) {
                                    Pic(name: m.img).frame(height: 108).clipShape(.rect(cornerRadius: 18)).padding(.bottom, 6)
                                    HStack { Text(m.opp).lineLimit(1); Spacer(); Text(m.score) }.fontWeight(.semibold)
                                    Text(m.day).small()
                                }
                            }.buttonStyle(Press())
                        }
                    }
                    Text(Sample.t.foot).small().padding(.top, 28)
                }.padding(.horizontal, Brand.side).padding(.bottom, 24)
            }.scrollIndicators(.hidden).background(Brand.back).navigationTitle("Matches")
        }
    }
}

struct TeamPage: View {
    @Environment(Store.self) private var store
    var body: some View {
        @Bindable var st = store
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    if store.s.ask {
                        VStack(alignment: .leading, spacing: 2) {
                            Text("Maya Lindqvist wants to join").fontWeight(.semibold); Text("Parent of number 82").small()
                            HStack(spacing: 8) { WideButton(title: "Not now") { withAnimation { store.s.ask = false } }; WideButton(title: "Let in", fill: .white, ink: .black) { withAnimation { store.s.ask = false }; store.say("Maya can watch now") } }.padding(.top, 14)
                        }.padding(16).card().padding(.bottom, 26)
                    }
                    Text("Squad").font(.title3.bold()).padding(.bottom, 6)
                    ForEach(st.s.names.keys.sorted { $0 == "GK" || ($1 != "GK" && Int($0) ?? 0 < Int($1) ?? 0) }, id: \.self) { n in
                        HStack(spacing: 14) {
                            Text(n).font(.body.bold()).frame(width: 44, height: 44).background(Brand.card2, in: .circle)
                            TextField("Add a name", text: Binding(get: { st.s.names[n] ?? "" }, set: { st.s.names[n] = $0 })).submitLabel(.done).autocorrectionDisabled().accessibilityLabel("Name of number \(n)")
                            Image(systemName: "pencil").foregroundStyle(Brand.mute).accessibilityHidden(true)
                        }.frame(height: 62)
                    }
                }.padding(.horizontal, Brand.side).padding(.bottom, 24)
            }.scrollIndicators(.hidden).scrollDismissesKeyboard(.interactively).background(Brand.back).navigationTitle("Team")
                .toolbar { ShareLink(item: URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/join.html")!) { Text("Invite").fontWeight(.semibold) } }
        }
    }
}

struct CameraPage: View {
    @Environment(Store.self) private var store
    @State private var peek = false
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 12) {
                    ZStack(alignment: .bottomTrailing) {
                        if peek { Loop() } else { Color.black.overlay(alignment: .top) { Image(uiImage: Pic.load("cam.webp")).resizable().scaledToFit() }.accessibilityLabel("The camera") }
                        if !store.off { Button { withAnimation { peek.toggle() } } label: { Text(peek ? "Show camera" : "Check picture").fontWeight(.semibold).padding(.horizontal, 18).frame(height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive()).padding(10) }
                    }.frame(height: 214).clipShape(.rect(cornerRadius: 28))
                    HStack(spacing: 12) { gauge("Battery", "82%", 0.82); gauge("Room to record", "2 h 40", 0.88) }
                    VStack(spacing: 0) { row("Internet", "Phone hotspot"); Divider(); row("Heat", "Normal"); Divider(); row("Last match", store.upload) }.padding(.horizontal, 16).card()
                    WideButton(title: store.off ? "Switch on again" : "Save and switch off") { withAnimation { store.off.toggle(); peek = false }; store.say(store.off ? "Now press the button out" : "Camera is ready") }
                    Text("Demo. No camera is connected yet, so these numbers are samples.").small().frame(maxWidth: .infinity, alignment: .leading).padding(.top, 12)
                }.padding(.horizontal, Brand.side).padding(.bottom, 24)
            }.scrollIndicators(.hidden).background(Brand.back).navigationTitle("Camera")
                .toolbar { ToolbarItem { HStack(spacing: 8) { Circle().fill(store.off ? .gray : .green).frame(width: 9, height: 9); Text(store.off ? "Off" : "Ready").fontWeight(.semibold) }.padding(.horizontal, 6) } }
        }
    }
    private func gauge(_ t: String, _ v: String, _ p: Double) -> some View { VStack(alignment: .leading, spacing: 4) { Text(t).small(); Text(v).font(.title.bold()); GeometryReader { g in Capsule().fill(Color(white: 0.18)).overlay(alignment: .leading) { Capsule().fill(.white).frame(width: g.size.width * p) } }.frame(height: 6).padding(.top, 6) }.frame(maxWidth: .infinity, alignment: .leading).padding(16).card() }
    private func row(_ a: String, _ b: String) -> some View { HStack { Text(a); Spacer(); Text(b).foregroundStyle(Brand.mute) }.frame(height: 54) }
}

/// A short piece of the follow camera, again and again.
struct Loop: View {
    @State private var p = AVQueuePlayer()
    @State private var l: AVPlayerLooper?
    var body: some View { VideoLayer(player: p).background(.black).onAppear { p.isMuted = true; l = AVPlayerLooper(player: p, templateItem: AVPlayerItem(url: Brand.videos.appending(path: "v2/follow_003.mp4"))); p.play() }.onDisappear { p.pause() } }
}

struct GoLiveSheet: View {
    @Environment(Store.self) private var store
    @State private var who = 0
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { Text("Go live").font(.title.bold()); Spacer(); Button { store.sheet = false } label: { Image(systemName: "xmark").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Close") }
            VStack(spacing: 0) { row("Match", Sample.next); Divider(); row("Camera", store.off ? "Off" : "Ready, 82%") }.padding(.horizontal, 16).background(.black.opacity(0.25), in: .rect(cornerRadius: 22)).padding(.top, 14)
            Text("Who can watch").fontWeight(.semibold).padding(.top, 22).padding(.bottom, 10)
            Picker("Who can watch", selection: $who) { Text("Everyone").tag(0); Text("With the link").tag(1) }.pickerStyle(.segmented).controlSize(.large)
            Text(who == 0 ? "Shows on your YouTube channel and club page." : "Only people you send the link to can watch.").font(.subheadline).foregroundStyle(.secondary).padding(.top, 10)
            Spacer(minLength: 20)
            WideButton(title: "Go live", icon: "dot.radiowaves.left.and.right", fill: Brand.orange) { if store.off { store.say("Switch the camera on first") } else { store.sheet = false; Task { try? await Task.sleep(for: .milliseconds(450)); store.live = true } } }
        }.padding(22).presentationDetents([.height(430)]).presentationDragIndicator(.hidden)
    }
    private func row(_ a: String, _ b: String) -> some View { HStack { Text(a).foregroundStyle(.secondary); Spacer(); Text(b).fontWeight(.semibold) }.frame(height: 54) }
}

/// The match being sent. It rolls from start to end: no score, half-time or marks.
struct LivePage: View {
    @Environment(Store.self) private var store
    @State private var since = Date.now
    @State private var end = false
    var body: some View {
        ZStack {
            Pic(name: "last2.webp").blur(radius: 50).overlay(.black.opacity(0.5)).ignoresSafeArea()
            VStack(spacing: 0) {
                HStack {
                    TimelineView(.periodic(from: since, by: 1)) { t in HStack(spacing: 9) { Circle().fill(Brand.orange).frame(width: 10, height: 10); Text("Live \(clock(t.date.timeIntervalSince(since)))").monospacedDigit().fontWeight(.semibold) }.padding(.horizontal, 18).frame(height: 44).glassEffect() }
                    Spacer()
                    ShareLink(item: URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/dashboard.html#club/u13")!) { Image(systemName: "square.and.arrow.up").font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel("Share the live link")
                }.padding(.horizontal, Brand.side)
                Spacer()
                Text("Northvale\n\(Sample.next)").font(.title.bold()).multilineTextAlignment(.center).padding(.bottom, 24)
                Loop().aspectRatio(16 / 9, contentMode: .fit)
                Text("The camera follows the game by itself.\nYou can put your phone away.").font(.subheadline).multilineTextAlignment(.center).padding(.top, 16)
                Text("Demo, nothing is really sent.").small().padding(.top, 8)
                Spacer()
                HStack { fact("82%", "Battery"); fact("Good", "Internet"); fact("Normal", "Heat") }.frame(height: 76).glassEffect(in: .rect(cornerRadius: 26)).padding(.horizontal, Brand.side)
                HStack(spacing: 12) {
                    big(end ? "Keep going" : store.mic ? "Sound on" : "Sound off", end ? nil : store.mic ? "mic.fill" : "mic.slash.fill", false) { if end { end = false } else { store.mic.toggle() } }
                    big(end ? "Yes, end it" : "End match", end ? nil : "stop.fill", true) { if end { store.live = false; store.upload = "Uploading, 4%"; store.say("Saved. Uploading now") } else { end = true } }
                }.padding(.horizontal, Brand.side).padding(.top, 12)
            }.padding(.vertical, 6)
        }.onAppear { since = .now; UIApplication.shared.isIdleTimerDisabled = true }.onDisappear { UIApplication.shared.isIdleTimerDisabled = false }
    }
    private func fact(_ v: String, _ t: String) -> some View { VStack { Text(v).font(.headline); Text(t).font(.subheadline).foregroundStyle(.white.opacity(0.8)) }.frame(maxWidth: .infinity) }
    @ViewBuilder private func big(_ t: String, _ i: String?, _ white: Bool, _ act: @escaping () -> Void) -> some View {
        let l = HStack(spacing: 8) { if let i { Image(systemName: i) }; Text(t) }.font(.body.weight(.semibold)).frame(maxWidth: .infinity).frame(height: 60)
        if white { Button { withAnimation(.snappy) { act() } } label: { l.foregroundStyle(.black).background(.white, in: .capsule) }.buttonStyle(Press()) } else { Button { withAnimation(.snappy) { act() } } label: { l }.buttonStyle(Whole()).glassEffect(.regular.interactive()) }
    }
}

struct ToastView: View {
    @Environment(Store.self) private var store
    var body: some View { ZStack { if !store.toast.isEmpty { Text(store.toast).font(.subheadline.weight(.semibold)).padding(.horizontal, 20).frame(height: 46).glassEffect().transition(.opacity.combined(with: .move(edge: .bottom))) } }.animation(.snappy, value: store.toast).allowsHitTesting(false) }
}
