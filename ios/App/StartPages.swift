import AuthenticationServices
import SwiftUI

/// The first page asks one thing: watch, or run a team? Watching needs no account.
struct StartPage: View {
    @Environment(\.webAuthenticationSession) private var web
    @Binding var want: String
    @AppStorage("demo") private var demo = false
    private let a = Account.shared
    @State private var mail = ""
    @State private var code = ""
    @State private var step: Int            // 0 watch or run, 1 how to sign in, 2 email, 3 code
    @State private var up = false           // the camera comes up when the page opens
    @Environment(\.accessibilityReduceMotion) private var calm
    @FocusState private var typing: Bool
    init(want: Binding<String>) { _want = want; _step = State(initialValue: Account.shared.base != nil && (Account.shared.invite != nil || ["run", "in"].contains(want.wrappedValue)) ? 1 : 0) }
    private var head: String { step == 0 ? "What do you want to do?" : step == 1 ? a.invite != nil ? "You are invited" : want == "run" ? "Your team on Hauk" : "Sign in" : step == 2 ? "Your email" : "Your code" }
    private var line: String { step == 0 ? "" : step == 1 ? a.invite != nil ? "Sign in, and you are in your team." : "Do you have a plan from our website? Use the same Google account, then it is here by itself." : step == 2 ? "We send you a code. No password to remember." : "We sent it to \(mail). It works for 10 minutes." }
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            // our own ground: the orange, the name and the camera; smaller as soon as somebody types
            Color.clear.frame(maxWidth: .infinity, minHeight: 104, maxHeight: .infinity)
                .overlay {
                    VStack(alignment: .leading, spacing: 0) {
                        HStack { if step > 0 { RoundButton(icon: "chevron.left", name: "Back") { a.trouble = ""; code = ""; if step == 1 { want = ""; a.invite = nil }; step -= 1 } }; Spacer(); if step > 0 { Word(width: 112) } }.frame(height: 48).padding(.horizontal, Brand.side)
                        if step == 0 { Word(width: nil).padding(.top, 8).padding(.horizontal, Brand.side).transition(.opacity) }
                        if step == 1, a.invite == nil {
                            VStack(alignment: .leading, spacing: 12) { good("dot.radiowaves.left.and.right", "Go live on YouTube"); good("play.rectangle.on.rectangle.fill", "Keep your games in one place"); good("person.3.fill", "Players and supporters watch") }.padding(.top, 18).padding(.horizontal, Brand.side).layoutPriority(1).transition(.opacity)
                        }
                        Spacer(minLength: 10)
                        if step < 2 { FrontCam().padding(.horizontal, step == 0 ? 4 : 56).frame(maxWidth: .infinity).offset(y: up ? 26 : 90).opacity(up ? 1 : 0).transition(.opacity) }
                    }
                }
                .background { Brand.orange.overlay { PitchLines() }.clipped().ignoresSafeArea(edges: .top) }.zIndex(1)
            VStack(alignment: .leading, spacing: 0) {
            Text(head).font(.system(size: step == 0 ? 30 : 34, weight: .bold)).lineLimit(1).minimumScaleFactor(0.6).accessibilityAddTraits(.isHeader).padding(.top, step < 2 ? 50 : 28)
            if !line.isEmpty { Text(line).foregroundStyle(Brand.mute).padding(.top, 10) }
            if step == 2 { field(TextField("name@example.com", text: $mail).textContentType(.emailAddress).keyboardType(.emailAddress).textInputAutocapitalization(.never)) }
            if step == 3 { field(TextField("6 numbers", text: $code).textContentType(.oneTimeCode).keyboardType(.numberPad).monospacedDigit()) }
            Text(a.trouble).font(.subheadline.weight(.semibold)).frame(minHeight: step == 0 ? 0 : 44, alignment: .leading)
            VStack(spacing: 12) {
                if step == 0 {
                    big("play.fill", "Watch games", "No account needed", .white, .black) { if a.base == nil { Fan.on(true) }; want = "watch" }
                    big("video.fill", "I run a team", "Film your games and share them", Brand.card2, .white) { want = "run"; if a.base == nil { Fan.on(false) } else { step = 1 } }
                    if a.base != nil { Button("I have an account or a plan") { want = "in"; step = 1 }.fontWeight(.semibold).foregroundStyle(Brand.mute).frame(maxWidth: .infinity, minHeight: 48).buttonStyle(Whole()) }
                } else if step == 1 {
                    Button { Task { await a.google { u, s in try await web.authenticate(using: u, callback: .customScheme(s), preferredBrowserSession: nil, additionalHeaderFields: [:]) } } } label: {
                        HStack(spacing: 10) { Image(uiImage: Pic.load("google-g.webp")).resizable().frame(width: 20, height: 20).accessibilityHidden(true); Text(a.busy ? "One moment" : "Continue with Google") }.font(.body.weight(.semibold)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 54).background(.white, in: .rect(cornerRadius: Brand.r))
                    }.buttonStyle(Press())
                    if Sample.t.email != false { WideButton(title: "Continue with email") { a.trouble = ""; step = 2 } }
                    if want == "run", a.invite == nil { Button("Look around in a sample club") { Fan.on(false); demo = true }.fontWeight(.semibold).foregroundStyle(Brand.mute).frame(maxWidth: .infinity, minHeight: 48).buttonStyle(Whole()) }
                } else {
                    WideButton(title: a.busy ? "One moment" : step == 2 ? "Send code" : "Sign in", fill: .white, ink: .black) { Task { if step == 2 { mail = mail.trimmingCharacters(in: .whitespaces); if await a.code(mail) { step = 3 } } else { await a.email(mail, code) } } }.disabled(step == 2 ? !mail.contains("@") : code.count < 6)
                }
            }.disabled(a.busy).padding(.top, 20)
            }.padding(.horizontal, Brand.side).padding(.bottom, 12)
        }.background(Brand.back.ignoresSafeArea()).animation(.snappy, value: step)
            .onChange(of: a.invite) { if a.invite != nil, step == 0 { step = 1 } }
            .onAppear { withAnimation(calm ? nil : .spring(duration: 0.8, bounce: 0.22).delay(0.1)) { up = true } }
    }
    private func good(_ i: String, _ t: String) -> some View { HStack(spacing: 12) { Image(systemName: i).font(.body.weight(.semibold)).frame(width: 34); Text(t).font(.headline) }.foregroundStyle(.white).accessibilityElement(children: .combine) }
    private func big(_ i: String, _ t: String, _ n: String, _ fill: Color, _ ink: Color, _ act: @escaping () -> Void) -> some View {
        Button(action: act) {
            HStack(spacing: 16) { Image(systemName: i).font(.title2).frame(width: 36); VStack(alignment: .leading, spacing: 2) { Text(t).font(.title3.bold()); Text(n).font(.subheadline).opacity(0.7) }; Spacer(minLength: 0) }.foregroundStyle(ink).padding(.horizontal, 20).frame(height: 88).background(fill, in: .rect(cornerRadius: Brand.r)).contentShape(.rect)
        }.buttonStyle(Press()).accessibilityElement(children: .combine)
    }
    private func field(_ f: some View) -> some View { f.font(.title3).autocorrectionDisabled().focused($typing).padding(.horizontal, 16).frame(height: 56).card().padding(.top, 20).onAppear { typing = true } }
}

