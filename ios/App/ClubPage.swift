import SwiftUI

/// The badge: the club's initials on a shield in the club colour.
struct Crest: View {
    @Environment(Store.self) private var store
    var size: CGFloat = 64
    var body: some View {
        let short = store.c.name.split(separator: " ").prefix(3).compactMap(\.first).map(String.init).joined()
        Image(systemName: "shield.fill").resizable().scaledToFit().foregroundStyle(Club.colours[min(store.c.colour, Club.colours.count - 1)])
            .overlay { Text(short).font(.system(size: size * 0.3, weight: .heavy)).foregroundStyle(store.c.colour == 0 || store.c.colour == 4 ? .black : .white).offset(y: -size * 0.04) }.frame(width: size, height: size).accessibilityHidden(true)
    }
}

struct ClubPage: View {
    @Environment(Store.self) private var store
    let show: (Int) -> Void
    @State private var sheet: Which?
    enum Which: String, Identifiable { case club, account, people, team, plan, youtube; var id: String { rawValue } }
    var body: some View {
        let asks = store.c.teams.flatMap { t in t.waiting.map { (team: t, person: $0) } }
        Page(title: "Club") {
            Button { sheet = .account } label: { Face(name: store.c.me).scaleEffect(1.1) }.buttonStyle(Press()).frame(width: 44, height: 44).accessibilityLabel("Your account")
        } content: {
            Button { sheet = .club } label: {
                HStack(spacing: 16) {
                    Crest()
                    VStack(alignment: .leading, spacing: 2) { Text(store.c.name).font(.title2.bold()).minimumScaleFactor(0.7); Text("\(store.c.teams.count) teams, \(store.people.count) people").small() }.lineLimit(1)
                    Spacer(minLength: 4); Text("Change").font(.subheadline.weight(.semibold)).padding(.horizontal, 14).frame(height: 40).background(Brand.card2, in: .rect(cornerRadius: Brand.r2))
                }.padding(16).card()
            }.buttonStyle(Press()).accessibilityLabel("\(store.c.name), change name and colour")
            if !asks.isEmpty { Title("Wants to join"); Waiting(list: asks, showTeam: true) }
            Title("Teams", more: "Add") { sheet = .team }
            Rows(list: store.c.teams) { t in
                Button { store.c.cur = t.id; show(1) } label: { Row(icon: "tshirt.fill", title: t.name, note: "\(t.squad.count) players", value: t.planned.first.map { "Plays \($0.day)" } ?? "") }.buttonStyle(Whole()).accessibilityLabel("Open team \(t.name)")
            }
            Title("Your club")
            VStack(spacing: 0) {
                line("person.2.fill", "People", "\(store.people.count)", .people)
                line("rectangle.stack.fill", "Plan and games", "\(store.usedGames) of \(store.c.games)", .plan)
                line("dot.radiowaves.left.and.right", "YouTube", store.c.youtube ? "Connected" : "Not connected", .youtube)
                line("person.crop.circle.fill", "Your account", "", .account, last: true)
            }.card()
            ShareLink(item: URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/dashboard.html#club/u13")!) { HStack(spacing: 8) { Image(systemName: "square.and.arrow.up"); Text("Share club page") }.font(.body.weight(.semibold)).frame(maxWidth: .infinity).frame(height: 54).background(Brand.card2, in: .rect(cornerRadius: Brand.r)) }.buttonStyle(Press()).padding(.top, 12)
            Text("Demo club. What you change stays on this phone until there are real logins.").small().padding(.top, 24)
        }
        .sheet(item: $sheet) { s in
            switch s {
            case .club: ClubEdit(name: store.c.name, colour: store.c.colour)
            case .account: AccountSheet(me: store.c.me)
            case .people: PeopleSheet()
            case .team: TeamEdit(show: show)
            case .plan: PlanSheet()
            case .youtube: YouTubeSheet()
            }
        }
    }
    @ViewBuilder private func line(_ i: String, _ t: String, _ v: String, _ w: Which, last: Bool = false) -> some View {
        Button { sheet = w } label: { Row(icon: i, title: t, value: v) }.buttonStyle(Whole()).accessibilityLabel(t).accessibilityValue(v)
        if !last { Divider().padding(.leading, 66) }
    }
}

struct ClubEdit: View {
    @Environment(Store.self) private var store
    @State var name: String
    @State var colour: Int
    var body: some View {
        Edit(title: "Club", ok: !name.trimmingCharacters(in: .whitespaces).isEmpty, save: { store.c.name = name.trimmingCharacters(in: .whitespaces); store.c.colour = colour }) {
            Section("Name") { TextField("Club name", text: $name).autocorrectionDisabled() }
            Section("Colour") {
                HStack { ForEach(Club.colours.indices, id: \.self) { i in
                    Button { colour = i } label: { Circle().fill(Club.colours[i]).frame(width: 34, height: 34).overlay { if i == colour { Image(systemName: "checkmark").font(.footnote.weight(.black)).foregroundStyle(i == 0 || i == 4 ? .black : .white) } }.frame(maxWidth: .infinity, minHeight: 44) }.buttonStyle(Whole()).accessibilityLabel("Colour \(i + 1)").accessibilityAddTraits(i == colour ? .isSelected : [])
                } }
            }
        }.presentationDetents([.medium])
    }
}

struct TeamEdit: View {
    @Environment(Store.self) private var store
    let show: (Int) -> Void
    @State private var name = ""
    @State private var parents = true
    var body: some View {
        Edit(title: "New team", ok: !name.trimmingCharacters(in: .whitespaces).isEmpty, save: {
            let t = Team(name: name.trimmingCharacters(in: .whitespaces), people: [Person(name: store.c.me, role: .admin, me: true)], parents: parents)
            store.c.teams.append(t); store.c.cur = t.id; show(1)
        }) {
            Section { TextField("For example U15 Girls", text: $name).autocorrectionDisabled() }
            Section { Toggle("Parents can join", isOn: $parents).tint(.green) } footer: { Text("You can change this later on the team page.") }
        }.presentationDetents([.medium])
    }
}

struct AccountSheet: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var me: String
    @State private var sure = false
    var body: some View {
        @Bindable var st = store
        Edit(title: "Your account", ok: !me.trimmingCharacters(in: .whitespaces).isEmpty, save: {
            store.c.me = me.trimmingCharacters(in: .whitespaces)
            for t in store.c.teams.indices { for p in store.c.teams[t].people.indices where store.c.teams[t].people[p].me { store.c.teams[t].people[p].name = store.c.me } }
        }) {
            Section { TextField("Your name", text: $me).textContentType(.name).autocorrectionDisabled(); LabeledContent("Role", value: "Club admin") } header: { Text("You") } footer: { Text(Role.admin.can) }
            Section { Toggle("Someone wants to join", isOn: $st.c.tellJoin); Toggle("A match is ready to watch", isOn: $st.c.tellReady); Toggle("Camera is low or too warm", isOn: $st.c.tellCamera) } header: { Text("Messages") } footer: { Text("Messages start when there are real logins.") }.tint(.green)
            Section { Button("Start the demo again", role: .destructive) { sure = true } } footer: { Text("Puts the sample club back. Your changes are lost.") }
        }
        .confirmationDialog("Put the sample club back?", isPresented: $sure, titleVisibility: .visible) { Button("Start again", role: .destructive) { store.c = Club.sample(Store.Saved().names); store.c.keepUp(); dismiss() } }
    }
}

