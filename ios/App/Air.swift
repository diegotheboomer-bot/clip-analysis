import AVFoundation
import CoreImage
import HaishinKit
import Photos
import RTMPHaishinKit
import SwiftUI
import VideoToolbox

/// A real live match: this iPhone films, the score is drawn into the picture, and the picture goes to the club's YouTube channel.
/// It is also recorded on the phone. When the internet drops, the recording goes on and the sending comes back by itself.
@MainActor @Observable final class Air {
    static let shared = Air()
    enum Step { case ready, starting, on, ending, over }
    enum Net { case none, good, weak, lost }
    struct Goal: Codable, Identifiable { var id = UUID(); let ours: Bool; let at: Date; let clock: String }
    /// Everything about the match that is being filmed. Kept on the phone, so that it goes on after the app was closed.
    struct Match: Codable {
        var game: String?, team = "", us = "", them = "", home = true, all = false, half = 30, tube = true, keep: Bool?      // keep: the recording goes to the club at Hauk afterwards; tube: also live on YouTube, otherwise only recorded
        var site: Bool?                    // live at Hauk itself, in the app and on the website
        var paint: Int?                    // the colour of our club, for the score in the picture
        var who: Who?                      // who can watch, chosen before the start
        var show: Google.Show?
        var live: Bool { tube || site == true }
        var begun: Bool { show != nil || site == true }      // it was live already, so this only goes on
        var goals: [Goal] = [], marks: [Date] = [], turns: [Date] = []       // turns: kick-off, half-time, second half, full time
        var films: [String] = []           // the recordings, when they are only on this phone
        var over = false
        var title: String { them.isEmpty ? "\(us), training" : home ? "\(us) – \(them)" : "\(them) – \(us)" }
        func count(_ ours: Bool) -> Int { goals.filter { $0.ours == ours }.count }
        func clock(_ now: Date) -> String {
            switch turns.count {
            case 0: ""
            case 1: Hauk.clock(now.timeIntervalSince(turns[0]))
            case 2: "Half-time"
            case 3: Hauk.clock(Double(half * 60) + now.timeIntervalSince(turns[2]))
            default: "Full time"
            }
        }
    }
    var m = Match() { didSet { keep(); draw() } }
    var step = Step.ready
    var net = Net.none
    var onYouTube = false
    var watching: Int?
    var trouble = ""
    var began = Date.now
    var now = Date.now
    var mic = true
    var zooms: [Double] = []
    var zoom = 1.0
    var hot = false
    var battery = 100
    var saved = ""                     // what happened to the recording, in words
    var film: URL?                     // the recording, when it could not go to Photos
    var isVideo = false                // there is a video on YouTube
    var ready = false                  // the camera gives a picture
    var denied = false
    /// Can anybody see it right now?
    var seen: Bool { step == .on && (m.tube && onYouTube && net != .lost || m.site == true && OwnLive.shared.on && !OwnLive.shared.lost) }
    var watch: URL? { m.show.flatMap { URL(string: "https://youtu.be/" + $0.id) } }

    @ObservationIgnored private(set) var mixer = MediaMixer()
    @ObservationIgnored private var lens: AVCaptureDevice?
    @ObservationIgnored private var tape: StreamRecorder?
    @ObservationIgnored private var line: Task<Void, Never>?
    @ObservationIgnored private var ticks: Task<Void, Never>?
    @ObservationIgnored private var again = false
    @ObservationIgnored private var drawn = ""
    @ObservationIgnored private var beat = 0
    @ObservationIgnored private var sent = 0
    @ObservationIgnored private var away = false
    #if targetEnvironment(simulator)
    @ObservationIgnored private let pretend = PretendCamera()
    #endif

    /// For the checks on a simulated phone only: a line for every step.
    nonisolated static func log(_ t: @autoclosure () -> String) {
        #if targetEnvironment(simulator)
        let u = URL(fileURLWithPath: "/tmp/hauk-shots/air.log"), l = Data("\(String(format: "%.1f", Date.now.timeIntervalSince1970.truncatingRemainder(dividingBy: 1000))) \(t())\n".utf8)
        if let h = try? FileHandle(forWritingTo: u) { h.seekToEndOfFile(); h.write(l); try? h.close() } else { try? l.write(to: u) }
        #endif
    }

    // MARK: The camera

