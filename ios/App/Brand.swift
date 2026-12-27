import SwiftUI

/// The name and the colours, in one place.
enum Brand {
    static let name = "Hauk"
    static let orange = Color(red: 0.886, green: 0.353, blue: 0.122)   // only for our own buttons, never for a team or anything bad
    static let back = Color(red: 0.024, green: 0.027, blue: 0.035)
    static let card = Color(red: 0.075, green: 0.078, blue: 0.094)
    static let card2 = Color(red: 0.114, green: 0.122, blue: 0.141)
    static let mute = Color(red: 0.64, green: 0.66, blue: 0.69)
    static let side: CGFloat = 21      // the same line as Apple's bar at the bottom
    static let videos = URL(string: "https://diegotheboomer-bot.github.io/clip-analysis/watch/")!
}

func clock(_ s: Double) -> String { String(format: "%d:%02d", Int(max(0, s)) / 60, Int(max(0, s)) % 60) }

/// A picture from the app itself, by file name.
struct Pic: View {
    let name: String
    private static var kept: [String: UIImage] = [:]
    static func forget() { kept = [:] }
    static func load(_ n: String) -> UIImage {
        if let i = kept[n] { return i }
        let i = Online.file(n).flatMap { UIImage(contentsOfFile: $0.path) } ?? UIImage()
        kept[n] = i
        return i
    }
    var body: some View { Color.clear.overlay { Image(uiImage: Pic.load(name)).resizable().scaledToFill() }.clipped() }
}

extension View {
    func card(_ r: CGFloat = 22) -> some View { background(Brand.card, in: .rect(cornerRadius: r)) }
    func small() -> some View { font(.subheadline).foregroundStyle(Brand.mute) }
}

struct WideButton: View {
    let title: String
    var icon: String?
    var fill = Brand.card2
    var ink = Color.white
    let act: () -> Void
    var body: some View {
        Button(action: act) {
            HStack(spacing: 8) { if let icon { Image(systemName: icon) }; Text(title) }
                .font(.body.weight(.semibold)).foregroundStyle(ink).frame(maxWidth: .infinity).frame(height: 54).background(fill, in: .capsule)
        }.buttonStyle(Press())
    }
}

/// The whole frame of the button reacts, not only the thin lines of its symbol.
struct Whole: ButtonStyle {
    func makeBody(configuration c: Configuration) -> some View { c.label.contentShape(.rect).opacity(c.isPressed ? 0.6 : 1) }
}

struct Press: ButtonStyle {
    func makeBody(configuration c: Configuration) -> some View { c.label.scaleEffect(c.isPressed ? 0.96 : 1).animation(.spring(duration: 0.28, bounce: 0.4), value: c.isPressed) }
}
