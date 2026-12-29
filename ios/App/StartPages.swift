import AuthenticationServices
import SwiftUI

/// The first page: the same way in for coaches, players and supporters. The club decides what somebody sees.
struct StartPage: View {
    @Environment(\.webAuthenticationSession) private var web
    let demo: () -> Void
    private let a = Account.shared
    @State private var mail = ""
    @State private var code = ""
    @State private var step = 0            // 0 choose, 1 email, 2 code
    @FocusState private var typing: Bool
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { if step > 0 { RoundButton(icon: "chevron.left", name: "Back") { a.trouble = ""; code = ""; step -= 1 } }; Spacer() }.frame(height: 48)
            Spacer()
            Text(step == 0 ? "Every match of\nyour team." : step == 1 ? "Your email" : "Your code").font(.system(size: 40, weight: .bold)).accessibilityAddTraits(.isHeader)
            Text(step == 0 ? a.invite == nil ? "One app for coaches, players and fans." : "You are invited. Sign in to join." : step == 1 ? "We send you a code. No password to remember." : "We sent it to \(mail). It works for 10 minutes.").foregroundStyle(Brand.mute).padding(.top, 10)
            if step == 1 { field(TextField("name@example.com", text: $mail).textContentType(.emailAddress).keyboardType(.emailAddress).textInputAutocapitalization(.never)) }
            if step == 2 { field(TextField("6 numbers", text: $code).textContentType(.oneTimeCode).keyboardType(.numberPad).monospacedDigit()) }
            Text(a.trouble).font(.subheadline.weight(.semibold)).frame(minHeight: 44, alignment: .leading)
            Spacer()
            VStack(spacing: 12) {
                if step == 0 {
                    WideButton(title: a.busy ? "One moment" : "Continue with Google", fill: .white, ink: .black) { Task { await a.google { u, s in try await web.authenticate(using: u, callback: .customScheme(s), preferredBrowserSession: nil, additionalHeaderFields: [:]) } } }
                    WideButton(title: "Continue with email") { a.trouble = ""; step = 1 }
                    Button("Look around in a sample club", action: demo).fontWeight(.semibold).foregroundStyle(Brand.mute).frame(maxWidth: .infinity, minHeight: 48).buttonStyle(Whole())
                } else {
                    WideButton(title: a.busy ? "One moment" : step == 1 ? "Send code" : "Sign in", fill: .white, ink: .black) { Task { if step == 1 { mail = mail.trimmingCharacters(in: .whitespaces); if await a.code(mail) { step = 2 } } else { await a.email(mail, code) } } }.disabled(step == 1 ? !mail.contains("@") : code.count < 6)
                }
            }.disabled(a.busy)
        }.padding(.horizontal, Brand.side).padding(.bottom, 12).background(Brand.back.ignoresSafeArea()).animation(.snappy, value: step)
    }
    private func field(_ f: some View) -> some View { f.font(.title3).autocorrectionDisabled().focused($typing).padding(.horizontal, 16).frame(height: 56).card().padding(.top, 20).onAppear { typing = true } }
}

/// Signed in, but in no team yet: open an invitation, or start a club.
struct NewPage: View {
    private let a = Account.shared
    @State private var club = ""
    @State private var team = ""
    @State private var link = ""
    @State private var new = false
    @State private var account = false
    var body: some View {
        let own = a.me?.clubs.first { $0.admin }
        Page(title: "Welcome") { RoundButton(icon: "person.crop.circle", name: "Your account") { account = true } } content: {
            if !a.waiting.isEmpty {
                Title("Almost there")
                VStack(spacing: 0) { ForEach(a.waiting, id: \.self) { Row(icon: "clock.fill", title: $0, note: "A coach still has to let you in", arrow: false) } }.group()
                WideButton(title: "Look again") { Task { await a.sync() } }.padding(.top, 12)
            }
            if own == nil {
                Title("I have an invitation")
                TextField("Paste the link", text: $link).autocorrectionDisabled().textInputAutocapitalization(.never).frame(height: 54).group()
                WideButton(title: "Join", fill: .white, ink: .black) { if let c = Account.code(in: link) { a.invite = c } else { a.trouble = "That is not an invitation link." } }.disabled(link.isEmpty).opacity(link.isEmpty ? 0.4 : 1).padding(.top, 12)
            }
            Title(own == nil ? "I run a club" : "Your first team")
            VStack(spacing: 0) {
                if own == nil { TextField("Club name", text: $club).frame(height: 54); Divider() }
                TextField("First team, for example U13 Boys", text: $team).frame(height: 54)
            }.autocorrectionDisabled().group()
            WideButton(title: a.busy ? "One moment" : own == nil ? "Start the club" : "Add the team") { Task { await a.make(club, team) } }.disabled(a.busy || team.isEmpty || own == nil && club.isEmpty).opacity(team.isEmpty || own == nil && club.isEmpty ? 0.4 : 1).padding(.top, 12)
            Text(a.trouble).font(.subheadline.weight(.semibold)).padding(.top, 14)
        }.sheet(isPresented: $account) { AccountSheet(me: a.me?.name ?? "") }
    }
}

