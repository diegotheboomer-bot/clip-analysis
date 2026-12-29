import SwiftUI
import UserNotifications

/// The same app for somebody who only watches. The role decides what is there: no camera, nothing to change, only the own team.
/// Until there are logins this is the sample parent Peter Kerr; "See it as a parent" on the club page switches it on ("viewer" in the settings).
enum Fan {
    static let team = "u13", name = "Peter Kerr", no = "12"
    static func on(_ v: Bool) { UserDefaults.standard.set(v, forKey: "viewer") }
}

/// A message on this phone 15 minutes before a match.
@MainActor @Observable final class Remind {
    static let shared = Remind()
    var on: Set<String> = []
    @ObservationIgnored private let c = UNUserNotificationCenter.current()
    func load() async { on = Set(await c.pendingNotificationRequests().map(\.identifier)) }
    func flip(_ g: Game, _ store: Store) async {
        if on.contains(g.id) { c.removePendingNotificationRequests(withIdentifiers: [g.id]); on.remove(g.id); return }
        let at = g.at.addingTimeInterval(-15 * 60)
        guard at > .now else { store.say("It starts in a few minutes"); return }
        guard (try? await c.requestAuthorization(options: [.alert, .sound])) == true else { store.say("Allow messages for Hauk in Settings"); return }
        let m = UNMutableNotificationContent()
        m.title = "\(store.c.name) v \(g.opp)"; m.body = "Starts at \(g.time)."; m.sound = .default
        let day = Calendar.current.dateComponents([.year, .month, .day, .hour, .minute], from: at)
        do { try await c.add(UNNotificationRequest(identifier: g.id, content: m, trigger: UNCalendarNotificationTrigger(dateMatching: day, repeats: false))); on.insert(g.id); store.say("You get a message 15 minutes before") } catch { store.say("That did not work. Try again") }
    }
}
struct RemindButton: View {
    @Environment(Store.self) private var store
    let g: Game
    var body: some View {
        let on = Remind.shared.on.contains(g.id)
        WideButton(title: on ? "Reminder is on" : "Remind me", icon: on ? "bell.fill" : "bell", inside: true) { Task { await Remind.shared.flip(g, store) } }.task { await Remind.shared.load() }
    }
}

struct FanPage: View {
    @Environment(Store.self) private var store
    @State private var account = false
    private let a = Account.shared
    var body: some View {
        if store.real { real } else { sample }
    }
    private var real: some View {
        Page(title: "You") { EmptyView() } content: {
            Button { account = true } label: { Row(face: store.c.me, title: store.c.me, note: "Your account") }.buttonStyle(Whole()).group().padding(.top, 8)
            ForEach(a.me?.clubs ?? [], id: \.id) { k in
                Title(k.name)
                VStack(spacing: 0) { ForEach(Array(k.teams.enumerated()), id: \.element.id) { i, t in
                    if i > 0 { Thin() }
                    Button { if !t.waiting { a.pick(k.id); store.c.cur = t.id } } label: { Row(icon: t.waiting ? "clock.fill" : "tshirt.fill", title: t.name, note: t.waiting ? "A coach still has to let you in" : Person(name: "", role: Role(key: t.role) ?? .player, no: t.no).detail, value: !t.waiting && t.id == store.c.cur ? "Shown" : "", arrow: false) }.buttonStyle(Whole())
                } }.group()
            }
            Text("Another team? Open the invitation of that team on this phone.").small().padding(.top, 14)
        }.sheet(isPresented: $account) { AccountSheet(me: store.c.me) }
    }
    private var sample: some View {
        let t = store.team
        return Page(title: "You") { EmptyView() } content: {
            Row(face: Fan.name, title: Fan.name, note: "Parent", arrow: false).group().padding(.top, 8)
            Title("You follow")
            VStack(spacing: 0) {
                Row(icon: "tshirt.fill", title: store.name(Fan.no), note: "Number \(Fan.no)", arrow: false); Thin()
                Row(icon: "shield.fill", title: store.c.name, note: t.name, arrow: false)
            }.group()
            Text("You were invited by the club. When it makes you a coach, filming and the team pages appear here, in the same app.").small().padding(.top, 14)
            WideButton(title: "Back to the coach view") { Fan.on(false) }.padding(.top, 28)
            Text("Sample parent. With the club accounts everybody sees only what belongs to their role.").small().padding(.top, 14)
        }
    }
}