/// The name as a picture, in our own letters. Without a width it goes from side to side.
struct Word: View {
    let width: CGFloat?
    var body: some View { Image(uiImage: Pic.load("word.webp")).resizable().scaledToFit().frame(maxWidth: width ?? .infinity).accessibilityElement().accessibilityLabel(Brand.name).accessibilityAddTraits(.isHeader) }
}
struct FrontCam: View { var body: some View { Image(uiImage: Pic.load("front.webp")).resizable().scaledToFit().accessibilityHidden(true) } }

/// A football pitch on our orange, seen from the camera's place: mown stripes, the halfway line and the centre circle.
struct PitchLines: View {
    var body: some View {
        Canvas { c, z in
            let w = z.width, h = z.height, top = h * 0.50, n = 9
            for i in stride(from: 0, to: n, by: 2) {
                func x(_ k: Int, _ wide: CGFloat) -> CGFloat { w / 2 + (CGFloat(k) / CGFloat(n) - 0.5) * wide }
                c.fill(Path { p in p.move(to: .init(x: x(i, w * 1.5), y: top)); p.addLine(to: .init(x: x(i + 1, w * 1.5), y: top)); p.addLine(to: .init(x: x(i + 1, w * 4), y: h)); p.addLine(to: .init(x: x(i, w * 4), y: h)); p.closeSubpath() }, with: .color(.black.opacity(0.07)))
            }
            c.stroke(Path { p in p.move(to: .init(x: 0, y: top)); p.addLine(to: .init(x: w, y: top)) }, with: .color(.white.opacity(0.5)), lineWidth: 2)
            c.stroke(Path(ellipseIn: CGRect(x: -w * 0.12, y: h * 0.60, width: w * 1.24, height: h * 0.42)), with: .color(.white.opacity(0.5)), lineWidth: 3)
        }.accessibilityHidden(true)
    }
}

