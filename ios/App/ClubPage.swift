import SwiftUI

/// The badge: the club's initials on a shield in the club colour.
struct Crest: View {
    @Environment(Store.self) private var store
    var size: CGFloat = 64
    var body: some View { Badge(name: store.c.name, colour: store.c.colour, size: size) }
}
struct Badge: View {
    let name: String, colour: Int, size: CGFloat
    var paint: Color?          // the other team, when we know nothing but its shirt
    var body: some View {
        let short = name.split(separator: " ").prefix(3).compactMap(\.first).map(String.init).joined()
        Image(systemName: "shield.fill").resizable().scaledToFit().foregroundStyle(paint ?? Club.colours[min(max(colour, 0), Club.colours.count - 1)])
            .overlay { Text(short).font(.custom("HaukHead-Regular", fixedSize: size * 0.3)).foregroundStyle(colour == 0 || colour == 4 ? .black : .white).offset(y: -size * 0.04) }.frame(width: size, height: size).accessibilityHidden(true)
    }
}

struct ClubPage: View {
    @Environment(Store.self) private var store
    let show: (Int) -> Void
    @State private var sheet: Which?
    enum Which: String, Identifiable { case club, account, people, team, plan, youtube, admin; var id: String { rawValue } }
    var body: some View {
        let asks = store.c.teams.flatMap { t in t.waiting.map { (team: t, person: $0) } }
        Page(title: "Club") {
            EmptyView()
        } content: {
            Button { sheet = .club } label: {
                VStack(spacing: 3) {
                    Crest(size: 84).padding(.bottom, 9)
                    Text(store.c.name).font(.head(29)).minimumScaleFactor(0.6); Text("\(store.c.teams.count) \(store.c.teams.count == 1 ? "team" : "teams"), \(store.people.count) people").small()
                    Text("Change").font(.text(15, "SemiBold")).foregroundStyle(Brand.cream.opacity(0.85)).padding(.top, 6)
                }.lineLimit(1).frame(maxWidth: .infinity).contentShape(.rect)
            }.buttonStyle(Whole()).accessibilityLabel("\(store.c.name), change name and colour")
            if !asks.isEmpty { Title("Wants to join"); Waiting(list: asks, showTeam: true) }
            if store.c.games > 0 {
                Title("Plan", more: "Details") { sheet = .plan }
                VStack(alignment: .leading, spacing: 10) {
                    HStack(alignment: .firstTextBaseline, spacing: 7) { Mark("\(store.usedGames)", 27); Text("of \(store.c.games) games this month") }
                    GeometryReader { g in Capsule().fill(.white.opacity(0.13)).overlay(alignment: .leading) { Capsule().fill(Brand.cream).frame(width: g.size.width * min(1, CGFloat(store.usedGames) / CGFloat(store.c.games))) } }.frame(height: 8)
                }.accessibilityElement(children: .combine)
            }
            Title("Teams", more: "Add") { sheet = .team }
            Rows(list: store.c.teams) { t in
                Button { store.c.cur = t.id; show(1) } label: { Row(icon: "tshirt.fill", title: t.name, note: "\(t.squad.count) players", value: t.planned.first.map { "Plays \($0.day)" } ?? "") }.buttonStyle(Whole()).accessibilityLabel("Open team \(t.name)")
            }
            Title("Admins", more: "Add") { sheet = .admin }
            Rows(list: store.admins) { p in Row(face: p.name, title: p.name + (p.me ? " (you)" : ""), note: p.mail ?? "Runs the whole club", arrow: false).contextMenu { if !p.me { Button("Remove as admin", systemImage: "person.badge.minus", role: .destructive) { withAnimation { store.removeAdmin(p) } } } } }
            Title("People and sharing")
            VStack(spacing: 0) {
                line("person.2.fill", "Everybody", "\(store.people.count)", .people); Thin()
                if store.real { line("person.badge.plus", "Invite a coach or admin", "", .admin) } else {
                    ShareLink(item: URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/app/dashboard.html#club/u13")!) { Row(icon: "square.and.arrow.up", title: "Share club page", arrow: false) }.buttonStyle(Whole()); Thin()
                    Button { Fan.on(true) } label: { Row(icon: "eye.fill", title: "See it as a supporter") }.buttonStyle(Whole())
                }
            }.group()
            Title("Video and plan")
            VStack(spacing: 0) {
                line("play.rectangle.fill", "YouTube", YouTube.shared.channel?.name ?? "Not connected", .youtube); Thin()
                line("rectangle.stack.fill", "Plan and games", store.c.games == 0 ? "No plan" : "\(store.usedGames) of \(store.c.games)", .plan)
            }.group()
            Title("You")
            line("person.crop.circle.fill", "Your account", store.c.me, .account).group()
            if !store.real { Text("Demo club. What you change stays on this phone until there are real logins.").small().padding(.top, 24) }
        }
        .onAppear { if UserDefaults.standard.integer(forKey: "youtube") > 0 { sheet = .youtube } }      // for the pictures of the build
        .sheet(item: $sheet) { s in
            switch s {
            case .club: ClubEdit(name: store.c.name, colour: store.c.colour)
            case .account: AccountSheet(me: store.c.me)
            case .people: PeopleSheet()
            case .team: TeamEdit(show: show)
            case .plan: PlanSheet()
            case .youtube: YouTubeSheet()
            case .admin: if store.real { StaffInvite() } else { AdminSheet() }
            }
        }
    }
    @ViewBuilder private func line(_ i: String, _ t: String, _ v: String, _ w: Which) -> some View {
        Button { sheet = w } label: { Row(icon: i, title: t, value: v) }.buttonStyle(Whole()).accessibilityLabel(t).accessibilityValue(v)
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

/// Somebody else who may do everything.
struct AdminSheet: View {
    @Environment(Store.self) private var store
    @State private var p = Person(name: "", role: .admin)
    @State private var mail = ""
    var body: some View {
        Edit(title: "New admin", ok: !p.name.trimmingCharacters(in: .whitespaces).isEmpty && mail.contains("@"), save: { p.mail = mail.trimmingCharacters(in: .whitespaces); withAnimation { store.addAdmin(p) } }) {
            Section { TextField("Name", text: $p.name).textContentType(.name).autocorrectionDisabled(); TextField("Email", text: $mail).textContentType(.emailAddress).keyboardType(.emailAddress).textInputAutocapitalization(.never).autocorrectionDisabled() } footer: { Text("An admin can film, go live, change every team, add admins and see the plan. No email is sent yet: that starts with the club accounts.") }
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
            Section { Toggle("Supporters can join", isOn: $parents).tint(Brand.orange) } footer: { Text("You can change this later on the team page.") }
        }.presentationDetents([.medium])
    }
}

struct AccountSheet: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State var me: String
    @State private var sure = false
    @AppStorage("demo") private var demo = false
    @State private var gone = false
    @State private var why = ""
    private let a = Account.shared
    var body: some View { if let m = a.me { real(m) } else { sample } }
    private func real(_ m: Server.Me) -> some View {
        Edit(title: "Your account", ok: !store.real || !me.trimmingCharacters(in: .whitespaces).isEmpty, save: { if store.real { store.c.me = me.trimmingCharacters(in: .whitespaces) } }) {
            Section("You") { TextField("Your name", text: $me).textContentType(.name).autocorrectionDisabled().disabled(!store.real); LabeledContent("Email", value: m.email) }
            if m.clubs.count > 1 { Section("Club on the screen") { ForEach(m.clubs, id: \.id) { k in Button { a.pick(k.id); dismiss() } label: { HStack { Text(k.name); Spacer(); if k.id == a.club?.id { Image(systemName: "checkmark") } } } } } }
            Section { Button("Sign out") { dismiss(); Task { await a.out() } } }
            Section { Button("Delete my account", role: .destructive) { gone = true } } footer: { Text(why.isEmpty ? "Your name, email and access are deleted. The matches stay with the club." : why) }
        }.confirmationDialog("Delete your account?", isPresented: $gone, titleVisibility: .visible) { Button("Delete", role: .destructive) { Task { if let w = await a.delete() { why = w } else { dismiss() } } } }
    }
    private var sample: some View {
        @Bindable var st = store
        return Edit(title: "Your account", ok: !me.trimmingCharacters(in: .whitespaces).isEmpty, save: {
            store.c.me = me.trimmingCharacters(in: .whitespaces)
            for t in store.c.teams.indices { for p in store.c.teams[t].people.indices where store.c.teams[t].people[p].me { store.c.teams[t].people[p].name = store.c.me } }
        }) {
            Section { TextField("Your name", text: $me).textContentType(.name).autocorrectionDisabled(); LabeledContent("Role", value: "Club admin") } header: { Text("You") } footer: { Text(Role.admin.can) }
            Section { Toggle("Someone wants to join", isOn: $st.c.tellJoin); Toggle("A match is ready to watch", isOn: $st.c.tellReady); Toggle("Camera is low or too warm", isOn: $st.c.tellCamera) } header: { Text("Messages") } footer: { Text("Messages start when there are real logins.") }.tint(Brand.orange)
            if a.base != nil { Section { Button("Sign in") { dismiss(); demo = false } } footer: { Text("Leaves the sample club.") } }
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
            HStack { Text("Plan and games").font(.head(26)); Spacer(); RoundButton(icon: "xmark", name: "Close") { dismiss() } }
            if all == 0 { VStack(alignment: .leading, spacing: 26) { Text("This club has no plan. Going live on YouTube and recording on the phone work without one. With a plan the recordings are kept for the whole team.").foregroundStyle(Brand.mute); if store.real { PlanHelp() } }.padding(.top, 18) } else { VStack(alignment: .leading, spacing: 6) {
                Text("Games this month").small()
                HStack(alignment: .firstTextBaseline, spacing: 6) { Mark("\(n)", 42); Text("of \(all)").font(.text(19)).foregroundStyle(Brand.mute); Spacer() }
                HStack(spacing: 5) { ForEach(0..<all, id: \.self) { i in Capsule().fill(i < n ? Brand.cream : Color(white: 0.24)).frame(height: 8) } }
            }.padding(.top, 18)
            VStack(alignment: .leading, spacing: 12) { point("Live and recording count as one game"); point("Matches stay as long as the club has a plan"); point("All teams share the games") }.padding(.top, 22) }
            Spacer(minLength: 16)
            if !store.real { Text("Sample plan. Nothing is on sale yet.").small() }
        }.padding(22).presentationDetents([.height(all == 0 && store.real ? 600 : 400)])
    }
    private func point(_ t: String) -> some View { HStack(spacing: 12) { Image(systemName: "checkmark").font(.footnote.weight(.bold)).frame(width: 20); Text(t) } }
}