    func open(_ side: UIInterfaceOrientation) async {
        guard !ready else { return }
        denied = false
        #if !targetEnvironment(simulator)
        guard await AVCaptureDevice.requestAccess(for: .video) else { denied = true; return }
        let sound = await AVCaptureDevice.requestAccess(for: .audio)
        try? AVAudioSession.sharedInstance().setCategory(.playAndRecord, mode: .videoRecording, options: [.defaultToSpeaker])
        try? AVAudioSession.sharedInstance().setActive(true)
        #endif
        #if targetEnvironment(simulator)
        mixer = MediaMixer(captureSessionMode: .manual)       // a simulated phone has no camera to wait for
        #else
        mixer = MediaMixer()
        #endif
        Air.log("mixer")
        var v = await mixer.videoMixerSettings; v.mode = .offscreen
        await mixer.setVideoMixerSettings(v)
        try? await mixer.setFrameRate(30)
        await Board.shared.put(on: mixer); Air.log("board")
        #if targetEnvironment(simulator)
        await mixer.startRunning()
        Air.log("running"); pretend.start(mixer)
        #else
        await mixer.setSessionPreset(.hd1920x1080)
        lens = [.builtInTripleCamera, .builtInDualWideCamera, .builtInDualCamera, .builtInWideAngleCamera].lazy.compactMap { AVCaptureDevice.default($0, for: .video, position: .back) }.first
        do { try await mixer.attachVideo(lens, track: 0) { u in u.preferredVideoStabilizationMode = .standard; try? u.setFrameRate(30) } } catch { trouble = "The camera does not open. Close other camera apps and try again."; return }
        if sound { try? await mixer.attachAudio(AVCaptureDevice.default(for: .audio)) }
        await turn(side)
        await mixer.startRunning()
        if let l = lens, (try? l.lockForConfiguration()) != nil {
            if l.isAutoFocusRangeRestrictionSupported { l.autoFocusRangeRestriction = .far }        // the pitch, not the fence in front of it
            l.unlockForConfiguration()
            zooms = [0.5, 1, 2].filter { reach.contains($0) }
        }
        look(1, smooth: false)
        #endif
        UIDevice.current.isBatteryMonitoringEnabled = true
        ready = true; draw(always: true); Air.log("ready")
        ticks = Task { while !Task.isCancelled { await tick(); try? await Task.sleep(for: .seconds(1)) } }
    }
    func turn(_ side: UIInterfaceOrientation) async { await mixer.setVideoOrientation(side == .landscapeLeft ? .landscapeLeft : .landscapeRight) }
    /// 0.5 to about 5, in the numbers of Apple's own camera app.
    var reach: ClosedRange<Double> {
        guard let l = lens else { return 1...1 }
        let k = Double(l.displayVideoZoomFactorMultiplier), a = Double(l.minAvailableVideoZoomFactor) * k
        return a...max(a, min(Double(l.maxAvailableVideoZoomFactor) * k, 6))
    }
    func look(_ z: Double, smooth: Bool = true) {
        guard let l = lens, (try? l.lockForConfiguration()) != nil else { return }
        zoom = min(max(z, reach.lowerBound), reach.upperBound)
        let f = CGFloat(zoom) / l.displayVideoZoomFactorMultiplier
        if smooth { l.ramp(toVideoZoomFactor: f, withRate: 6) } else { l.cancelVideoZoomRamp(); l.videoZoomFactor = f }
        l.unlockForConfiguration()
    }
    func sound(_ on: Bool) { mic = on; Task { var a = await mixer.audioMixerSettings; a.isMuted = !on; await mixer.setAudioMixerSettings(a) } }
    func close() async {
        ticks?.cancel(); ticks = nil; ready = false
        #if targetEnvironment(simulator)
        pretend.stop()
        #endif
        await mixer.stopRunning()
        try? await mixer.attachVideo(nil, track: 0); try? await mixer.attachAudio(nil)
        lens = nil; zooms = []; step = .ready; trouble = ""; net = .none; saved = ""; film = nil; onYouTube = false; watching = nil; isVideo = false; m = Match(); keep()
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    }

    // MARK: Going live