/// How a plan that was paid on the website comes into the app: the same Google account, nothing to type.
struct PlanHelp: View {
    @AppStorage("want") private var want = ""
    @State private var looked = false
    private let a = Account.shared
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text("Paid on our website?").font(.headline)
            Text("The plan comes by itself when you use the same Google account here.").small().padding(.top, 4)
            VStack(spacing: 0) { Row(icon: "person.crop.circle", title: a.me?.email ?? "", note: "You are signed in with this", arrow: false) }.group().padding(.top, 14)
            if looked { Text("Nothing new yet. After paying it can take a minute.").font(.subheadline.weight(.semibold)).padding(.top, 12) }
            WideButton(title: "Look again") { Task { looked = false; await a.sync(); looked = true } }.padding(.top, 14)
            WideButton(title: "Use another Google account") { Task { await a.out(); want = "in" } }.padding(.top, 10)
        }
    }
}

/// Signed in to run a team: two names, one choice, done.
struct NewPage: View {
    @Binding var want: String
    private let a = Account.shared
    @State private var club = ""
    @State private var team = ""
    @State private var all = false
    var body: some View {
        let own = a.me?.clubs.first { $0.admin }, ready = !team.isEmpty && (own != nil || !club.isEmpty) && !a.busy
        Page(title: "Your team") { if own == nil { RoundButton(icon: "xmark", name: "Close") { a.trouble = ""; want = "watch" } } } content: {
            if own == nil { Title("Name of the club"); field("For example Northvale FC", $club) }
            Title("Name of the team"); field("For example First team or U13", $team)
            Title("Who can watch your games?")
            VStack(spacing: 0) { choice("lock.fill", "Only the team", "People you let in", !all) { all = false }; Thin(); choice("globe", "Everyone", "Like YouTube, no account needed", all) { all = true } }.group()
            Text("You can change this at any time. For children, ask the parents before you choose Everyone.").small().padding(.top, 12)
            WideButton(title: a.busy ? "One moment" : "Start", fill: .white, ink: .black) { Task { await a.make(club, team, open: all) } }.disabled(!ready).opacity(ready ? 1 : 0.4).padding(.top, 28)
            Text(a.trouble).font(.subheadline.weight(.semibold)).padding(.top, 14)
        }
    }
    private func field(_ t: String, _ b: Binding<String>) -> some View { TextField(t, text: b).autocorrectionDisabled().frame(height: 54).group() }
    private func choice(_ i: String, _ t: String, _ n: String, _ on: Bool, _ act: @escaping () -> Void) -> some View {
        Button(action: act) { HStack(spacing: 0) { Row(icon: i, title: t, note: n, arrow: false); Image(systemName: on ? "checkmark.circle.fill" : "circle").font(.title2).foregroundStyle(on ? .white : Brand.mute) } }.buttonStyle(Whole()).accessibilityAddTraits(on ? .isSelected : [])
    }
}

