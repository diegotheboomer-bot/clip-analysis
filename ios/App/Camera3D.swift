import SceneKit
import SwiftUI

/// The camera in 3D, from the drawing it is built from. Turn it with a finger, pinch to come closer.
struct Camera3D: UIViewRepresentable {
    func makeUIView(context: Context) -> CameraStage { CameraStage() }
    func updateUIView(_ v: CameraStage, context: Context) {}
}

final class CameraStage: SCNView, UIGestureRecognizerDelegate {
    private let turn = SCNNode(), arm = SCNNode(), eye = SCNNode()
    private var link: CADisplayLink?
    private var yaw = -1.5, speed = 0.0, tilt = 0.24, far = 500.0, held = false, rest = 0.0, coming = true
    private static let home = -0.2
    private static var model: SCNNode?

    init() {
        super.init(frame: .zero, options: nil)
        let s = SCNScene()
        scene = s; backgroundColor = UIColor(Brand.back); antialiasingMode = .multisampling4X; isJitteringEnabled = false; rendersContinuously = false
        s.background.contents = UIColor(Brand.back)
        s.lightingEnvironment.contents = Self.studio(); s.lightingEnvironment.intensity = 2.1
        turn.eulerAngles.y = Float(yaw); s.rootNode.addChildNode(turn)
        let key = SCNNode(); key.light = SCNLight(); key.light?.type = .directional; key.light?.intensity = 300; key.eulerAngles = SCNVector3(-0.9, -0.6, 0); s.rootNode.addChildNode(key)
        let c = SCNCamera(); c.fieldOfView = 26; c.zNear = 10; c.zFar = 4000; c.wantsHDR = true; c.wantsExposureAdaptation = false; c.bloomIntensity = 0.25; c.bloomThreshold = 0.9; c.bloomBlurRadius = 8
        eye.camera = c; arm.position = SCNVector3(0, 24, 0); arm.addChildNode(eye); s.rootNode.addChildNode(arm); pointOfView = eye
        let f = SCNFloor(); f.reflectivity = 0.32; f.reflectionFalloffEnd = 75; f.reflectionResolutionScaleFactor = 0.75
        f.firstMaterial?.lightingModel = .constant; f.firstMaterial?.diffuse.contents = UIColor(Brand.back)
        let floor = SCNNode(geometry: f); floor.position.y = -1; s.rootNode.addChildNode(floor)
        let pan = UIPanGestureRecognizer(target: self, action: #selector(drag)); pan.delegate = self; pan.maximumNumberOfTouches = 1; addGestureRecognizer(pan)
        addGestureRecognizer(UIPinchGestureRecognizer(target: self, action: #selector(pinch)))
        isAccessibilityElement = true; accessibilityLabel = "The camera in 3D, turn it with a finger"
        place()
        if let m = Self.model { turn.addChildNode(m.clone()) } else {
            Task { [weak self] in
                let m = await Task.detached(priority: .userInitiated) { Self.build() }.value
                Self.model = m; self?.turn.addChildNode(m.clone())
            }
        }
    }
    required init?(coder: NSCoder) { nil }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        link?.invalidate(); link = nil
        if window != nil { let l = CADisplayLink(target: self, selector: #selector(tick)); l.add(to: .main, forMode: .common); link = l }
    }
    /// Sideways turns the camera; up and down still scrolls the page.
    override func gestureRecognizerShouldBegin(_ g: UIGestureRecognizer) -> Bool {
        guard let p = g as? UIPanGestureRecognizer else { return true }
        let v = p.velocity(in: self)
        return abs(v.x) > abs(v.y)
    }
    @objc private func drag(_ g: UIPanGestureRecognizer) {
        let t = g.translation(in: self); g.setTranslation(.zero, in: self)
        held = g.state == .began || g.state == .changed; coming = false; rest = 0
        yaw += t.x * 0.011; tilt = min(max(0.03, tilt + t.y * 0.006), 1.1)
        speed = held ? 0 : min(max(-9, g.velocity(in: self).x * 0.011), 9)
        place()
    }
    @objc private func pinch(_ g: UIPinchGestureRecognizer) { far = min(max(330, far / g.scale), 640); g.scale = 1; rest = 0; coming = false; place() }
    @objc private func tick(_ l: CADisplayLink) {
        guard !held, !turn.childNodes.isEmpty else { return }
        let dt = min(0.05, l.targetTimestamp - l.timestamp)
        if coming {                                     // turns in once, then stands still for a moment
            yaw += (Self.home - yaw) * min(1, dt * 2.6)
            if abs(yaw - Self.home) < 0.004 { coming = false }
        } else if abs(speed) > 0.02 { yaw += speed * dt; speed *= pow(0.06, dt) } else {
            rest += dt
            guard rest > 2.5, !UIAccessibility.isReduceMotionEnabled else { return }
            yaw += dt * 0.28 * min(1, (rest - 2.5) / 1.5)
        }
        place()
    }
    private func place() { turn.eulerAngles.y = Float(yaw); arm.eulerAngles.x = Float(-tilt); eye.position = SCNVector3(0, 0, Float(far)) }

    /// A dark photo studio: a wide soft lamp above and long lamps at the sides give the reflections their shape.
    private static func studio() -> UIImage {
        let f = UIGraphicsImageRendererFormat(); f.scale = 1; f.opaque = true
        return UIGraphicsImageRenderer(size: CGSize(width: 1024, height: 512), format: f).image { r in
            let c = r.cgContext
            c.setFillColor(gray: 0.035, alpha: 1); c.fill(CGRect(x: 0, y: 0, width: 1024, height: 512))
            func lamp(_ q: CGRect, _ g: CGFloat, _ soft: CGFloat) { c.setShadow(offset: .zero, blur: soft, color: UIColor(white: g, alpha: 1).cgColor); c.setFillColor(gray: g, alpha: 1); c.addPath(CGPath(roundedRect: q, cornerWidth: 14, cornerHeight: 14, transform: nil)); c.fillPath() }
            lamp(CGRect(x: 0, y: 0, width: 1024, height: 58), 0.75, 60)
            for x in [120.0, 632] { lamp(CGRect(x: x, y: 92, width: 250, height: 62), 1, 34) }
            for x in stride(from: 24.0, to: 1024, by: 128) { lamp(CGRect(x: x, y: 170, width: 30, height: 120), 0.85, 16) }      // stripes that run over the glossy front while it turns
        }
    }

    private struct Raw: Decodable { struct Part: Decodable { let g, k, c, v, n, i: String; let w: Bool }; let lo: [Float], step: Float, parts: [Part] }
    private nonisolated static func build() -> SCNNode {
        let all = SCNNode(), outside: Set = ["shell", "front", "lid", "key", "windows", "lens", "cams", "bracket", "cover", "lights", "usb", "sim", "tripod", "bolts"]
        guard let u = Online.file("cam3d.json"), let d = try? Data(contentsOf: u), let m = try? JSONDecoder().decode(Raw.self, from: d), m.lo.count == 3 else { return all }
        for q in m.parts where outside.contains(q.g) && !(q.g == "cover" && q.k == "metal") {
            guard let v = Data(base64Encoded: q.v), let n = Data(base64Encoded: q.n), let i = Data(base64Encoded: q.i) else { continue }
            let vs = v.withUnsafeBytes { Array($0.bindMemory(to: UInt16.self)) }, ns = n.withUnsafeBytes { Array($0.bindMemory(to: Int8.self)) }, count = vs.count / 3
            guard count > 0, ns.count >= count * 3 else { continue }
            // the drawing has z up and looks towards -y; here y is up and it looks at us
            let pos = (0..<count).map { SCNVector3(m.lo[0] + Float(vs[$0 * 3]) * m.step, m.lo[2] + Float(vs[$0 * 3 + 2]) * m.step, -(m.lo[1] + Float(vs[$0 * 3 + 1]) * m.step) - 25) }
            let nor = (0..<count).map { SCNVector3(Float(ns[$0 * 3]) / 127, Float(ns[$0 * 3 + 2]) / 127, -Float(ns[$0 * 3 + 1]) / 127) }
            let size = q.w ? 4 : 2
            let g = SCNGeometry(sources: [SCNGeometrySource(vertices: pos), SCNGeometrySource(normals: nor)], elements: [SCNGeometryElement(data: i, primitiveType: .triangles, primitiveCount: i.count / size / 3, bytesPerIndex: size)])
            g.materials = [look(q.g, q.k, q.c)]
            all.addChildNode(SCNNode(geometry: g))
        }
        return all
    }
    private nonisolated static func look(_ g: String, _ kind: String, _ hex: String) -> SCNMaterial {
        let x = Int(hex.dropFirst(), radix: 16) ?? 0, m = SCNMaterial(), black = hex == "#131314"
        m.lightingModel = .physicallyBased; m.isDoubleSided = true
        m.diffuse.contents = UIColor(red: CGFloat(x >> 16 & 255) / 255, green: CGFloat(x >> 8 & 255) / 255, blue: CGFloat(x & 255) / 255, alpha: 1)
        m.metalness.contents = kind == "metal" ? 0.9 : 0.0
        m.roughness.contents = kind == "metal" ? 0.28 : g == "front" || g == "lens" ? 0.07 : black ? 0.4 : 0.34
        if g == "front" || g == "lens" || hex == "#e25a1f" { m.clearCoat.contents = 1.0; m.clearCoatRoughness.contents = 0.08 }
        if kind == "glass" { m.diffuse.contents = UIColor(white: 0.01, alpha: 1); m.roughness.contents = 0.02; m.transparency = 0.28; m.transparencyMode = .dualLayer; m.clearCoat.contents = 1.0; m.clearCoatRoughness.contents = 0.0; m.writesToDepthBuffer = false }
        return m
    }
}