    func start() async {
        guard step == .ready, ready else { return }
        step = .starting; trouble = ""
        do {
            if m.tube, m.show == nil {
                let (g, p) = try await YouTube.shared.pass()
                let door = UserDefaults.standard.string(forKey: "door") ?? "Hauk Cam iPhone \(Google.random().prefix(4))"
                UserDefaults.standard.set(door, forKey: "door")
                m.show = try await g.open(m.title, about: m.team, all: m.all, door: door, p)
            }
        } catch { if m.show == nil { m.site = nil }; Air.log("start: \(error)"); trouble = (error as? Google.Trouble)?.words ?? "That did not work. Try again."; if case .other("liveStreamingNotEnabled")? = error as? Google.Trouble { YouTube.shared.live = false }; step = .ready; return }
        Air.log("show \(m.show?.to ?? "-")"); began = .now; beat = 0; onYouTube = false; m.films = []; step = .on
        await record()
        if !m.live, tape == nil { step = .ready; trouble = saved.isEmpty ? "The recording did not start. Try again." : saved; saved = ""; return }
        if m.tube { line = Task { await send() } }
        if m.site == true, let g = m.game { await OwnLive.shared.start(g, mixer) }
    }
    /// Keeps a line open to YouTube for as long as the match lasts. A line that broke is thrown away and a new one made.
    private func send() async {
        guard let show = m.show else { return }
        var wait = 1.0
        while step == .on, !Task.isCancelled {
            if away { try? await Task.sleep(for: .seconds(0.5)); continue }
            again = false
            let c = RTMPConnection(fourCcList: nil, videoFourCcInfoMap: nil, audioFourCcInfoMap: nil, requestTimeout: 10000), s = RTMPStream(connection: c), pace = Pace()
            do {
                try await s.setVideoSettings(VideoCodecSettings(videoSize: CGSize(width: 1920, height: 1080), bitRate: Pace.start, profileLevel: kVTProfileLevel_H264_High_AutoLevel as String, maxKeyFrameIntervalDuration: 2, allowFrameReordering: false, expectedFrameRate: 30))
                try await s.setAudioSettings(AudioCodecSettings(bitRate: 128_000))
                await s.setBitRateStrategy(pace)
                await mixer.addOutput(s)
                _ = try await c.connect(show.to); Air.log("connected")
                _ = try await s.publish(show.key); Air.log("publishing")
                net = .good; wait = 1; sent += 1; trouble = ""
                while step == .on, !again, !away, !Task.isCancelled {
                    try await Task.sleep(for: .seconds(1))
                    let ok = await c.connected, stuck = await pace.stuck
                    if !ok || stuck { Air.log("line gone, connected \(ok), stuck \(stuck)"); break }
                    let rate = await s.videoSettings.bitRate, waiting = await pace.waiting, out = await pace.out
                    Air.log("rate \(rate), waiting \(waiting), out \(out)")
                    net = await pace.weak ? .weak : .good
                }
            } catch { Air.log("send: \(error)"); trouble = "YouTube does not take the video: \(String(describing: error).prefix(90))" }
            await mixer.removeOutput(s)
            if step == .on { net = .lost }
            let end = Task { try? await c.close() }
            if step != .on { await end.value; return }
            try? await Task.sleep(for: .seconds(wait)); wait = min(wait * 2, 8)
        }
    }
    /// Once a second: the clock in the picture, and now and then a look at the phone and at YouTube.
    private func tick() async {
        now = .now; draw()
        battery = max(0, Int(UIDevice.current.batteryLevel * 100)); hot = ProcessInfo.processInfo.thermalState.rawValue >= ProcessInfo.ThermalState.serious.rawValue
        #if targetEnvironment(simulator)
        battery = 82
        #endif
        guard step == .on, net == .good || net == .weak, let id = m.show?.id else { return }
        beat += 1
        guard onYouTube ? beat % 60 == 0 : beat % 4 == 0 else { return }
        guard let (g, p) = try? await YouTube.shared.pass() else { return }
        if !onYouTube {
            do {
                let how = try await g.look(id, p).how
                if how == "live" { onYouTube = true; trouble = ""; watching = try? await g.watching(id, p) } else if beat % 16 == 0 { try await g.push(id, p) }      // it did not open by itself
            } catch let e as Google.Trouble {
                switch e {
                case .other("redundantTransition"), .other("invalidTransition"): break        // it is opening already
                case .other("errorStreamInactive"): trouble = "YouTube is waiting for the picture. The upload may be too slow here."
                default: trouble = e.words
                }
            } catch {}
        } else { watching = try? await g.watching(id, p) }
    }

    // MARK: The match