/// Everybody who is in no team: watches what is public. With or without an account.
struct GuestHome: View {
    @Binding var want: String
    @State private var tab = UserDefaults.standard.integer(forKey: "tab")
    var body: some View {
        TabView(selection: $tab) {
            Tab("Watch", systemImage: "play.rectangle.fill", value: 0) { WatchPage(run: { want = "run" }, open: {}) }
            Tab("You", systemImage: "person.crop.circle", value: 3) { GuestPage(want: $want) }
        }.tabBarMinimizeBehavior(.onScrollDown).overlay(alignment: .bottom) { ToastView().padding(.bottom, 74) }
    }
}
struct GuestPage: View {
    @Binding var want: String
    private let a = Account.shared
    @State private var link = ""
    @State private var ask = false
    @State private var account = false
    @State private var side: Server.Side?
    var body: some View {
        Page(title: "You") { EmptyView() } content: {
            if let m = a.me { Button { account = true } label: { Row(face: m.name, title: m.name, note: "Your account") }.buttonStyle(Whole()).group().padding(.top, 8) }
            if !a.waiting.isEmpty { Title("Almost there"); VStack(spacing: 0) { ForEach(a.waiting, id: \.self) { Row(icon: "clock.fill", title: $0, note: "A coach still has to let you in", arrow: false) } }.group() }
            Title("Teams you follow")
            if a.teams.isEmpty { Text("None yet. Tap Follow on a team you like, and its games come first.").small() } else { Rows(list: a.teams) { t in Button { side = t } label: { SideRow(t: t) }.buttonStyle(Whole()) } }
            Title("Are you in a team?")
            VStack(spacing: 0) {
                Button { ask = true } label: { Row(icon: "link", title: "I got an invitation", note: "Player, family or coach") }.buttonStyle(Whole()); Thin()
                Button { want = "run" } label: { Row(icon: "video.fill", title: "I run a team", note: "Film your games and share them") }.buttonStyle(Whole())
            }.group()
            if a.me == nil { WideButton(title: "I have an account or a plan") { want = "in" }.padding(.top, 28) } else { PlanHelp().padding(.top, 34) }
        }
        .sheet(isPresented: $account) { AccountSheet(me: a.me?.name ?? "") }
        .fullScreenCover(item: $side) { SidePage(t: $0) {} }
        .sheet(isPresented: $ask) {
            VStack(alignment: .leading, spacing: 0) {
                HStack { Text("Your invitation").font(.title.bold()); Spacer(); RoundButton(icon: "xmark", name: "Close") { ask = false } }
                Text("Tap the link your coach sent you. Or paste it here.").small().padding(.top, 6)
                TextField("Paste the link", text: $link).autocorrectionDisabled().textInputAutocapitalization(.never).frame(height: 54).group().padding(.top, 18)
                Text(a.trouble).font(.subheadline.weight(.semibold)).padding(.top, 12)
                Spacer(minLength: 12)
                WideButton(title: "Join", fill: .white, ink: .black) { if let c = Account.code(in: link) { a.trouble = ""; ask = false; Task { try? await Task.sleep(for: .milliseconds(450)); a.invite = c } } else { a.trouble = "That is not an invitation link." } }.disabled(link.isEmpty).opacity(link.isEmpty ? 0.4 : 1)
            }.padding(22).presentationDetents([.medium]).onAppear { a.trouble = "" }
        }
    }
}

/// An invitation that was opened: who are you in this team?
struct JoinSheet: View {
    let code: String
    private let a = Account.shared
    @State private var i: Account.Invited?
    @State private var role = Role.parent
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack { VStack(alignment: .leading, spacing: 0) { Text(i?.team ?? "Invitation").font(.title.bold()); Text(i?.club ?? "").small() }; Spacer(); RoundButton(icon: "xmark", name: "Close") { a.invite = nil } }
            if let i {
                if let r = i.role { Text("You are invited as \(r == "admin" ? "club admin" : "coach").").padding(.top, 20) } else {
                    if i.parents { Picker("I am", selection: $role) { Text("Supporter").tag(Role.parent); Text("Player").tag(Role.player) }.pickerStyle(.segmented).controlSize(.large).padding(.top, 20) }
                    Text(role.can).small().padding(.top, 12)
                }
            }
            Text(a.trouble).font(.subheadline.weight(.semibold)).padding(.top, 12)
            Spacer(minLength: 12)
            WideButton(title: a.busy ? "One moment" : "Join", fill: .white, ink: .black) { Task { await a.join(code, i?.role == nil ? role : nil) } }.disabled(i == nil || a.busy).opacity(i == nil ? 0.4 : 1)
        }.padding(22).presentationDetents([.medium]).task { i = await a.look(code); if i?.parents == false { role = .player } }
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
    @State private var film: Game?
    var body: some View {
        Button { if g.air == true { var x = g; x.live = true; x.cloud = 1; x.films = nil; film = x } else if let y = g.yt, let u = URL(string: "https://youtu.be/" + y) { UIApplication.shared.open(u) } } label: {
            VStack(alignment: .leading, spacing: 14) {
                HStack(spacing: 8) { Circle().fill(Brand.orange).frame(width: 10, height: 10); Text("Live now").font(.subheadline.weight(.semibold)); Spacer(); Text(g.comp).small() }
                HStack(spacing: 12) { VStack(alignment: .leading, spacing: 2) { Text(g.home ? store.c.name : g.opp); Text(g.home ? g.opp : store.c.name) }.font(.title3.bold()).lineLimit(1); Spacer(); if let a = g.us, let b = g.them { VStack(alignment: .trailing, spacing: 2) { Text("\(g.home ? a : b)"); Text("\(g.home ? b : a)") }.font(.title3.bold()).monospacedDigit() } }
                HStack(spacing: 8) { Image(systemName: "play.fill"); Text("Watch live") }.font(.body.weight(.semibold)).foregroundStyle(.black).frame(maxWidth: .infinity).frame(height: 54).background(.white, in: .rect(cornerRadius: Brand.r2))
            }.padding(16).card().contentShape(.rect)
        }.buttonStyle(Press()).accessibilityElement(children: .combine).fullScreenCover(item: $film) { OwnFilm(g: $0) }
    }
}
