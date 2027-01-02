import SwiftUI

/// The top of a page: title and round buttons on one line, the page scrolls away softly under it.
struct Page<T: View, C: View>: View {
    let title: String
    var teams = false        // the club and the team in place of the title
    var hero = false         // the page starts with a large picture that goes up behind the title
    var low: CGFloat = 440   // how far down the light goes
    @ViewBuilder let side: T
    @ViewBuilder let content: C
    @State private var down: CGFloat = 0
    var body: some View {
        ScrollView { VStack(alignment: .leading, spacing: 0) { content }.frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal, Brand.side).padding(.top, 6).padding(.bottom, 24) }
            .defaultScrollAnchor(UserDefaults.standard.bool(forKey: "low") ? .bottom : nil)      // the build takes a picture of the lower half too
            .scrollIndicators(.hidden).scrollDismissesKeyboard(.interactively)
            .onScrollGeometryChange(for: CGFloat.self) { g in (min(max((g.contentOffset.y + g.contentInsets.top) / 120, 0), 1) * 20).rounded() / 20 } action: { _, v in down = v }
            .safeAreaBar(edge: .top) {
                HStack(spacing: 10) { if teams { TeamHead() } else { Text(title).font(.head(30)).lineLimit(1).minimumScaleFactor(0.6).accessibilityAddTraits(.isHeader) }; Spacer(minLength: 4); side }.frame(height: 50).padding(.horizontal, Brand.side).padding(.bottom, 8)
                .background { Glow(tall: low).mask { VStack(spacing: 0) { Color.black; LinearGradient(colors: [.black, .clear], startPoint: .top, endPoint: .bottom).frame(height: 14) } }.padding(.bottom, -14).opacity(hero ? down : 1).ignoresSafeArea().allowsHitTesting(false) }      // nothing shows through behind the title
            }
            .background { Glow(tall: low).ignoresSafeArea() }
    }
}

/// The light over the pitch at the top of every page, going into the dark.
struct Glow: View {
    var tall: CGFloat = 440
    var body: some View {
        Brand.back.overlay(alignment: .top) {
            ZStack {
                LinearGradient(stops: [.init(color: Color(red: 0.20, green: 0.27, blue: 0.16), location: 0), .init(color: Color(red: 0.13, green: 0.19, blue: 0.11), location: 0.45), .init(color: Brand.back, location: 1)], startPoint: .top, endPoint: .bottom)
                RadialGradient(colors: [Color(red: 0.40, green: 0.45, blue: 0.50).opacity(0.75), .clear], center: .topTrailing, startRadius: 0, endRadius: tall * 0.6)
            }.frame(height: tall)
        }.clipped().accessibilityHidden(true)
    }
}

/// The club and the team. A tap changes the team, and that counts for every page.
struct TeamHead: View {
    @Environment(Store.self) private var store
    var body: some View {
        let many = store.c.teams.count > 1
        Menu {
            ForEach(store.c.teams) { t in Button { withAnimation(.snappy) { store.c.cur = t.id } } label: { if store.team.id == t.id { Label(t.name, systemImage: "checkmark") } else { Text(t.name) } } }
        } label: {
            HStack(spacing: 11) {
                Crest(size: 42)
                VStack(alignment: .leading, spacing: 0) { Text(store.c.name).font(.head(17)).foregroundStyle(Brand.cream); HStack(spacing: 5) { Text(store.team.name).font(.text(15)); if many { Image(systemName: "chevron.down").font(.system(size: 10, weight: .bold)) } }.foregroundStyle(Brand.cream.opacity(0.8)) }.lineLimit(1)
            }.contentShape(.rect)
        }.disabled(!many).sensoryFeedback(.selection, trigger: store.c.cur).accessibilityLabel("Change team").accessibilityValue(store.team.name)
    }
}

/// Parts of a page next to each other, with a line under the open one.
struct Tabs: View {
    let names: [String]
    @Binding var at: Int
    var body: some View {
        HStack(spacing: 28) {
            ForEach(names.indices, id: \.self) { i in
                Button { withAnimation(.snappy) { at = i } } label: { Text(names[i]).font(.head(17)).foregroundStyle(at == i ? Brand.cream : Brand.mute).frame(height: 46).overlay(alignment: .bottom) { if at == i { Capsule().fill(Brand.orange).frame(height: 3) } } }.buttonStyle(Whole()).accessibilityAddTraits(at == i ? .isSelected : [])
            }
            Spacer(minLength: 0)
        }.lineLimit(1).overlay(alignment: .bottom) { Divider() }.sensoryFeedback(.selection, trigger: at)
    }
}