    var period: String { ["Kick off", "Half-time", "Second half", "Full time"][min(m.turns.count, 3)] }
    func turnOver() { if m.turns.count < 4 { m.turns.append(.now) } }
    func turnBack() { if !m.turns.isEmpty { m.turns.removeLast() } }
    func goal(_ ours: Bool) { m.goals.append(Goal(ours: ours, at: .now, clock: m.clock(.now))); flash = .now + 7 }
    func undo() { if !m.goals.isEmpty { m.goals.removeLast(); flash = .distantPast; draw(always: true) } }
    func mark() { m.marks.append(.now) }
    @ObservationIgnored private var flash = Date.distantPast

    private func draw(always: Bool = false) {
        guard ready, !m.them.isEmpty else { if !drawn.isEmpty { drawn = ""; Task { await Board.shared.show(nil) } }; return }
        let g = flash > .now ? m.goals.last : nil, c = m.clock(.now)
        let left = m.home ? (m.us, m.count(true)) : (m.them, m.count(false)), right = m.home ? (m.them, m.count(false)) : (m.us, m.count(true))
        let goal = g.map { $0.ours ? m.us : m.them } ?? ""
        let all = "\(left)\(right)\(c)\(goal)"
        guard always || all != drawn else { return }
        drawn = all
        let k = m.paint ?? 0, ours = UIColor(Club.colours[min(max(k, 0), Club.colours.count - 1)]), other = UIColor(white: 0.6, alpha: 1)      // we do not know the colour of the other team
        let i = Board.picture(left, right, m.home ? (ours, other) : (other, ours), c, goal)
        Task { await Board.shared.show(i) }
    }
    /// The words under the video on YouTube. Teams only, never a player: these are often children.
    func words(_ m: Match, from start: Date) -> String {
        var l: [(Date, String)] = [(start, "Start")]
        for (i, t) in m.turns.enumerated() { l.append((t, ["Kick-off", "Half-time", "Second half", "Full time"][i])) }
        var a = 0, b = 0
        for g in m.goals {
            if g.ours { a += 1 } else { b += 1 }
            l.append((g.at.addingTimeInterval(-15), "Goal \(g.ours ? m.us : m.them) \(m.home ? "\(a)–\(b)" : "\(b)–\(a)")"))
        }
        for t in m.marks { l.append((t.addingTimeInterval(-15), "Moment")) }
        return m.team + "\n\n" + l.sorted { $0.0 < $1.0 }.map { t, w in let s = Int(max(0, t.timeIntervalSince(start))); return (s >= 3600 ? "\(s / 3600):" + String(format: "%02d:%02d", s / 60 % 60, s % 60) : String(format: "%d:%02d", s / 60, s % 60)) + " " + w }.joined(separator: "\n")
    }

    // MARK: The end

    func end() async {
        guard step == .on else { return }
        step = .ending; m.over = true
        if m.turns.count == 1 || m.turns.count == 3 { m.turns.append(.now) }
        async let rest: Void = m.site == true ? OwnLive.shared.stop() : ()
        await line?.value; line = nil; net = .none; await rest
        await stopTape(); await keepFilms()
        if m.site == true { saved = "Everybody can watch it again in Hauk. The sharper recording follows on Wi-Fi, while the app is open." } else if m.keep == true { saved = "The recording goes to your club on Wi-Fi, while the app is open." } else if !m.tube { saved = "The video is on this iPhone, under Matches." }
        isVideo = await Air.finish(m) { words(m, from: $0) }
        step = .over
    }
    /// Closes the video on YouTube and writes the goals under it. Without internet it is tried again when the app is opened the next time.
    static func finish(_ m: Match, words: (Date) -> String) async -> Bool {
        guard let id = m.show?.id else { note(nil); return false }
        for i in 0..<4 {
            if i > 0 { try? await Task.sleep(for: .seconds(3)) }
            guard let (g, p) = try? await YouTube.shared.pass() else { continue }
            guard let there = try? await g.close(id, p) else { continue }
            if there, let b = try? await g.look(id, p).began { try? await g.write(id, words(b), p) }
            note(nil); return there
        }
        return true
    }
    private static let file = URL.applicationSupportDirectory.appending(path: "live.json")
    static func note(_ m: Match?) {
        guard let m, let d = try? JSONEncoder().encode(m) else { try? FileManager.default.removeItem(at: file); return }
        try? FileManager.default.createDirectory(at: .applicationSupportDirectory, withIntermediateDirectories: true); try? d.write(to: file, options: .atomic)
    }
    /// A match that was cut off: the app was closed in the middle, or there was no internet at the end.
    static func left() -> Match? { (try? Data(contentsOf: file)).flatMap { try? JSONDecoder().decode(Match.self, from: $0) } }
    private func keep() { if m.begun || step == .on, step != .over { Air.note(m) } }

