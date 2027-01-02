import SwiftUI

struct TeamPage: View {
    @Environment(Store.self) private var store
    @State private var part = UserDefaults.standard.integer(forKey: "part")
    @State private var shirt: Shirt?
    @State private var person: Person?
    @State private var page: Server.Side?
    @State private var invite = false
    var body: some View {
        let t = store.team
        Page(title: "Team", teams: true) {
            if store.runs { RoundButton(icon: "person.badge.plus", name: "Invite people") { invite = true } }
        } content: {
            if !store.runs { Text("In this team you only watch. Its matches are under Matches.").foregroundStyle(Brand.mute).padding(.top, 20) } else {
            Tabs(names: ["Squad", t.waiting.isEmpty ? "People" : "People, \(t.waiting.count) waiting"], at: $part).padding(.top, 4)
            if part == 0 { squad(t) } else { people(t) }
            }
        }
        .sheet(item: $shirt) { ShirtEdit(x: $0) }
        .fullScreenCover(item: $page) { SidePage(t: $0) {} }
        .sheet(item: $person) { PersonEdit(p: $0, team: store.team.id) }
        .sheet(isPresented: $invite) { InviteSheet() }
    }

    @ViewBuilder private func squad(_ t: Team) -> some View {
        let on = Bench.starts(t), rest = t.squad.filter { x in !on.contains { $0.id == x.id } }
        if !on.isEmpty {
            Eleven(list: on) { shirt = $0 }.padding(.top, 20)
            Text("Tap a player to change the position or the team that starts.").small().padding(.top, 10)
        }
        if !rest.isEmpty {
            Title(on.isEmpty ? "Players" : "Substitutes")
            Rows(list: rest) { x in Button { shirt = x } label: { line(x) }.buttonStyle(Whole()).accessibilityLabel("Number \(x.no), \(x.name), change") }
        }
        WideButton(title: "Add player", icon: "plus") { shirt = Shirt(no: "", name: "") }.padding(.top, 24)
        Text("The numbers here are matched with the shirts in the video, so the analysis can show names.").small().padding(.top, 14)
    }
    private func line(_ x: Shirt) -> some View {
        HStack(spacing: 12) {
            Mark(x.no.isEmpty ? "?" : x.no, 19).frame(width: 44, alignment: .leading)
            Text(x.name.isEmpty ? "Add a name" : x.name).fontWeight(.semibold).foregroundStyle(x.name.isEmpty ? Brand.mute : Brand.cream).lineLimit(1)
            Spacer(minLength: 8); Text(x.pos.isEmpty ? "No position yet" : x.pos).small().lineLimit(1)
        }.frame(height: 54).contentShape(.rect)
    }

    @ViewBuilder private func people(_ t: Team) -> some View {
        @Bindable var st = store
        if !t.waiting.isEmpty { Title("Wants to join"); Waiting(list: t.waiting.map { (team: t, person: $0) }, showTeam: false) }
        Title("Who can join")
        VStack(spacing: 0) {
            Toggle("Supporters can join", isOn: Binding(get: { st.team.parents }, set: { v in withAnimation { st.team.parents = v } })).frame(height: 54); Divider()
            Toggle("Ask me first", isOn: Binding(get: { st.team.first }, set: { st.team.first = $0 })).frame(height: 54)
            if store.boss { Divider(); Toggle("Everyone can watch our games", isOn: Binding(get: { st.team.open == true }, set: { st.team.open = $0 })).frame(height: 54) }
        }.tint(Brand.orange).group()
        Text(t.open != true ? "Only people in the team can watch." : store.real && store.c.games == 0 ? "Your team page opens as soon as the club has a plan." : "Anybody finds your team page and can watch, without an account. Player names are never shown. You can still set one game to “Only the team”.").small().padding(.top, 12)
        if t.open == true {
            VStack(spacing: 0) {
                Button { page = store.side } label: { Row(icon: "play.rectangle.fill", title: "Your team page", note: "What everybody sees") }.buttonStyle(Whole())
                if store.real { Thin(); ShareLink(item: store.side.link) { Row(icon: "square.and.arrow.up", title: "Share your team page", arrow: false) }.buttonStyle(Whole()) }
            }.group().padding(.top, 12)
        }
        ForEach(["Admins", "Coaches", "Players", "Supporters"], id: \.self) { g in
            let l = t.members.filter { g == "Admins" ? $0.role == .admin : g == "Coaches" ? $0.role == .coach : g == "Players" ? $0.role == .player : $0.role == .parent }
            if !l.isEmpty { Title(g); Rows(list: l) { p in Button { person = p } label: { Row(face: p.name, title: p.name + (p.me ? " (you)" : ""), note: p.detail) }.buttonStyle(Whole()) } }
        }
    }
}

