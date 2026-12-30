import AVFoundation
import HaishinKit
import UniformTypeIdentifiers

/// Our own live, without YouTube: the picture of the camera is cut into pieces of about 4 seconds, and every piece goes to our server.
/// Cuts and compresses. Everything here runs on one queue, in the order it comes from the camera.
final class Cutter: NSObject, MediaMixerOutput, AVAssetWriterDelegate, @unchecked Sendable {
    let videoTrackId: UInt8? = UInt8.max, audioTrackId: UInt8? = UInt8.max
    func selectTrack(_ id: UInt8?, mediaType: CMFormatDescription.MediaType) async {}
    let rate: Int
    private let out: @Sendable (Data, Double?) -> Void          // the beginning of the run (no length), then the pieces
    private let q = DispatchQueue(label: "hauk.cutter", qos: .userInitiated)
    private var writer: AVAssetWriter?, video: AVAssetWriterInput?, audio: AVAssetWriterInput?
    private var first: CMTime?, lastV = CMTime.invalid, lastA = CMTime.invalid, sound: CMFormatDescription?, over = false
    init(rate: Int, out: @escaping @Sendable (Data, Double?) -> Void) { self.rate = rate; self.out = out }

    func mixer(_ mixer: MediaMixer, didOutput b: CMSampleBuffer) { nonisolated(unsafe) let b = b; q.async { self.picture(b) } }
    func mixer(_ mixer: MediaMixer, didOutput b: AVAudioPCMBuffer, when: AVAudioTime) {
        guard when.isHostTimeValid, let s = Cutter.sample(b, CMTime(seconds: AVAudioTime.seconds(forHostTime: when.hostTime), preferredTimescale: 1_000_000_000)) else { return }
        nonisolated(unsafe) let x = s; q.async { self.noise(x) }
    }
    private func picture(_ b: CMSampleBuffer) {
        guard !over else { return }
        let t = b.presentationTimeStamp
        if writer == nil {
            first = first ?? t
            guard sound != nil || (t - first!).seconds > 2 else { return }        // two seconds without any sound: this phone gives none, then only the picture
            begin(b, t)
        }
        guard writer?.status == .writing, let v = video, v.isReadyForMoreMediaData, !lastV.isValid || t > lastV else { return }
        if v.append(b) { lastV = t }
    }
    private func noise(_ b: CMSampleBuffer) {
        guard !over else { return }
        if sound == nil { sound = b.formatDescription }
        let t = b.presentationTimeStamp
        guard writer?.status == .writing, let a = audio, a.isReadyForMoreMediaData, !lastA.isValid || t > lastA else { return }
        if a.append(b) { lastA = t }
    }
    private func begin(_ b: CMSampleBuffer, _ t: CMTime) {
        let w = AVAssetWriter(contentType: UTType(AVFileType.mp4.rawValue)!), size = b.formatDescription?.dimensions ?? .init(width: 1920, height: 1080)
        w.outputFileTypeProfile = .mpeg4AppleHLS
        w.preferredOutputSegmentInterval = CMTime(seconds: 4, preferredTimescale: 1); w.initialSegmentStartTime = t
        w.delegate = self
        let small = rate < 2_000_000 && size.height > 720        // with little internet a smaller picture looks better than a large one full of blocks
        let v = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: small ? 1280 : Int(size.width), AVVideoHeightKey: small ? 720 : Int(size.height), AVVideoScalingModeKey: AVVideoScalingModeResizeAspect,
            AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: rate, AVVideoMaxKeyFrameIntervalDurationKey: 1, AVVideoExpectedSourceFrameRateKey: 30, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel] as [String: Any]])
        v.expectsMediaDataInRealTime = true; w.add(v); video = v
        if sound != nil {
            let a = AVAssetWriterInput(mediaType: .audio, outputSettings: [AVFormatIDKey: Int(kAudioFormatMPEG4AAC), AVSampleRateKey: 48000, AVNumberOfChannelsKey: 1, AVEncoderBitRateKey: 96000])
            a.expectsMediaDataInRealTime = true; w.add(a); audio = a
        }
        guard w.startWriting() else { Air.log("cutter: \(String(describing: w.error))"); over = true; return }
        w.startSession(atSourceTime: t); writer = w
    }
    func assetWriter(_ w: AVAssetWriter, didOutputSegmentData d: Data, segmentType: AVAssetSegmentType, segmentReport r: AVAssetSegmentReport?) {
        if segmentType == .initialization { out(d, nil) } else { out(d, r?.trackReports.first { $0.mediaType == .video }?.duration.seconds ?? 4) }
    }
    /// The last piece is shorter; it is out when this is back.
    func finish() async {
        nonisolated(unsafe) let w: AVAssetWriter? = await withCheckedContinuation { c in q.async { self.over = true; nonisolated(unsafe) let w = self.writer; if w?.status == .writing { self.video?.markAsFinished(); self.audio?.markAsFinished() }; c.resume(returning: w) } }
        if let w, w.status == .writing { await w.finishWriting() }
        await withCheckedContinuation { c in q.async { c.resume() } }
    }
    private static func sample(_ b: AVAudioPCMBuffer, _ t: CMTime) -> CMSampleBuffer? {
        var s: CMSampleBuffer?
        guard CMAudioSampleBufferCreateWithPacketDescriptions(allocator: nil, dataBuffer: nil, dataReady: false, makeDataReadyCallback: nil, refcon: nil, formatDescription: b.format.formatDescription, sampleCount: Int(b.frameLength), presentationTimeStamp: t, packetDescriptions: nil, sampleBufferOut: &s) == noErr, let s else { return nil }
        return CMSampleBufferSetDataBufferFromAudioBufferList(s, blockBufferAllocator: kCFAllocatorDefault, blockBufferMemoryAllocator: kCFAllocatorDefault, flags: 0, bufferList: b.audioBufferList) == noErr ? s : nil
    }
}