    // MARK: The recording on the phone

    static let folder = URL.applicationSupportDirectory.appending(path: "films")
    private func record() async {
        try? FileManager.default.createDirectory(at: Air.folder, withIntermediateDirectories: true)
        for f in (try? FileManager.default.contentsOfDirectory(at: Air.folder, includingPropertiesForKeys: nil)) ?? [] where !f.lastPathComponent.hasPrefix("only-") && (Double(f.deletingPathExtension().lastPathComponent) ?? 0) < Date.now.timeIntervalSince1970 - 14 * 86400 { try? FileManager.default.removeItem(at: f) }
        let free = (try? URL.documentsDirectory.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]))?.volumeAvailableCapacityForImportantUsage ?? 0
        guard free > 4_000_000_000 else { saved = m.live ? "The phone was too full to record. The live video is there." : "This phone is too full to record. Make 4 GB free first."; return }
        let t = StreamRecorder(), size: [String: Int] = [AVVideoAverageBitRateKey: 8_000_000]
        await t.setMovieFragmentInterval(10)                  // what is filmed stays, also when the app is closed
        await mixer.addOutput(t)
        let sound: [String: any Sendable] = [AVFormatIDKey: Int(kAudioFormatMPEG4AAC), AVSampleRateKey: 0, AVNumberOfChannelsKey: 0]
        let picture: [String: any Sendable] = [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoHeightKey: 0, AVVideoWidthKey: 0, AVVideoCompressionPropertiesKey: size]
        let mine = !m.tube || m.keep == true, name = (mine ? "only-" : "") + "\(Int(Date.now.timeIntervalSince1970)).mp4"        // "only": the one copy, so it stays in the app until somebody deletes it
        do { try await t.startRecording(Air.folder.appending(path: name), settings: [.audio: sound, .video: picture]); tape = t; if mine { m.films.append(name) } } catch { Air.log("tape: \(error)"); await mixer.removeOutput(t) }
    }
    private func stopTape() async { guard let t = tape else { return }; tape = nil; await mixer.removeOutput(t); do { let u = try await t.stopRecording(); Air.log("tape \((try? u.resourceValues(forKeys: [.fileSizeKey]))?.fileSize ?? 0)") } catch { Air.log("tape end: \(error)") } }
    /// Puts the recording in Photos. Not allowed: it stays here, with a button to save it somewhere.
    func keepFilms() async {
        let all = ((try? FileManager.default.contentsOfDirectory(at: Air.folder, includingPropertiesForKeys: [.fileSizeKey])) ?? []).filter { !$0.lastPathComponent.hasPrefix("only-") }.sorted { $0.path < $1.path }
        guard !all.isEmpty else { return }
        var ok = false
        #if !targetEnvironment(simulator)
        ok = await PHPhotoLibrary.requestAuthorization(for: .addOnly) == .authorized
        #endif
        for f in all where ok { do { try await PHPhotoLibrary.shared().performChanges { PHAssetCreationRequest.forAsset().addResource(with: .video, fileURL: f, options: nil) }; try? FileManager.default.removeItem(at: f) } catch { ok = false } }
        saved = ok ? "The recording is in Photos." : "The recording is kept in this app for 14 days."
        film = ok ? nil : all.last
    }
    /// The app went out of sight: the iPhone switches the camera off then. Finish this piece, and start a new one when the app is back.
    func hidden(_ gone: Bool) async {
        guard step == .on, gone != away else { return }
        if gone {
            away = true
            let t = UIApplication.shared.beginBackgroundTask()
            await OwnLive.shared.pause(true); await stopTape()
            UIApplication.shared.endBackgroundTask(t)
        } else { away = false; await record(); await OwnLive.shared.pause(false) }
    }
    func takeUp(_ old: Match) { m = old }
    #if targetEnvironment(simulator)
    /// For our checks: does YouTube's real, secure address let the app in? With a made-up key, so nothing is ever shown.
    static func door() async {
        let c = RTMPConnection(fourCcList: nil, videoFourCcInfoMap: nil, audioFourCcInfoMap: nil, requestTimeout: 10000), s = RTMPStream(connection: c)
        do { _ = try await c.connect("rtmps://a.rtmps.youtube.com/live2"); log("door: connected"); _ = try await s.publish("aaaa-bbbb-cccc-dddd-eeee"); log("door: publishing") } catch { log("door: \(error)") }
        try? await c.close()
    }
    #endif
}

