import Foundation

/// What of a live match was cut and what our server has: kept on the phone, so that it goes on after a break or after the app was closed.
struct Reel: Codable, Equatable {
    struct Piece: Codable, Equatable { let run: Int, n: Int, long: Double; var name: String { "\(run)-\(n).m4s" } }
    let match: String
    var sent: [Piece] = [], wait: [Piece] = []
    var heads: Set<Int> = []           // the runs whose beginning is there; every start of the camera is a new run
    var over = false
    static let most = 5                // no piece is longer: cut after 4 seconds, with a full picture every second

    /// The list the players read (HLS). It only ever grows, so that people can also go back.
    func list(end: Bool) -> String {
        var l = ["#EXTM3U", "#EXT-X-VERSION:7", "#EXT-X-TARGETDURATION:\(max(Reel.most, sent.map { Int($0.long.rounded()) }.max() ?? 0))", "#EXT-X-MEDIA-SEQUENCE:0", "#EXT-X-PLAYLIST-TYPE:EVENT", "#EXT-X-INDEPENDENT-SEGMENTS"], run: Int?
        for p in sent {
            if p.run != run { if run != nil { l.append("#EXT-X-DISCONTINUITY") }; l.append("#EXT-X-MAP:URI=\"\(p.run).mp4\""); run = p.run }
            l.append("#EXTINF:\(String(format: "%.3f", p.long)),"); l.append(p.name)
        }
        if end { l.append("#EXT-X-ENDLIST") }
        return l.joined(separator: "\n") + "\n"
    }
}