struct RoundButton: View {
    let icon: String, name: String, act: () -> Void
    var body: some View { Button(action: act) { Image(systemName: icon).font(.system(size: 18, weight: .heavy)).foregroundStyle(Brand.cream).frame(width: 46, height: 46).contentShape(.circle) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel(name) }
}

/// The heading of a block, with one thing to do or to know on the same line.
struct Title: View {
    let text: String
    var more = ""
    var note = ""
    var act: () -> Void = {}
    init(_ t: String, more: String = "", note: String = "", act: @escaping () -> Void = {}) { text = t; self.more = more; self.note = note; self.act = act }
    var body: some View {
        HStack { Text(text).font(.head(19)); Spacer(); if !note.isEmpty { Text(note).small() }; if !more.isEmpty { Button(more, action: act).font(.text(15, "SemiBold")).foregroundStyle(Brand.mute).buttonStyle(Whole()) } }.lineLimit(1).padding(.top, 34).padding(.bottom, 12)
    }
}

extension View {
    /// What belongs together: open lines with a thin one at the end, no box around them.
    func group() -> some View { overlay(alignment: .bottom) { Divider() } }
}

struct Face: View {
    let name: String
    var body: some View { Text(name.split(separator: " ").prefix(2).compactMap(\.first).map(String.init).joined()).font(.text(15, "Bold")).frame(width: 40, height: 40).background(Brand.card2, in: .circle).accessibilityHidden(true) }
}

/// Lines under each other, all with the same columns: a picture of 40, then the text. No box around them.
struct Rows<D: Identifiable, V: View>: View {
    let list: [D]
    @ViewBuilder let row: (D) -> V
    var body: some View {
        VStack(spacing: 0) { ForEach(Array(list.enumerated()), id: \.element.id) { i, x in if i > 0 { Thin() }; row(x) } }.group()
    }
}
struct Thin: View { var body: some View { Divider() } }
struct Row: View {
    var icon = ""
    var face = ""
    let title: String
    var note = ""
    var value = ""
    var arrow = true
    var body: some View {
        HStack(spacing: 12) {
            if !face.isEmpty { Face(name: face) } else if !icon.isEmpty { Tile(icon: icon, lit: true) }
            VStack(alignment: .leading, spacing: 1) { Text(title).fontWeight(.semibold); if !note.isEmpty { Text(note).small() } }.lineLimit(1)
            Spacer(minLength: 8)
            if !value.isEmpty { Text(value).foregroundStyle(Brand.mute).lineLimit(1) }
            if arrow { Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(Brand.mute).accessibilityHidden(true) }
        }.frame(height: 62).contentShape(.rect)
    }
}

/// People who opened the invite and wait for a yes.
struct Waiting: View {
    @Environment(Store.self) private var store
    let list: [(team: Team, person: Person)], showTeam: Bool
    var body: some View {
        VStack(spacing: 0) {
            ForEach(Array(list.enumerated()), id: \.element.person.id) { i, x in
                if i > 0 { Thin() }
                HStack(spacing: 12) {
                    Face(name: x.person.name)
                    VStack(alignment: .leading, spacing: 1) { Text(x.person.name).fontWeight(.semibold); Text(showTeam ? "\(x.person.role.rawValue), \(x.team.name)" : x.person.detail).small() }.lineLimit(1).minimumScaleFactor(0.85)
                    Spacer(minLength: 4)
                    Button { withAnimation { store.answer(x.person, in: x.team.id, false) } } label: { Image(systemName: "xmark").font(.body.weight(.semibold)).foregroundStyle(Brand.mute).frame(width: 44, height: 44) }.buttonStyle(Whole()).accessibilityLabel("Decline \(x.person.name)")
                    Button { withAnimation { store.answer(x.person, in: x.team.id, true) } } label: { Text("Let in").font(.text(15, "Bold")).foregroundStyle(.black).padding(.horizontal, 16).frame(height: 40).background(Brand.cream, in: .capsule) }.buttonStyle(Press()).accessibilityLabel("Let in \(x.person.name)")
                }.frame(height: 66)
            }
        }.group()
    }
}

/// A sheet to change something: always Cancel left, Save right.
struct Edit<C: View>: View {
    @Environment(\.dismiss) private var dismiss
    let title: String
    var ok = true
    let save: () -> Void
    @ViewBuilder let content: C
    var body: some View {
        NavigationStack {
            Form { content.listRowBackground(Brand.card) }.scrollContentBackground(.hidden).background(Brand.back).navigationTitle(title).navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                    ToolbarItem(placement: .confirmationAction) { Button("Save") { save(); dismiss() }.disabled(!ok) }
                }
        }.presentationDragIndicator(.visible)
    }
}