private enum Hauk { static func clock(_ s: Double) -> String { String(format: "%02d:%02d", Int(max(0, s)) / 60, Int(max(0, s)) % 60) } }

/// Sends as much picture as the internet carries. The library has something like it, but its version measures without changing anything (2.3.3).
actor Pace: StreamBitRateStrategy {
    static let start = 5_000_000, low = 600_000
    let mamimumVideoBitRate = 7_000_000
    let mamimumAudioBitRate = 128_000
    private(set) var stuck = false
    private(set) var weak = false
    private(set) var waiting = 0
    private(set) var out = 0
    private var calm = 0, pause = 0, dead = 0
    func adjustBitrate(_ event: NetworkMonitorEvent, stream: some StreamConvertible) async {
        let r: NetworkMonitorReport
        switch event {
        case .status(let x): r = x
        case .publishInsufficientBWOccured(let x): r = x
        case .reset: return
        }
        waiting = r.currentQueueBytesOut; out = r.currentBytesOutPerSecond
        var v = await stream.videoSettings
        let late = Double(r.currentQueueBytesOut * 8) / Double(max(v.bitRate, 1))      // seconds of picture that are waiting
        dead = r.currentBytesOutPerSecond <= 0 && r.currentQueueBytesOut > 0 ? dead + 1 : 0
        if dead >= 8 || late > 15 { stuck = true; return }
        weak = late > 2 || v.bitRate < 1_500_000
        pause -= 1
        if late > 1, pause <= 0 {
            v.bitRate = max(Pace.low, min(v.bitRate, max(r.currentBytesOutPerSecond * 8, Pace.low)) * 7 / 10); calm = 0; pause = 4
            try? await stream.setVideoSettings(v)
        } else if late < 0.4 {
            calm += 1
            if calm >= 15, v.bitRate < mamimumVideoBitRate { v.bitRate = min(mamimumVideoBitRate, v.bitRate * 6 / 5); calm = 0; try? await stream.setVideoSettings(v) }
        } else { calm = 0 }
    }
}

/// The score at the top left of the picture. Everyone who watches sees it, also later on YouTube.
@ScreenActor final class Board {
    static let shared = Board()
    private var layer: ImageScreenObject?
    nonisolated init() {}
    func put(on mixer: MediaMixer) async {
        let s = await mixer.screen, l = ImageScreenObject()
        s.size = CGSize(width: 1920, height: 1080)
        l.layoutMargin = UIEdgeInsets(top: 44, left: 48, bottom: 0, right: 0)
        l.isVisible = false
        try? s.addChild(l); layer = l
        // our name, bottom right and half see-through, in everything that is filmed
        let m = ImageScreenObject()
        m.horizontalAlignment = .right; m.verticalAlignment = .bottom
        m.layoutMargin = UIEdgeInsets(top: 0, left: 0, bottom: 30, right: 34)
        m.ciImage = Bundle.main.url(forResource: "hauk-mark", withExtension: "png").flatMap { CIImage(contentsOf: $0) }
        try? s.addChild(m)
    }
    func show(_ i: CIImage?) { layer?.ciImage = i; layer?.isVisible = i != nil }

