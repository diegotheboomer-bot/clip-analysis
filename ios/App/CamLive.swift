import SwiftUI

/// Filming with the Hauk Cam: the camera stands on its tripod, the phone stays upright in the hand and only steers.
/// Until the camera is connected this is a practice page: a piece of an older match, and nothing is sent anywhere.
struct CamLive: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    struct Goal: Identifiable { let id = UUID(); let ours: Bool; var no = "" }
    @State private var began: Date?
    @State private var goals: [Goal] = []
    @State private var ask = false
    @State private var part = 0             // 0 first half, 1 half-time, 2 second half
    @State private var hauk = true
    @State private var tube = true
    @State private var count = true         // keep the score
    @State private var only = false         // recording, nobody watches live
    @State private var end = false
    @State private var who = Who.link
    @State private var pick = false
    private var them: String { store.team.planned.first?.opp ?? "Westgate" }
    private func n(_ ours: Bool) -> Int { goals.filter { $0.ours == ours }.count }

    var body: some View {
        VStack(spacing: 0) {
            top.padding(.horizontal, Brand.side).padding(.bottom, 10)
            Loop().aspectRatio(16 / 9, contentMode: .fit).accessibilityLabel("Camera picture, a sample")
            Group { if began == nil { before } else if ask { scorer } else { during } }.frame(maxHeight: .infinity, alignment: .top)
        }
        .background(Brand.back.ignoresSafeArea()).animation(.snappy, value: ask)
        .alert("End the match?", isPresented: $end) { Button("End it", role: .destructive) { dismiss() }; Button("Keep going", role: .cancel) {} } message: { Text("This is only practice, nothing was sent or kept.") }
        .onAppear { let k = UserDefaults.standard.integer(forKey: "camlive"); if k > 1 { began = .now.addingTimeInterval(-1421); goals = [Goal(ours: true), Goal(ours: false), Goal(ours: true)] }; if k == 3 { ask = true } }      // for the pictures of the build
    }

    private var top: some View {
        HStack(spacing: 10) {
            if let began { TimelineView(.periodic(from: began, by: 1)) { t in LiveTag(text: (only ? "Rec " : "Live ") + clock(max(0, t.date.timeIntervalSince(began)))) }.padding(.leading, 4) } else { RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            if began != nil, !only { Eyes(n: 24, always: true).padding(.leading, 6) }
            Spacer()
            Text("Practice").font(.text(15, "SemiBold")).padding(.horizontal, 16).frame(height: 44).background(Brand.card2, in: .capsule)
        }.frame(height: 48)
    }

    private var before: some View {
        VStack(alignment: .leading, spacing: 0) {
            VStack(alignment: .leading, spacing: -3) { Mark(store.c.name, 26); Mark("v " + them, 26) }.minimumScaleFactor(0.6).padding(.top, 18)
            VStack(spacing: 0) {
                Button { pick = true } label: { HStack(spacing: 14) { Tile(icon: who.icon, on: true); VStack(alignment: .leading, spacing: 1) { Text(who.name).font(.head(17)); Text(who.note).small() }.lineLimit(1); Spacer(minLength: 4); Image(systemName: "chevron.right").font(.footnote.weight(.bold)).foregroundStyle(Brand.mute) }.frame(height: 64).contentShape(.rect) }.buttonStyle(Whole()).accessibilityHint("Change who can watch")
                choice("Live on Hauk", "In the app and on our website", $hauk)
                choice("Live on YouTube", who == .team ? "Not possible for only the team" : "On the channel of your club", Binding(get: { tube && who != .team }, set: { tube = $0 })).disabled(who == .team).opacity(who == .team ? 0.45 : 1)
                choice("Keep the score", "You tap the goals", $count)
            }.padding(.top, 8)
            Spacer(minLength: 10)
            if hauk || tube && who != .team { Button { only = false; began = .now } label: { Mark("Go live", 27).foregroundStyle(Brand.cream).frame(maxWidth: .infinity).frame(height: 84).background(Brand.orange, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()) }
            Button { only = true; began = .now } label: { Text("Only record").font(.head(16)).foregroundStyle(Brand.mute).frame(maxWidth: .infinity, minHeight: 56) }.buttonStyle(Whole())
        }.padding(.horizontal, Brand.side)
            .sheet(isPresented: $pick) { NavigationStack { Form { Section { WhoRows(who: $who) } footer: { Text(who.says(store.team)) } }.navigationTitle("Who can watch").navigationBarTitleDisplayMode(.inline).toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { pick = false } } } }.presentationDetents([.medium]) }
    }
    private func choice(_ a: String, _ b: String, _ on: Binding<Bool>) -> some View {
        Toggle(isOn: on) { VStack(alignment: .leading, spacing: 1) { Text(a).font(.head(17)); Text(b).small() }.lineLimit(1) }.tint(Brand.orange).frame(height: 64)
    }

    private var during: some View {
        VStack(spacing: 14) {
            if count {
                HStack(spacing: 8) { side(store.c.name, Club.colours[min(max(store.c.colour, 0), Club.colours.count - 1)], .leading); Mark("\(n(true))–\(n(false))", 52).fixedSize().padding(.horizontal, 6); side(them, MatchData.shared.them, .trailing) }.frame(height: 78)
                HStack(spacing: 14) { goal(true); goal(false) }.frame(minHeight: 96, maxHeight: 146)
            } else if let began {
                TimelineView(.periodic(from: began, by: 1)) { t in Mark(clock(max(0, t.date.timeIntervalSince(began))), 58) }.padding(.top, 24)
                Text("\(store.c.name) v \(them)").small().padding(.bottom, 10)
            }
            if part < 2 { plain(part == 0 ? "Half-time" : "Start the second half") { part += 1 } }
            if !count { plain("Show the score") { count = true } }
            Spacer(minLength: 0)
            Button { end = true } label: { Text("End match").font(.head(18)).frame(maxWidth: .infinity).frame(height: 62).overlay { RoundedRectangle(cornerRadius: Brand.r).strokeBorder(Color(white: 0.32), lineWidth: 2) }.contentShape(.rect) }.buttonStyle(Press())
        }.padding(.horizontal, Brand.side).padding(.top, 14).padding(.bottom, 12)
    }
    private func plain(_ t: String, _ act: @escaping () -> Void) -> some View { Button { withAnimation(.snappy) { act() } } label: { Text(t).font(.head(18)).frame(maxWidth: .infinity).frame(height: 62).background(Brand.card2, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()) }
    private func side(_ t: String, _ c: Color, _ a: HorizontalAlignment) -> some View {
        VStack(alignment: a, spacing: 8) { Capsule().fill(c).frame(width: 34, height: 6); Text(short(t)).font(.head(16)).lineLimit(1).minimumScaleFactor(0.7) }.frame(maxWidth: .infinity, alignment: a == .leading ? .leading : .trailing)
    }
    private func short(_ t: String) -> String { t.split(separator: " ").first.map(String.init) ?? t }
    /// One large button for each team, ours is the light one. The strip below has the colour of the shirts.
    private func goal(_ ours: Bool) -> some View {
        Button { goals.append(Goal(ours: ours)); ask = true } label: {
            VStack(spacing: 6) { Mark("+ Goal", 26); Text(short(ours ? store.c.name : them)).font(.head(16)) }.foregroundStyle(ours ? Color.black : Brand.cream).frame(maxWidth: .infinity, maxHeight: .infinity)
                .background { Rectangle().fill(ours ? Brand.cream : Brand.card2).overlay(alignment: .bottom) { Rectangle().fill(ours ? Color(white: 0.6) : MatchData.shared.them).frame(height: 9) } }.clipShape(.rect(cornerRadius: Brand.r))
        }.buttonStyle(Press()).accessibilityLabel("Goal \(ours ? store.c.name : them)").sensoryFeedback(.success, trigger: n(ours))
    }

    /// Right after a goal: the number, or a goal taken back.
    private var scorer: some View {
        let ours = goals.last?.ours == true, l = store.team.squad.filter { !$0.no.isEmpty }
        return VStack(alignment: .leading, spacing: 16) {
            HStack { Mark(ours ? "Who scored?" : "Goal", 24); Spacer(); Mark("\(n(true))–\(n(false))", 30) }
            if ours {
                ScrollView { LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 10), count: 4), spacing: 10) {
                    ForEach(l) { s in Button { if !goals.isEmpty { goals[goals.count - 1].no = s.no }; ask = false } label: { Mark(s.no, 24).fixedSize().frame(maxWidth: .infinity).frame(height: 66).background(Brand.card2, in: .rect(cornerRadius: Brand.r2)) }.buttonStyle(Press()).accessibilityLabel("Number \(s.no) scored") }
                } }.scrollIndicators(.hidden)
            } else { Text("For \(them).").small(); Spacer(minLength: 0) }
            HStack(spacing: 12) {
                Button { _ = goals.popLast(); ask = false } label: { Text("Undo goal").font(.head(17)).frame(maxWidth: .infinity).frame(height: 62).overlay { RoundedRectangle(cornerRadius: Brand.r).strokeBorder(Color(white: 0.36), lineWidth: 2) }.contentShape(.rect) }.buttonStyle(Press())
                Button { ask = false } label: { Text(ours ? "Skip" : "Done").font(.head(17)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 62).background(Brand.cream, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press())
            }
        }.padding(.horizontal, Brand.side).padding(.top, 20).padding(.bottom, 12).frame(maxHeight: .infinity).background(Brand.card)
    }
}
