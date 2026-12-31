import SwiftUI

/// The club: teams, squads, matches and the people who joined. A sample club, kept on this phone until there are real logins.
enum Role: String, Codable, CaseIterable, Identifiable {
    case admin = "Club admin", coach = "Coach", player = "Player", parent = "Supporter"
    var id: String { rawValue }
    var can: String {
        switch self {
        case .admin: "Runs the whole club: teams, people, camera and plan."
        case .coach: "Runs the team: films, plans matches, changes the squad and lets people in."
        case .player: "Watches the matches of the team."
        case .parent: "Watches the matches: family, friends, fans."
        }
    }
    /// Clubs that were saved on the phone before 29 December still say "Parent".
    init(from d: Decoder) throws { let s = try d.singleValueContainer().decode(String.self); self = Role(rawValue: s) ?? (s == "Parent" ? .parent : .player) }
    var staff: Bool { self == .admin || self == .coach }
    /// The word for it on the server.
    var key: String { switch self { case .admin: "admin"; case .coach: "coach"; case .player: "player"; case .parent: "parent" } }
    init?(key: String) { guard let r = Role.allCases.first(where: { $0.key == key }) else { return nil }; self = r }
}
struct Person: Codable, Identifiable, Equatable {
    var id = UUID().uuidString
    var name: String
    var role: Role
    var no = ""
    var me = false
    var mail: String?
    var detail: String { if let mail, !me { return mail }; return no.isEmpty || role == .parent ? role.rawValue : "\(role.rawValue), number \(no)" }
}
struct Shirt: Codable, Identifiable, Equatable {
    var id = UUID().uuidString
    var no: String
    var name: String
    var pos = ""
    static let places = ["Goalkeeper", "Defender", "Midfielder", "Forward"]
}
struct Game: Codable, Identifiable, Equatable {
    var id = UUID().uuidString
    var opp: String
    var at: Date
    var home = true
    var comp = "League"
    var us: Int?
    var them: Int?
    var done = false
    var img: String?
    var real = false
    var yt: String?               // the video on YouTube, when the match was live
    var films: [String]?          // recordings that are only on this phone
    var keep: Bool?               // they still have to go to the club's own place at Hauk
    var cloud: Int?               // how many recordings are there
    var live: Bool?               // being filmed and shown right now
    var air: Bool?                // the live picture is at Hauk itself, not only on YouTube
    var open: Bool?               // false: only the team, although the team shows its games to everybody
    var link: String?             // the key of the private link: whoever has the link can watch
    var views: Int?
    var score: String? { if let us, let them { "\(us)–\(them)" } else { nil } }
    static let uk = Locale(identifier: "en_GB")
    var day: String { at.formatted(.dateTime.day().month(.abbreviated).locale(Game.uk)) }
    var when: String { at.formatted(.dateTime.weekday(.wide).day().month(.abbreviated).locale(Game.uk)) }
    var time: String { at.formatted(.dateTime.hour(.twoDigits(amPM: .omitted)).minute(.twoDigits).locale(Game.uk)) }
}
struct Team: Codable, Identifiable, Equatable {
    var id = UUID().uuidString
    var name: String
    var squad: [Shirt] = []
    var people: [Person] = []
    var asks: [Person] = []
    var games: [Game] = []
    var parents = true, first = true
    var mine: Role?               // what I am in this team, with a real account
    var no: String?               // my number, when the coach filled it in
    var open: Bool?               // the games are shown to everybody, also without an account
    var waiting: [Person] { asks.filter { parents || $0.role != .parent } }
    var members: [Person] { people.filter { parents || $0.role != .parent } }
    var planned: [Game] { games.filter { !$0.done && $0.live != true }.sorted { $0.at < $1.at } }
    var played: [Game] { games.filter(\.done).sorted { $0.at > $1.at } }
}
struct Club: Codable {
    var name = "Northvale FC", colour = 0, me = "Alex Moreno", teams: [Team] = [], cur = "u13", games = 10
    var id: String?, boss: Bool?, used: Int?, plan: String?      // only a real club has these
    var tellJoin = true, tellReady = true, tellCamera = true
    static let colours: [Color] = [.white, Color(red: 0.84, green: 0.15, blue: 0.24), Color(red: 0.12, green: 0.37, blue: 0.75), Color(red: 0.18, green: 0.62, blue: 0.36), Color(red: 0.95, green: 0.76, blue: 0.19), Color(red: 0.48, green: 0.25, blue: 0.63)]