/// Who starts. Without a choice it is filled by position: 1, 4, 3, 3. The choice is kept on this phone only.
enum Bench {
    static func choice(_ id: String) -> Bool? { UserDefaults.standard.object(forKey: "starts-" + id) as? Bool }
    static func set(_ id: String, _ v: Bool) { UserDefaults.standard.set(v, forKey: "starts-" + id) }
    static func starts(_ t: Team) -> [Shirt] {
        zip(Shirt.places, [1, 4, 3, 3]).flatMap { p, most in
            let l = t.squad.filter { $0.pos == p && choice($0.id) != false }, sure = l.filter { choice($0.id) == true }
            let fill = l.filter { choice($0.id) == nil }.prefix(max(0, most - sure.count)).map(\.id)
            return l.filter { choice($0.id) == true || fill.contains($0.id) }
        }
    }
}
/// The team that starts on the same pitch as everywhere, keeper on the left, attacking to the right.
struct Eleven: View {
    let list: [Shirt], tap: (Shirt) -> Void
    var body: some View {
        Pitch().overlay { GeometryReader { g in
            ForEach(Array(zip(Shirt.places, [0.085, 0.31, 0.59, 0.86])), id: \.0) { p, x in
                let l = list.filter { $0.pos == p }, n = CGFloat(l.count), d = min(34, g.size.height / max(1, n) - 20)
                ForEach(Array(l.enumerated()), id: \.element.id) { i, s in
                    Button { tap(s) } label: {
                        VStack(spacing: 2) {
                            Text(s.no.isEmpty ? "?" : s.no).font(.custom("HaukHead-Regular", fixedSize: d * 0.42)).foregroundStyle(.black).frame(width: d, height: d).background(Brand.cream, in: .circle)
                            Text(s.name.split(separator: " ").first.map(String.init) ?? "").font(.custom("HaukText-SemiBold", fixedSize: 12)).foregroundStyle(Brand.cream).lineLimit(1).frame(height: 14)
                        }.frame(width: 72).contentShape(.rect)
                    }.buttonStyle(Press()).accessibilityLabel("Number \(s.no), \(s.name), change").position(x: g.size.width * x, y: g.size.height * (CGFloat(i) + 0.5) / n)
                }
            }
        } }
    }
}

struct ShirtEdit: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var x: Shirt
    @State private var starts = true
    @State private var was = true
    var body: some View {
        let old = store.team.squad.contains { $0.id == x.id }, twice = store.team.squad.contains { $0.id != x.id && $0.no == x.no && !x.no.isEmpty }
        Edit(title: old ? "Player" : "New player", ok: !x.name.trimmingCharacters(in: .whitespaces).isEmpty && !twice, save: { if starts != was { Bench.set(x.id, starts) }; store.save(x) }) {
            Section { TextField("Name", text: $x.name).autocorrectionDisabled(); TextField("Shirt number", text: $x.no).keyboardType(.numberPad) } footer: { if twice { Text("Number \(x.no) is already taken in this team.") } }
            Picker("Position", selection: $x.pos) { Text("Not set").tag(""); ForEach(Shirt.places, id: \.self) { Text($0).tag($0) } }
            if old, !x.pos.isEmpty { Toggle("Starts the match", isOn: $starts).tint(Brand.orange) }
            if old { Button("Remove from the squad", role: .destructive) { store.team.squad.removeAll { $0.id == x.id }; dismiss() } }
        }.presentationDetents([.medium, .large]).onAppear { starts = Bench.starts(store.team).contains { $0.id == x.id }; was = starts }
    }
}

