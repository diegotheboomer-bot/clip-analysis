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
            Picker("Show", selection: $part.animation(.snappy)) { Text("Squad").tag(0); Text(t.waiting.isEmpty ? "People" : "People, \(t.waiting.count) waiting").tag(1) }.pickerStyle(.segmented).controlSize(.large).padding(.top, 4)
            if part == 0 { squad(t) } else { people(t) }
            }
        }
        .sheet(item: $shirt) { ShirtEdit(x: $0) }
        .fullScreenCover(item: $page) { SidePage(t: $0) {} }
        .sheet(item: $person) { PersonEdit(p: $0, team: store.team.id) }
        .sheet(isPresented: $invite) { InviteSheet() }
    }

    @ViewBuilder private func squad(_ t: Team) -> some View {
        ForEach(Shirt.places + [""], id: \.self) { p in
            let l = t.squad.filter { $0.pos == p }
            if !l.isEmpty {
                Title(p.isEmpty ? "No position yet" : l.count == 1 ? p : p + "s")
                Rows(list: l) { x in Button { shirt = x } label: { line(x) }.buttonStyle(Whole()).accessibilityLabel("Number \(x.no), \(x.name), change") }
            }
        }
        WideButton(title: "Add player", icon: "plus") { shirt = Shirt(no: "", name: "") }.padding(.top, 24)
        Text("The numbers here are matched with the shirts in the video, so the analysis can show names.").small().padding(.top, 14)
    }
    private func line(_ x: Shirt) -> some View {
        HStack(spacing: 12) {
            Text(x.no.isEmpty ? "?" : x.no).font(.title3.bold()).monospacedDigit().frame(width: 40, alignment: .leading)
            Text(x.name.isEmpty ? "Add a name" : x.name).foregroundStyle(x.name.isEmpty ? Brand.mute : .white).lineLimit(1)
            Spacer(minLength: 0)
        }.frame(height: 50).contentShape(.rect)
    }

    @ViewBuilder private func people(_ t: Team) -> some View {
        @Bindable var st = store
        if !t.waiting.isEmpty { Title("Wants to join"); Waiting(list: t.waiting.map { (team: t, person: $0) }, showTeam: false) }
        Title("Who can join")
        VStack(spacing: 0) {
            Toggle("Supporters can join", isOn: Binding(get: { st.team.parents }, set: { v in withAnimation { st.team.parents = v } })).frame(height: 54); Divider()
            Toggle("Ask me first", isOn: Binding(get: { st.team.first }, set: { st.team.first = $0 })).frame(height: 54)
            if store.boss { Divider(); Toggle("Everyone can watch our games", isOn: Binding(get: { st.team.open == true }, set: { st.team.open = $0 })).frame(height: 54) }
        }.tint(.green).group()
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

struct ShirtEdit: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var x: Shirt
    var body: some View {
        let old = store.team.squad.contains { $0.id == x.id }, twice = store.team.squad.contains { $0.id != x.id && $0.no == x.no && !x.no.isEmpty }
        Edit(title: old ? "Player" : "New player", ok: !x.name.trimmingCharacters(in: .whitespaces).isEmpty && !twice, save: { store.save(x) }) {
            Section { TextField("Name", text: $x.name).autocorrectionDisabled(); TextField("Shirt number", text: $x.no).keyboardType(.numberPad) } footer: { if twice { Text("Number \(x.no) is already taken in this team.") } }
            Picker("Position", selection: $x.pos) { Text("Not set").tag(""); ForEach(Shirt.places, id: \.self) { Text($0).tag($0) } }
            if old { Button("Remove from the squad", role: .destructive) { store.team.squad.removeAll { $0.id == x.id }; dismiss() } }
        }.presentationDetents([.medium, .large])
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
            HStack { VStack(alignment: .leading, spacing: 0) { Text("Invite people").font(.title.bold()); Text(store.team.name).small() }; Spacer(); RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            VStack(alignment: .leading, spacing: 18) {
                step("1", "Send the link", "One link for the whole team, for example in your group chat.")
                step("2", "They say who they are", store.team.parents ? "Player or supporter, nothing else to fill in." : "Only players can join this team.")
                step("3", store.team.first ? "You let them in" : "They are in", store.team.first ? "You see the name first. Nobody gets in by accident." : "You turned off “Ask me first”, so anyone with the link can watch.")
            }.padding(.top, 24)
            Spacer(minLength: 20)
            if store.real, !Account.shared.trouble.isEmpty { Text(Account.shared.trouble).font(.subheadline.weight(.semibold)).padding(.bottom, 10) }
            ShareLink(item: link ?? URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/join.html")!, message: Text("Join \(store.team.name) of \(store.c.name)")) {
                HStack(spacing: 8) { Image(systemName: "square.and.arrow.up"); Text("Send link") }.font(.body.weight(.semibold)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 54).background(.white, in: .rect(cornerRadius: Brand.r))
            }.buttonStyle(Press()).disabled(store.real && link == nil).opacity(store.real && link == nil ? 0.4 : 1)
        }.padding(22).presentationDetents([.height(440)]).task { if store.real { link = await Account.shared.link(team: store.team.id) } }
    }
    private func step(_ n: String, _ a: String, _ b: String) -> some View { HStack(alignment: .top, spacing: 14) { Text(n).font(.headline).frame(width: 40, height: 40).background(Brand.card2, in: .circle); VStack(alignment: .leading, spacing: 2) { Text(a).fontWeight(.semibold); Text(b).font(.subheadline).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true) } } }
}