/// The shirts of a team: tap one, tap again for none.
struct Numbers: View {
    let list: [String]
    @Binding var no: String
    var body: some View {
        LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 8), count: 6), spacing: 8) { ForEach(list, id: \.self) { n in
            Button { no = no == n ? "" : n } label: { Text(n).font(.body.weight(.semibold)).frame(maxWidth: .infinity).frame(height: 48).foregroundStyle(no == n ? .black : .white).background(no == n ? .white : Brand.card2, in: .rect(cornerRadius: Brand.r2)) }.buttonStyle(Press()).accessibilityLabel("Number \(n)").accessibilityAddTraits(no == n ? .isSelected : [])
        } }
    }
}

/// An invitation that was opened: who are you in this team?
struct JoinSheet: View {
    let code: String
    private let a = Account.shared
    @State private var i: Account.Invited?
    @State private var role = Role.parent
    @State private var no = ""
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { VStack(alignment: .leading, spacing: 0) { Text(i?.team ?? "Invitation").font(.title.bold()); Text(i?.club ?? "").small() }; Spacer(); RoundButton(icon: "xmark", name: "Close") { a.invite = nil } }
            if let i {
                if let r = i.role { Text("You are invited as \(r == "admin" ? "club admin" : "coach").").padding(.top, 20) } else {
                    if i.parents { Picker("I am", selection: $role) { Text("Supporter").tag(Role.parent); Text("Player").tag(Role.player) }.pickerStyle(.segmented).controlSize(.large).padding(.top, 20) }
                    Text(role == .parent ? "Follow a player" : "Your number").font(.headline).padding(.top, 22)
                    if role == .parent { Text("Family or friend? Pick the number. Or just join.").small().padding(.top, 2) }
                    if i.numbers.isEmpty { Text("The coach has not added the numbers yet. You can join without.").small().padding(.top, 6) }
                    ScrollView { Numbers(list: i.numbers, no: $no) }.padding(.top, 12)
                }
            }
            Text(a.trouble).font(.subheadline.weight(.semibold)).padding(.top, 12)
            Spacer(minLength: 12)
            WideButton(title: a.busy ? "One moment" : "Join", fill: .white, ink: .black) { Task { await a.join(code, i?.role == nil ? role : nil, no) } }.disabled(i == nil || a.busy).opacity(i == nil ? 0.4 : 1)
        }.padding(22).presentationDetents([.medium, .large]).task { i = await a.look(code); if i?.parents == false { role = .player } }
    }
}

/// A real invitation for one admin or coach. The link works only for that email address.
struct StaffInvite: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    private let a = Account.shared
    @State var role = Role.admin
    @State private var team = ""
    @State private var mail = ""
    @State private var link: URL?
    var body: some View {
        NavigationStack {
            Form {
                Section {
                    Picker("Role", selection: $role) { Text("Club admin").tag(Role.admin); Text("Coach").tag(Role.coach) }
                    if role == .coach { Picker("Team", selection: $team) { ForEach(store.c.teams) { Text($0.name).tag($0.id) } } }
                    TextField("Email", text: $mail).textContentType(.emailAddress).keyboardType(.emailAddress).textInputAutocapitalization(.never).autocorrectionDisabled()
                } footer: { Text(role.can + " The link works for 14 days, only for this email address.") }.disabled(link != nil)
                if let link { ShareLink(item: link) { Label("Send the link", systemImage: "square.and.arrow.up").fontWeight(.semibold) } } else {
                    Button("Make the link") { Task { link = await a.link(team: role == .coach ? team : nil, role: role, mail: mail) } }.disabled(!mail.contains("@"))
                    if !a.trouble.isEmpty { Text(a.trouble) }
                }
            }.navigationTitle("New admin or coach").navigationBarTitleDisplayMode(.inline).toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
        }.onAppear { a.trouble = ""; team = store.team.id }.presentationDetents([.medium, .large])
    }
}

/// On YouTube right now: the first thing everybody in the team sees.
struct LiveCard: View {
    @Environment(Store.self) private var store
    let g: Game
    var body: some View {
        Button { if let y = g.yt, let u = URL(string: "https://youtu.be/" + y) { UIApplication.shared.open(u) } } label: {
            VStack(alignment: .leading, spacing: 14) {
                HStack(spacing: 8) { Circle().fill(Brand.orange).frame(width: 10, height: 10); Text("Live now").font(.subheadline.weight(.semibold)); Spacer(); Text(g.comp).small() }
                HStack(spacing: 12) { VStack(alignment: .leading, spacing: 2) { Text(g.home ? store.c.name : g.opp); Text(g.home ? g.opp : store.c.name) }.font(.title3.bold()).lineLimit(1); Spacer(); if let a = g.us, let b = g.them { VStack(alignment: .trailing, spacing: 2) { Text("\(g.home ? a : b)"); Text("\(g.home ? b : a)") }.font(.title3.bold()).monospacedDigit() } }
                HStack(spacing: 8) { Image(systemName: "play.fill"); Text("Watch live") }.font(.body.weight(.semibold)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 54).background(.white, in: .rect(cornerRadius: Brand.r2))
            }.padding(16).card().contentShape(.rect)
        }.buttonStyle(Press()).accessibilityElement(children: .combine)
    }
}