    /// Three letters for each team, like on TV. Two teams that would get the same letters keep a longer piece of their names.
    nonisolated static func letters(_ a: String, _ b: String) -> (String, String) {
        func cut(_ s: String) -> String { String((s.split(separator: " ").map(String.init).first { $0.count > 2 } ?? s).prefix(3)).uppercased() }
        return cut(a) == cut(b) ? (String(a.prefix(12)), String(b.prefix(12))) : (cut(a), cut(b))
    }
    /// Small dark glass at the top left: both teams, the score, the clock. After a goal the glass gets longer: GOAL on orange and the name of the team next to it, never the player.
    nonisolated static func picture(_ a: (String, Int), _ b: (String, Int), _ paint: (UIColor, UIColor), _ clock: String, _ goal: String) -> CIImage? {
        func font(_ n: String, _ s: CGFloat) -> UIFont { UIFont(name: n, size: s) ?? .systemFont(ofSize: s, weight: .bold) }
        let f = font("HaukHead-Regular", 31), n = font("HaukTitle-Regular", 43), t = font("HaukText-SemiBold", 28), h: CGFloat = 66, pad: CGFloat = 22, gap: CGFloat = 16, lean: CGFloat = 0.249
        let cream = UIColor(red: 0.992, green: 0.969, blue: 0.941, alpha: 1), orange = UIColor(red: 0.945, green: 0.376, blue: 0.133, alpha: 1)
        func short(_ s: String) -> String { s.count > 18 ? s.prefix(17).trimmingCharacters(in: .whitespaces) + "…" : s }
        func wide(_ s: String, _ f: UIFont) -> CGFloat { ceil((s as NSString).size(withAttributes: [.font: f]).width) }
        let (an, bn) = letters(a.0, b.0), to = short(goal), stripe: CGFloat = 9, dash: CGFloat = 12
        let time = clock.isEmpty ? 0 : gap * 2 + max(wide(clock, t), wide("00:00", t))
        let names: CGFloat = wide(an, f) + wide(bn, f), numbers: CGFloat = wide("\(a.1)", n) + wide("\(b.1)", n)
        let space: CGFloat = pad * 2 + stripe * 2 + gap * 5.4 + dash
        let line: CGFloat = names + numbers + space + time
        let block: CGFloat = wide("GOAL", n) + gap * 2.5, more: CGFloat = goal.isEmpty ? 0 : block + gap + wide(to, f) + pad * 0.5
        let form = UIGraphicsImageRendererFormat(); form.scale = 1; form.opaque = false; form.preferredRange = .standard
        let im = UIGraphicsImageRenderer(size: CGSize(width: ceil(line + more), height: h), format: form).image { c in
            let g = c.cgContext
            func glass(_ r: CGRect) {
                UIColor(white: 0.04, alpha: 0.7).setFill(); UIBezierPath(roundedRect: r, cornerRadius: 18).fill()
                let e = UIBezierPath(roundedRect: r.insetBy(dx: 1, dy: 1), cornerRadius: 17); e.lineWidth = 2; UIColor(white: 1, alpha: 0.18).setStroke(); e.stroke()
            }
            /// Writes from x on, in the middle of the line, and gives back where it ends.
            func text(_ s: String, _ f: UIFont, _ ink: UIColor, _ x: CGFloat, _ mid: CGFloat, leans: Bool = false) -> CGFloat {
                let y = mid + f.capHeight / 2 - f.ascender, w = wide(s, f)
                g.saveGState()
                if leans { g.concatenate(CGAffineTransform(a: 1, b: 0, c: -lean, d: 1, tx: lean * mid, ty: 0)) }
                (s as NSString).draw(at: CGPoint(x: x, y: y), withAttributes: [.font: f, .foregroundColor: ink]); g.restoreGState()
                return x + w
            }
            func mark(_ k: UIColor, _ x: CGFloat) -> CGFloat {
                g.saveGState(); g.concatenate(CGAffineTransform(a: 1, b: 0, c: -lean, d: 1, tx: lean * h / 2, ty: 0)); k.setFill(); UIBezierPath(roundedRect: CGRect(x: x, y: h / 2 - 16, width: stripe, height: 32), cornerRadius: 3).fill(); g.restoreGState()
                return x + stripe
            }
            glass(CGRect(x: 0, y: 0, width: line + more, height: h))
            var x = mark(paint.0, pad) + gap
            x = text(an, f, cream, x, h / 2) + gap
            x = text("\(a.1)", n, cream, x, h / 2, leans: true) + gap * 0.7
            UIColor(white: 1, alpha: 0.45).setFill(); g.fill(CGRect(x: x, y: h / 2 - 2, width: dash, height: 4)); x += dash + gap * 0.7
            x = text("\(b.1)", n, cream, x, h / 2, leans: true) + gap
            x = text(bn, f, cream, x, h / 2) + gap
            x = mark(paint.1, x)
            if !clock.isEmpty { x += gap; UIColor(white: 1, alpha: 0.25).setFill(); g.fill(CGRect(x: x, y: h / 2 - 17, width: 2, height: 34)); _ = text(clock, t, cream, x + gap, h / 2) }
            if !goal.isEmpty {
                let from = line - pad * 0.5, k = lean * h / 2
                orange.setFill(); let p = UIBezierPath(); p.move(to: CGPoint(x: from + k, y: 0)); p.addLine(to: CGPoint(x: from + block + k, y: 0)); p.addLine(to: CGPoint(x: from + block - k, y: h)); p.addLine(to: CGPoint(x: from - k, y: h)); p.close(); p.fill()
                _ = text("GOAL", n, cream, from + gap * 1.25, h / 2, leans: true); _ = text(to, f, cream, from + block + gap, h / 2)
            }
        }
        return CIImage(image: im)
    }
}

