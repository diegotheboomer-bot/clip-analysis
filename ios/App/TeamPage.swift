import SwiftUI

struct TeamPage: View {
    @Environment(Store.self) private var store
    @State private var part = UserDefaults.standard.integer(forKey: "part")
    @State private var shirt: Shirt?
    @State private var person: Person?
    @State private var invite = false
    private let two = [GridItem(.flexible(), spacing: 8), GridItem(.flexible())]
    var body: some View {
        let t = store.team
        Page(title: "Team", teams: true) {
            RoundButton(icon: "person.badge.plus", name: "Invite people") { invite = true }
        } content: {
            HStack(spacing: 8) { tile("Squad", "\(t.squad.count) players", 0); tile("People", t.waiting.isEmpty ? "\(t.members.count) joined" : "\(t.waiting.count) waiting", 1) }
            if part == 0 { squad(t) } else { people(t) }
        }
        .sheet(item: $shirt) { ShirtEdit(x: $0) }
        .sheet(item: $person) { PersonEdit(p: $0, team: store.team.id) }
        .sheet(isPresented: $invite) { InviteSheet() }
    }
    private func tile(_ a: String, _ b: String, _ i: Int) -> some View {
        let on = part == i
        return Button { withAnimation(.snappy) { part = i } } label: {
            VStack(alignment: .leading, spacing: 1) { Text(a).font(.headline); Text(b).font(.subheadline).opacity(0.65) }.frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal, 16).frame(height: 68).foregroundStyle(on ? .black : .white).background(on ? .white : Brand.card, in: .rect(cornerRadius: Brand.r))
        }.buttonStyle(Press()).accessibilityLabel(a).accessibilityValue(b).accessibilityAddTraits(on ? .isSelected : [])
    }

    @ViewBuilder private func squad(_ t: Team) -> some View {
        ForEach(Shirt.places + [""], id: \.self) { p in
            let l = t.squad.filter { $0.pos == p }
            if !l.isEmpty {
                Title(p.isEmpty ? "No position yet" : l.count == 1 ? p : p + "s")
                LazyVGrid(columns: two, spacing: 8) { ForEach(l) { x in Button { shirt = x } label: { card(x) }.buttonStyle(Press()).accessibilityLabel("Number \(x.no), \(x.name), change") } }
            }
        }
        WideButton(title: "Add player", icon: "plus") { shirt = Shirt(no: "", name: "") }.padding(.top, 28)
        Text("The numbers here are matched with the shirts in the video, so the analysis can show names.").small().padding(.top, 14)
    }
    private func card(_ x: Shirt) -> some View {
        let w = x.name.split(separator: " ", maxSplits: 1).map(String.init)
        return HStack(spacing: 11) {
            Text(x.no.isEmpty ? "?" : x.no).font(.headline).frame(width: 40, height: 40).background(Brand.card2, in: .circle)
            VStack(alignment: .leading, spacing: 0) { Text(w.first ?? "Add a name").fontWeight(.semibold).foregroundStyle(w.isEmpty ? Brand.mute : .white); if w.count > 1 { Text(w[1]).small() } }.lineLimit(1)
            Spacer(minLength: 0)
        }.padding(.horizontal, 12).frame(height: 64).card().foregroundStyle(.white)
    }

    @ViewBuilder private func people(_ t: Team) -> some View {
        @Bindable var st = store
        if !t.waiting.isEmpty { Title("Wants to join"); Waiting(list: t.waiting.map { (team: t, person: $0) }, showTeam: false) }
        Title("Who can join")
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 8) { choice("Only players", "person.fill", false); choice("Parents too", "person.2.fill", true) }
            Text(t.parents ? "Players and their parents can watch." : "Parents can’t join or see the matches.").small().padding(.vertical, 14)
            Divider()
            Toggle("Ask me first", isOn: Binding(get: { st.team.first }, set: { st.team.first = $0 })).tint(.green).frame(height: 56)
        }.padding(.horizontal, 12).padding(.top, 12).card()
        ForEach(["Coaches", "Players", "Parents"], id: \.self) { g in
            let l = t.members.filter { g == "Coaches" ? $0.role.staff : g == "Players" ? $0.role == .player : $0.role == .parent }
            if !l.isEmpty { Title(g); Rows(list: l) { p in Button { person = p } label: { Row(face: p.name, title: p.name + (p.me ? " (you)" : ""), note: p.detail) }.buttonStyle(Whole()) } }
        }
        WideButton(title: "Invite people", icon: "person.badge.plus", fill: .white, ink: .black) { invite = true }.padding(.top, 28)
    }
    private func choice(_ t: String, _ i: String, _ v: Bool) -> some View {
        let on = store.team.parents == v
        return Button { withAnimation(.snappy) { store.team.parents = v } } label: {
            HStack(spacing: 8) { Image(systemName: i).accessibilityHidden(true); Text(t).fontWeight(.semibold) }.frame(maxWidth: .infinity).frame(height: 52).foregroundStyle(on ? .black : .white).background(on ? .white : Brand.card2, in: .rect(cornerRadius: Brand.r2))
        }.buttonStyle(Press()).accessibilityAddTraits(on ? .isSelected : [])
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
            Section { TextField("Name", text: $p.name).autocorrectionDisabled() } footer: { Text(store.c.teams[i].name) }
            Section {
                Picker("Role", selection: $p.role) { ForEach(Role.allCases) { Text($0.rawValue).tag($0) } }.disabled(p.me)
                if !p.role.staff { Picker(p.role == .parent ? "Child" : "Shirt", selection: $p.no) { Text("Not set").tag(""); ForEach(store.c.teams[i].squad.filter { !$0.no.isEmpty }) { Text("\($0.no)  \($0.name)").tag($0.no) } } }
            } footer: { Text(p.role.can) }
            if !p.me { Button("Remove from the team", role: .destructive) { store.c.teams[i].people.removeAll { $0.id == p.id }; dismiss() } }
        }.presentationDetents([.medium, .large])
    }
}

/// One link per team. Who opens it says who they are, and a coach lets them in.
struct InviteSheet: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { VStack(alignment: .leading, spacing: 0) { Text("Invite people").font(.title.bold()); Text(store.team.name).small() }; Spacer(); RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            VStack(alignment: .leading, spacing: 18) {
                step("1", "Send the link", "One link for the whole team, for example in your group chat.")
                step("2", "They say who they are", store.team.parents ? "A player picks a shirt number. A parent picks their child." : "A player picks a shirt number. Parents can’t join this team.")
                step("3", store.team.first ? "You let them in" : "They are in", store.team.first ? "You see the name first. Nobody gets in by accident." : "You turned off “Ask me first”, so anyone with the link can watch.")
            }.padding(.top, 24)
            Spacer(minLength: 20)
            ShareLink(item: URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/join.html")!, message: Text("Join \(store.team.name) of \(store.c.name)")) {
                HStack(spacing: 8) { Image(systemName: "square.and.arrow.up"); Text("Send link") }.font(.body.weight(.semibold)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 54).background(.white, in: .rect(cornerRadius: Brand.r))
            }.buttonStyle(Press())
        }.padding(22).presentationDetents([.height(440)])
    }
    private func step(_ n: String, _ a: String, _ b: String) -> some View { HStack(alignment: .top, spacing: 14) { Text(n).font(.headline).frame(width: 40, height: 40).background(Brand.card2, in: .circle); VStack(alignment: .leading, spacing: 2) { Text(a).fontWeight(.semibold); Text(b).font(.subheadline).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true) } } }
}
