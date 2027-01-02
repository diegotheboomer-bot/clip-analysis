import SwiftUI

/// The name and the colours, in one place.
enum Brand {
    static let name = "Hauk"
    static let orange = Color(red: 0.945, green: 0.376, blue: 0.133)   // only for our own buttons, never for a team or anything bad
    static let back = Color(red: 0.043, green: 0.043, blue: 0.047)     // black; the only green is the grass in real pictures
    static let card = Color(red: 0.094, green: 0.094, blue: 0.102)
    static let card2 = Color(red: 0.153, green: 0.153, blue: 0.165)
    static let grass = Color(red: 0.043, green: 0.043, blue: 0.047)     // every pitch in the app: black, the owner does not want it green
    static let mute = Color(red: 0.67, green: 0.66, blue: 0.65)
    static let cream = Color(red: 0.992, green: 0.969, blue: 0.941)     // our white
    static let side: CGFloat = 21      // the same line as Apple's bar at the bottom
    /// Only two curves in the whole app: one for blocks, one for what lies inside a block. Round is for people, numbers and icon buttons.
    static let r: CGFloat = 20, r2: CGFloat = 12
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
    func card(_ r: CGFloat = Brand.r) -> some View { background(Brand.card, in: .rect(cornerRadius: r)) }
    func small() -> some View { font(.text(15)).foregroundStyle(Brand.mute) }
}

struct WideButton: View {
    let title: String
    var icon: String?
    var fill = Brand.card2
    var ink = Brand.cream
    let act: () -> Void
    var body: some View {
        Button(action: act) {
            HStack(spacing: 10) { if let icon { Image(systemName: icon).font(.system(size: 18, weight: .bold)) }; Text(title).lineLimit(1).minimumScaleFactor(0.8) }
                .font(.head(17)).foregroundStyle(ink).padding(.horizontal, 12).frame(maxWidth: .infinity).frame(height: 54).background(fill, in: .capsule)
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

/// Our letters (Archivo, OFL, the files are in App/Fonts): plain for reading, "head" for names and buttons, "mark" for page titles, scores and numbers.
extension Font {
    static func text(_ s: CGFloat = 17, _ w: String = "Regular") -> Font { .custom("HaukText-" + w, size: s, relativeTo: .body) }
    static func head(_ s: CGFloat) -> Font { .custom("HaukHead-Regular", size: s, relativeTo: .body) }
    static func mark(_ s: CGFloat) -> Font { .custom("HaukTitle-Regular", size: s, relativeTo: .title) }
}

/// Leans to the right like the letters of the name. "foot" is the part of the height that stays on its line: 0.78 for a line of letters, 0.5 for a block.
struct Slant: GeometryEffect {
    var foot: CGFloat = 0.78, k: CGFloat = 0.249
    func effectValue(size: CGSize) -> ProjectionTransform { ProjectionTransform(CGAffineTransform(a: 1, b: 0, c: -k, d: 1, tx: k * size.height * foot, ty: 0)) }
}

/// A score, a shirt number or a title in the letters of the name.
struct Mark: View {
    let t: String, size: CGFloat
    init(_ t: String, _ size: CGFloat) { self.t = t; self.size = size }
    var body: some View { Text(t.uppercased()).font(.mark(size)).kerning(-size * 0.02).lineLimit(1).modifier(Slant()).accessibilityLabel(t) }
}

struct LiveTag: View {
    var text = "Live"
    var body: some View { Text(text).font(.head(14)).monospacedDigit().foregroundStyle(Brand.cream).padding(.horizontal, 12).frame(height: 28).background(Brand.orange, in: .capsule).accessibilityLabel(text) }
}

extension View {
    /// The score on a picture, readable on every sky and grass.
    func score(_ s: String?) -> some View {
        overlay(alignment: .bottomLeading) { if let s, !s.isEmpty { ZStack(alignment: .bottomLeading) { LinearGradient(colors: [.clear, .black.opacity(0.65)], startPoint: .center, endPoint: .bottom); Mark(s, 30).foregroundStyle(Brand.cream).padding(.leading, 16).padding(.bottom, 8) }.allowsHitTesting(false) } }
    }
}