/// Keeps the pieces on the phone until the server has them, and sends them in order. Nothing is lost when the internet is gone for a while.
@MainActor @Observable final class OwnLive {
    static let shared = OwnLive()
    var on = false                     // people can watch
    var lost = false
    var trouble = ""                   // the server said no: this does not get better by waiting
    private static let rates = [4_000_000, 2_500_000, 1_300_000, 700_000]
    @ObservationIgnored private var reel: Reel? { didSet { if let r = reel, r != oldValue { try? JSONEncoder().encode(r).write(to: OwnLive.box(r.match).appending(path: "reel.json"), options: .atomic) } } }
    @ObservationIgnored private var cutter: Cutter?
    @ObservationIgnored private var mixer: MediaMixer?
    @ObservationIgnored private var run = 0
    @ObservationIgnored private var n = 0
    @ObservationIgnored private var step = 0
    @ObservationIgnored private var changed = Date.now     // the last time the quality changed
    @ObservationIgnored private var came = Date.now        // the last piece from the camera
    @ObservationIgnored private var job: Task<Void, Never>?
    @ObservationIgnored private var watch: Task<Void, Never>?

    private static let root = URL.applicationSupportDirectory.appending(path: "own-live")
    private static func box(_ m: String) -> URL { root.appending(path: m) }
    private static func saved(_ m: String) -> Reel? { (try? Data(contentsOf: box(m).appending(path: "reel.json"))).flatMap { try? JSONDecoder().decode(Reel.self, from: $0) } }

    func start(_ match: String, _ m: MediaMixer) async {
        if let r = reel, r.match != match { await rest(r.match) }
        try? FileManager.default.createDirectory(at: OwnLive.box(match), withIntermediateDirectories: true)
        var r = OwnLive.saved(match) ?? Reel(match: match); r.over = false; reel = r
        mixer = m; trouble = ""; lost = false; step = 0; changed = .now
        await cut(); send()
        watch = Task { while !Task.isCancelled { try? await Task.sleep(for: .seconds(5)); if !Task.isCancelled { await care() } } }
    }
    /// Starts to cut; also again, with another quality or after a break. Every time it is a new run.
    private func cut() async {
        guard let mixer else { return }
        let id = max(Int(Date.now.timeIntervalSince1970 * 1000), run + 1); run = id; n = 0; came = .now
        let c = Cutter(rate: OwnLive.rates[step]) { d, long in Task { @MainActor in OwnLive.shared.take(d, long, id) } }
        cutter = c; await mixer.addOutput(c)
    }
    private func stopCut() async { guard let c = cutter else { return }; cutter = nil; await mixer?.removeOutput(c); await c.finish(); await Task.yield() }
    private func take(_ d: Data, _ long: Double?, _ id: Int) {
        guard let r = reel else { return }
        came = .now
        let p = Reel.Piece(run: id, n: long == nil ? 0 : (r.sent + r.wait).filter { $0.run == id }.count, long: long ?? 0)
        do { try d.write(to: OwnLive.box(r.match).appending(path: long == nil ? "\(id).mp4" : p.name)) } catch { Air.log("own live: \(error)"); return }
        if long != nil, p.long > 0.05 { reel?.wait.append(p) }
    }
    /// The quality follows the internet. And when nothing comes out any more (a phone call takes the sound away), it begins again.
    private func care() async {
        guard cutter != nil, let r = reel else { return }
        if !trouble.isEmpty { await stopCut(); return }
        let behind = r.wait.count, since = Date.now.timeIntervalSince(changed)
        if Date.now.timeIntervalSince(came) > 15 { await stopCut(); await cut(); return }
        if behind >= 3, step < OwnLive.rates.count - 1, since > 20 { step += 1 } else if behind <= 1, step > 0, since > 180 { step -= 1 } else { return }
        changed = .now; Air.log("own live: \(OwnLive.rates[step])"); await stopCut(); await cut()
    }
    /// The app is out of sight: the camera is off then. The line stays open until the app is back.
    func pause(_ gone: Bool) async { guard reel != nil, watch != nil else { return }; if gone { await stopCut() } else if cutter == nil { await cut() } }
    func stop() async {
        watch?.cancel(); watch = nil
        await stopCut(); mixer = nil; reel?.over = true
        for _ in 0..<40 where reel != nil && trouble.isEmpty { try? await Task.sleep(for: .milliseconds(500)) }      // up to 20 seconds; the rest goes on behind it, or the next time the app is open
        if !trouble.isEmpty { reel = nil }
        on = false
    }