struct PersonEdit: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var p: Person
    let team: String
    private var i: Int { store.c.teams.firstIndex { $0.id == team } ?? 0 }
    var body: some View {
        Edit(title: "Person", ok: !p.name.isEmpty, save: { if let k = store.c.teams[i].people.firstIndex(where: { $0.id == p.id }) { store.c.teams[i].people[k] = p }; if p.me { store.c.me = p.name } }) {
            Section { TextField("Name", text: $p.name).autocorrectionDisabled().disabled(store.real && !p.me) } footer: { Text(store.c.teams[i].name) }
            Section {
                Picker("Role", selection: $p.role) { ForEach(Role.allCases.filter { !store.real || $0 != .admin && (store.boss || $0 != .coach) || $0 == p.role }) { Text($0.rawValue).tag($0) } }.disabled(p.me || store.real && (p.role == .admin || p.role == .coach && !store.boss))
                if p.role == .player { Picker("Shirt", selection: $p.no) { Text("Not set").tag(""); ForEach(store.c.teams[i].squad.filter { !$0.no.isEmpty }) { Text("\($0.no)  \($0.name)").tag($0.no) } } }
            } footer: { Text(p.role.can) }
            if !p.me, !store.real || p.role != .admin && (store.boss || p.role != .coach) { Button("Remove from the team", role: .destructive) { store.c.teams[i].people.removeAll { $0.id == p.id }; dismiss() } }
        }.presentationDetents([.medium, .large])
    }
}

/// One link per team. Who opens it says who they are, and a coach lets them in.
struct InviteSheet: View {
    @Environment(Store.self) private var store
    @State private var link: URL?
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { VStack(alignment: .leading, spacing: 0) { Text("Invite people").font(.head(26)); Text(store.team.name).small() }; Spacer(); RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            VStack(alignment: .leading, spacing: 18) {
                step("1", "Send the link", "One link for the whole team, for example in your group chat.")
                step("2", "They say who they are", store.team.parents ? "Player or supporter, nothing else to fill in." : "Only players can join this team.")
                step("3", store.team.first ? "You let them in" : "They are in", store.team.first ? "You see the name first. Nobody gets in by accident." : "You turned off “Ask me first”, so anyone with the link can watch.")
            }.padding(.top, 24)
            Spacer(minLength: 20)
            if store.real, !Account.shared.trouble.isEmpty { Text(Account.shared.trouble).font(.text(15, "SemiBold")).padding(.bottom, 10) }
            ShareLink(item: link ?? URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/join.html")!, message: Text("Join \(store.team.name) of \(store.c.name)")) {
                HStack(spacing: 8) { Image(systemName: "square.and.arrow.up"); Text("Send link") }.font(.head(16)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 54).background(Brand.cream, in: .capsule)
            }.buttonStyle(Press()).disabled(store.real && link == nil).opacity(store.real && link == nil ? 0.4 : 1)
        }.padding(22).presentationDetents([.height(440)]).task { if store.real { link = await Account.shared.link(team: store.team.id) } }
    }
    private func step(_ n: String, _ a: String, _ b: String) -> some View { HStack(alignment: .top, spacing: 14) { Text(n).font(.head(17)).frame(width: 40, height: 40).background(Brand.card2, in: .circle); VStack(alignment: .leading, spacing: 2) { Text(a).fontWeight(.semibold); Text(b).font(.text(15)).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true) } } }
}