    static func sample(_ names: [String: String]) -> Club {
        func on(_ m: Int, _ d: Int, _ h: Int, _ min: Int = 0) -> Date { Calendar.current.date(from: DateComponents(year: 2026, month: m, day: d, hour: h, minute: min)) ?? .now }
        func list(_ s: String) -> [Shirt] { s.split(separator: ",").map { x in let w = x.split(separator: " ", maxSplits: 2).map(String.init); return Shirt(no: w[0], name: w[2], pos: ["GK": "Goalkeeper", "DF": "Defender", "MF": "Midfielder", "FW": "Forward"][w[1]] ?? "") } }
        func played(_ o: String, _ d: Date, _ a: Int, _ b: Int, _ i: String, _ home: Bool = true, _ comp: String = "League", real: Bool = false) -> Game { Game(opp: o, at: d, home: home, comp: comp, us: a, them: b, done: true, img: i, real: real) }
        let alex = Person(name: "Alex Moreno", role: .admin, me: true)
        let place = ["GK": "Goalkeeper", "12": "Defender", "28": "Defender", "35": "Defender", "36": "Defender", "20": "Midfielder", "37": "Midfielder", "40": "Midfielder", "43": "Midfielder", "65": "Forward", "82": "Forward", "84": "Forward"]
        let kids = names.keys.sorted { (Int($0) ?? 0) < (Int($1) ?? 0) }.map { Shirt(no: $0 == "GK" ? "1" : $0, name: names[$0] ?? "", pos: place[$0] ?? "") }
        var c = Club()
        c.teams = [
            Team(id: "u13", name: "U13 Boys", squad: kids,
                 people: [alex, Person(name: "Sam Ortiz", role: .coach), Person(name: "Jonas Weber", role: .player, no: "84"), Person(name: "Kai Jensen", role: .player, no: "20"), Person(name: "Daniel Osei", role: .player, no: "40"), Person(name: "Peter Kerr", role: .parent, no: "12"), Person(name: "Ana Ramos", role: .parent, no: "28"), Person(name: "Grace Clarke", role: .parent, no: "37")],
                 asks: [Person(name: "Maya Lindqvist", role: .parent, no: "82"), Person(name: "Theo Brandt", role: .player, no: "1")],
                 games: [Game(opp: "Westgate Colts", at: on(12, 31, 11)), Game(opp: "Brookfield", at: on(12, 31, 9, 45).addingTimeInterval(7 * 86400), home: false, comp: "Cup"),
                         played("Riverside Rovers", on(12, 17, 18), 1, 1, "last2.webp", false, real: true), played("Brookfield", on(12, 10, 18), 2, 1, "g2.jpg"), played("St. Aldric", on(12, 3, 18), 3, 0, "g4.jpg", true, "Cup"), played("Harbour Town", on(11, 26, 18), 0, 2, "g6.jpg", false, "Friendly"), played("Elm Park", on(11, 19, 18), 4, 2, "g5.jpg")]),
            Team(id: "u18", name: "U18", squad: list("1 GK Marco Ruiz,2 DF Tom Price,4 DF Yusuf Demir,5 DF Jack Lowe,6 MF Andre Costa,7 FW Pablo Vega,8 MF Will Tanner,9 FW Chidi Eze,10 MF Leon Fischer,11 FW Sean Doyle"),
                 people: [alex, Person(name: "Chris Hale", role: .coach), Person(name: "Leon Fischer", role: .player, no: "10")], asks: [Person(name: "Tom Price", role: .player, no: "2")],
                 games: [Game(opp: "Oakfield", at: on(12, 30, 14)), played("Lakeside", on(12, 19, 14), 1, 0, "g1.jpg", false), played("Northgate", on(12, 12, 14), 2, 2, "g3.jpg")]),
            Team(id: "wft", name: "Women", squad: list("1 GK Ella Hart,3 DF Marta Pinto,4 DF Zoe Lang,5 DF Aisha Bello,6 MF Clara Voss,7 FW Sofia Reyes,8 MF Nina Petrova,9 FW Emma Lund,10 MF Lucy Grant"),
                 people: [alex, Person(name: "Dana Kowalski", role: .coach), Person(name: "Ruth Amadi", role: .coach)],
                 games: [Game(opp: "Fairmont", at: on(12, 30, 19)), played("Riverside Rovers", on(12, 13, 13), 3, 1, "g3.jpg")]),
        ]
        c.teams[0].open = true
        return c
    }
    /// The sample club keeps up with the calendar: a planned match that has passed moves on by whole weeks.
    mutating func keepUp() { for t in teams.indices { for g in teams[t].games.indices where !teams[t].games[g].done { while teams[t].games[g].at < .now.addingTimeInterval(-7200) { teams[t].games[g].at += 7 * 86400 } } } }
}