    /// Only when it is still the same match: another one can have begun while the server was answering.
    private func change(_ m: String, _ f: (inout Reel) -> Void) { if var r = reel, r.match == m { f(&r); reel = r } }
    private func send() { if job == nil { job = Task { await work(); job = nil } } }
    private func work() async {
        var wait = 1.0
        while let r = reel, trouble.isEmpty {
            do {
                if let p = r.wait.first {
                    let b = OwnLive.box(r.match)
                    if !r.heads.contains(p.run) { try await Account.shared.air(r.match, "\(p.run).mp4", try Data(contentsOf: b.appending(path: "\(p.run).mp4"))); change(r.match) { $0.heads.insert(p.run) } }
                    if let d = try? Data(contentsOf: b.appending(path: p.name)) {
                        try await Account.shared.air(r.match, p.name, d)
                        change(r.match) { $0.wait.removeAll { $0 == p }; $0.sent.append(p) }; try? FileManager.default.removeItem(at: b.appending(path: p.name))
                    } else { change(r.match) { $0.wait.removeAll { $0 == p } }; continue }
                    if let now = reel, now.match == r.match { try await Account.shared.air(now.match, "i.m3u8", Data(now.list(end: false).utf8)); on = true }
                    lost = false; wait = 1
                } else if r.over {
                    if !r.sent.isEmpty { try await Account.shared.air(r.match, "i.m3u8", Data(r.list(end: true).utf8)) }
                    guard reel?.match == r.match else { continue }
                    reel = nil; try? FileManager.default.removeItem(at: OwnLive.box(r.match)); return
                } else { try? await Task.sleep(for: .milliseconds(200)) }
            } catch Server.Trouble.said(404, _) where wait < 60 { try? await Task.sleep(for: .seconds(wait)); wait *= 2 }      // the match itself is still on its way to the server
            catch Server.Trouble.said(let s, let w) { Air.log("own live: \(s) \(w)"); trouble = Server.Trouble.said(s, w).words; on = false; lost = false }
            catch Server.Trouble.signIn { trouble = Server.Trouble.signIn.words; on = false }
            catch is CancellationError { return }
            catch { lost = true; try? await Task.sleep(for: .seconds(wait)); wait = min(wait * 2, 5) }
        }
    }
    /// A match whose last pieces are still on this phone, because the app was closed. Called when the app opens.
    func rest(_ only: String? = nil) async {
        if let r = reel, r.match == only { reel?.over = true; return }
        guard reel == nil, let l = try? FileManager.default.contentsOfDirectory(atPath: OwnLive.root.path) else { return }
        for m in l where only == nil || m == only {
            guard var r = OwnLive.saved(m) else { try? FileManager.default.removeItem(at: OwnLive.box(m)); continue }
            r.over = true; trouble = ""; reel = r; send(); await job?.value
            if !trouble.isEmpty { reel = nil; if trouble != Server.Trouble.signIn.words { try? FileManager.default.removeItem(at: OwnLive.box(m)) }; trouble = "" }
        }
    }
}