/// Everybody in the club with what they do, team by team.
struct PeopleSheet: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State private var find = ""
    @State private var person: Person?
    @State private var team = ""
    var body: some View {
        NavigationStack {
            List {
                ForEach(store.c.teams) { t in
                    let l = t.members.filter { find.isEmpty || $0.name.localizedCaseInsensitiveContains(find) }
                    if !l.isEmpty { Section(t.name) { ForEach(l) { p in
                        Button { team = t.id; person = p } label: { HStack(spacing: 12) { Face(name: p.name); VStack(alignment: .leading, spacing: 1) { Text(p.name + (p.me ? " (you)" : "")).fontWeight(.semibold); Text(p.detail).small() }; Spacer() }.contentShape(.rect) }.buttonStyle(Whole())
                    } } }
                }
            }.searchable(text: $find, prompt: "Find a person").navigationTitle("People").navigationBarTitleDisplayMode(.inline).toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
                .sheet(item: $person) { PersonEdit(p: $0, team: team) }
        }.presentationDragIndicator(.visible)
    }
}

struct PlanSheet: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        let n = store.usedGames, all = store.c.games
        VStack(alignment: .leading, spacing: 0) {
            HStack { Text("Plan and games").font(.title.bold()); Spacer(); RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            VStack(alignment: .leading, spacing: 6) {
                Text("Games this month").small()
                HStack(alignment: .firstTextBaseline, spacing: 6) { Text("\(n)").font(.system(size: 44, weight: .bold)); Text("of \(all)").font(.title3).foregroundStyle(Brand.mute); Spacer() }
                HStack(spacing: 5) { ForEach(0..<all, id: \.self) { i in Capsule().fill(i < n ? .white : Color(white: 0.24)).frame(height: 8) } }
            }.padding(16).background(.black.opacity(0.25), in: .rect(cornerRadius: Brand.r)).padding(.top, 18)
            VStack(alignment: .leading, spacing: 12) { point("Live and recording count as one game"); point("Matches stay as long as the club has a plan"); point("All teams share the games") }.padding(.top, 22)
            Spacer(minLength: 16)
            Text("Sample plan. Nothing is on sale yet.").small()
        }.padding(22).presentationDetents([.height(400)])
    }
    private func point(_ t: String) -> some View { HStack(spacing: 12) { Image(systemName: "checkmark").font(.footnote.weight(.bold)).frame(width: 20); Text(t) } }
}

struct YouTubeSheet: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { Text("YouTube").font(.title.bold()); Spacer(); RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            Text(store.c.youtube ? "Your channel is connected. Go live sends the match there by itself." : "Connect the channel of your club once. After that, Go live is one tap and the match is on YouTube.").foregroundStyle(.secondary).padding(.top, 10)
            Spacer(minLength: 16)
            Text("Demo. No real channel is used.").small().padding(.bottom, 12)
            WideButton(title: store.c.youtube ? "Disconnect" : "Connect YouTube", fill: store.c.youtube ? Brand.card2 : .white, ink: store.c.youtube ? .white : .black) { store.c.youtube.toggle() }
        }.padding(22).presentationDetents([.height(290)])
    }
}