extension Store {
    /// Admins count for the whole club, so they stand in every team.
    var admins: [Person] { people.filter { $0.role == .admin } }
    func addAdmin(_ p: Person) { for t in c.teams.indices { c.teams[t].people.append(p) }; say("\(p.name) is an admin now") }
    func removeAdmin(_ p: Person) { for t in c.teams.indices { c.teams[t].people.removeAll { $0.id == p.id || $0.role == .admin && $0.name == p.name && !$0.me } } }
    var at: Int { c.teams.firstIndex { $0.id == c.cur } ?? 0 }
    var team: Team { get { c.teams.isEmpty ? Team(name: "") : c.teams[at] } set { if !c.teams.isEmpty { c.teams[at] = newValue } } }
    var people: [Person] { var seen = Set<String>(); return c.teams.flatMap(\.members).filter { seen.insert($0.name).inserted } }
    var usedGames: Int { c.used ?? c.teams.flatMap(\.games).filter { $0.done && Calendar.current.isDate($0.at, equalTo: .now, toGranularity: .month) }.count }

    func answer(_ p: Person, in id: String, _ yes: Bool) {
        guard let i = c.teams.firstIndex(where: { $0.id == id }) else { return }
        c.teams[i].asks.removeAll { $0.id == p.id }
        if yes { c.teams[i].people.append(p); say("\(p.name) can watch now") }
    }
    func save(_ g: Game) { if let i = team.games.firstIndex(where: { $0.id == g.id }) { team.games[i] = g } else { team.games.append(g) } }
    func save(_ x: Shirt) { if let i = team.squad.firstIndex(where: { $0.id == x.id }) { team.squad[i] = x } else { team.squad.append(x) }; team.squad.sort { (Int($0.no) ?? 999) < (Int($1.no) ?? 999) } }
    /// Names on the match page belong to the team of the real match.
    func name(_ no: String) -> String { let n = typed(no); return n.isEmpty ? "Number \(no)" : n }
    func typed(_ no: String) -> String { c.teams.first { $0.id == "u13" }?.squad.first { $0.no == shirt(no) }?.name ?? "" }
    private func shirt(_ no: String) -> String { no == "GK" ? "1" : no }      // the analysis calls our keeper GK
    func setName(_ no: String, _ n: String) {
        guard let t = c.teams.firstIndex(where: { $0.id == "u13" }) else { return }
        if let i = c.teams[t].squad.firstIndex(where: { $0.no == shirt(no) }) { c.teams[t].squad[i].name = n } else { c.teams[t].squad.append(Shirt(no: shirt(no), name: n)) }
    }
}