/// What the camera sees, with the score in it.
struct Finder: UIViewRepresentable {
    let mixer: MediaMixer
    func makeUIView(context: Context) -> MTHKView { let v = MTHKView(frame: .zero); v.videoGravity = .resizeAspect; v.backgroundColor = .black; v.isUserInteractionEnabled = false; Task { await mixer.addOutput(v) }; return v }
    func updateUIView(_ v: MTHKView, context: Context) {}
    static func dismantleUIView(_ v: MTHKView, coordinator: ()) { v.isPaused = true }
}

#if targetEnvironment(simulator)
/// A simulated iPhone has no camera: a real match picture that slides from side to side, and a soft tone.
@MainActor final class PretendCamera {
    private var run: Task<Void, Never>?
    func stop() { run?.cancel(); run = nil }
    func start(_ mixer: MediaMixer) {
        stop()
        guard let im = Pic.load("last2.webp").cgImage, let form = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 1) else { Air.log("no pretend picture"); return }
        let w = 1280, h = 720
        let all: [CVPixelBuffer] = (0..<16).compactMap { k in           // drawn once, then shown in turn: drawing them all the time is too slow for the build machine
            var pb: CVPixelBuffer?
            CVPixelBufferCreate(nil, w, h, kCVPixelFormatType_32BGRA, [kCVPixelBufferIOSurfacePropertiesKey: [:], kCVPixelBufferCGBitmapContextCompatibilityKey: true] as CFDictionary, &pb)
            guard let pb else { return nil }
            CVPixelBufferLockBaseAddress(pb, []); defer { CVPixelBufferUnlockBaseAddress(pb, []) }
            CGContext(data: CVPixelBufferGetBaseAddress(pb), width: w, height: h, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(pb), space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue)?.draw(im, in: CGRect(x: CGFloat(-k * 7), y: -34, width: 1400, height: 788))
            return pb
        }
        guard let first = all.first else { Air.log("no pretend frames"); return }
        var desc: CMVideoFormatDescription?
        CMVideoFormatDescriptionCreateForImageBuffer(allocator: nil, imageBuffer: first, formatDescriptionOut: &desc)
        guard let desc else { return }
        let t0 = CMClockGetTime(CMClockGetHostTimeClock())
        run = Task.detached {
            var n: Int64 = 0
            while !Task.isCancelled {
                let t = t0 + CMTime(value: n, timescale: 30), k = Int(n / 4) % 30
                var s: CMSampleBuffer?, time = CMSampleTimingInfo(duration: CMTime(value: 1, timescale: 30), presentationTimeStamp: t, decodeTimeStamp: .invalid)
                CMSampleBufferCreateReadyWithImageBuffer(allocator: nil, imageBuffer: all[min(k < 15 ? k : 30 - k, all.count - 1)], formatDescription: desc, sampleTiming: &time, sampleBufferOut: &s)
                if let s { await mixer.append(s) }
                if let b = AVAudioPCMBuffer(pcmFormat: form, frameCapacity: 1600), let c = b.floatChannelData {
                    b.frameLength = 1600
                    for i in 0..<1600 { c[0][i] = Float(sin(2 * .pi * 440 * Double(n * 1600 + Int64(i)) / 48000) * 0.05) }
                    await mixer.append(b, when: AVAudioTime(hostTime: AVAudioTime.hostTime(forSeconds: t.seconds), sampleTime: n * 1600, atRate: 48000))
                }
                n += 1
                if n % 90 == 0 { Air.log("pretend \(n)") }
                let ahead = (t0 + CMTime(value: n, timescale: 30) - CMClockGetTime(CMClockGetHostTimeClock())).seconds
                if ahead > 0 { try? await Task.sleep(for: .seconds(ahead)) }
            }
        }
    }
}
#endif