/// Who can watch a match. One choice for Hauk and YouTube together.
enum Who: String, Codable, CaseIterable {
    case all, link, team
    var name: String { switch self { case .all: "Everyone"; case .link: "People with the link"; case .team: "Only the team" } }
    var note: String { switch self { case .all: "Public, anybody can find it"; case .link: "Private, you choose who gets it"; case .team: "Players and supporters you let in" } }
    var icon: String { switch self { case .all: "globe.europe.africa.fill"; case .link: "link"; case .team: "person.3.fill" } }
    func says(_ t: Team, tube: Bool = false) -> String {
        let s = switch self {
        case .all: t.open == true ? "On your team page and in Watch, without an account." : "Your team page is closed, so on Hauk only people with the link find it. An admin opens the page under Team, People."
        case .link: "Nobody finds it by searching. Choose Only the team to stop the link."
        case .team: "People sign in and you have let them in. No link works, and it is not on YouTube."
        }
        return tube ? s + " The video that is already on YouTube you change on YouTube." : s
    }
    /// What this team chose the last time. A new team starts with the link, these are often children.
    @MainActor static func last(_ t: Team) -> Who { UserDefaults.standard.string(forKey: "who-" + t.id).flatMap(Who.init) ?? (t.open == true ? .all : .link) }
    @MainActor func keep(_ t: Team) { UserDefaults.standard.set(rawValue, forKey: "who-" + t.id) }
}
extension Game {
    static func key() -> String { UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased() }
    static func address(_ key: String) -> URL { URL(string: Online.site.absoluteString + "my.html?game=" + key)! }
    /// nil: nobody has chosen yet.
    var who: Who? { open == false ? link == nil ? .team : .link : link == nil ? nil : .all }
    mutating func show(_ w: Who) { open = w == .all; link = w == .team ? nil : link ?? Game.key() }
}

/// A symbol on a full tile, orange when it is on.
struct Tile: View {
    let icon: String
    var on = false, lit = false
    var body: some View { Image(systemName: icon).font(.system(size: 18, weight: .bold)).foregroundStyle(on || lit ? Brand.cream : Brand.mute).frame(width: 44, height: 44).background(on ? Brand.orange : Brand.card2, in: .rect(cornerRadius: Brand.r2)).accessibilityHidden(true) }
}
struct WhoRows: View {
    @Binding var who: Who
    var body: some View {
        ForEach(Who.allCases, id: \.self) { w in
            Button { withAnimation(.snappy) { who = w } } label: {
                HStack(spacing: 14) { Tile(icon: w.icon, on: who == w); VStack(alignment: .leading, spacing: 1) { Text(w.name).font(.head(17)); Text(w.note).small() }.lineLimit(1).minimumScaleFactor(0.85); Spacer(minLength: 4); if who == w { Image(systemName: "checkmark").font(.body.weight(.heavy)).foregroundStyle(Brand.orange) } }.frame(minHeight: 52).contentShape(.rect)
            }.buttonStyle(Whole()).accessibilityLabel(w.name).accessibilityHint(w.note).accessibilityAddTraits(who == w ? .isSelected : [])
        }
    }
}
/// The eye with how many watch.
struct Eyes: View {
    let n: Int?
    var live = false, always = false
    var body: some View {
        if let n, n > 0 || always { HStack(spacing: 5) { Image(systemName: "eye.fill").font(.system(size: 13, weight: .semibold)); Text(n.formatted(.number.notation(.compactName).locale(Game.uk)) + (live ? " watching" : "")).font(.text(15, "SemiBold")).monospacedDigit() }.foregroundStyle(live || always ? Brand.cream : Brand.mute).lineLimit(1).fixedSize().accessibilityElement(children: .ignore).accessibilityLabel("\(n) \(live || always ? "watching" : "views")") }
    }
}
