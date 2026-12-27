import XCTest

/// Presses the real buttons on a simulated iPhone.
final class Fingers: XCTestCase {
    let app = XCUIApplication()
    override func setUp() { continueAfterFailure = false }
    private func open(_ a: [String]) { app.launchArguments = a; app.launch() }
    private func place() -> String { app.descendants(matching: .any)["Position in the match"].firstMatch.value as? String ?? "" }
    private func waitFor(_ what: String, _ s: Double = 8, _ ok: () -> Bool) {
        let end = Date.now + s
        while Date.now < end { if ok() { return }; RunLoop.current.run(until: .now + 0.3) }
        XCTFail(what)
    }

    /// Next to the arrow but inside its circle: the place that did nothing before.
    func testArrowLeavesTheMatch() {
        open(["-tab", "0"])
        app.buttons["Play Riverside Rovers, 1–1"].firstMatch.tap()
        let b = app.buttons["Back to matches"].firstMatch
        XCTAssertTrue(b.waitForExistence(timeout: 10), "the match did not open")
        b.coordinate(withNormalizedOffset: CGVector(dx: 0.8, dy: 0.25)).tap()
        waitFor("the arrow does not leave the match") { !b.exists && app.staticTexts["Matches"].firstMatch.isHittable }
    }
    func testFullScreenAndBack() {
        open(["-match", "0"])
        let f = app.buttons["Full screen"].firstMatch
        XCTAssertTrue(f.waitForExistence(timeout: 10)); f.tap()
        waitFor("full screen does not turn") { app.frame.width > app.frame.height }
        let b = app.buttons["Leave full screen"].firstMatch
        XCTAssertTrue(b.waitForExistence(timeout: 5)); b.coordinate(withNormalizedOffset: CGVector(dx: 0.8, dy: 0.25)).tap()
        waitFor("the arrow does not leave full screen") { app.frame.width < app.frame.height }
        let m = app.buttons["Back to matches"].firstMatch
        XCTAssertTrue(m.waitForExistence(timeout: 5)); m.coordinate(withNormalizedOffset: CGVector(dx: 0.8, dy: 0.25)).tap()
        waitFor("the arrow does not leave after full screen") { !m.exists }
    }
    func testFingersOnTheVideo() {
        open(["-match", "0"])
        let v = app.buttons["Match video"].firstMatch
        XCTAssertTrue(v.waitForExistence(timeout: 10))
        let a = place()
        v.coordinate(withNormalizedOffset: CGVector(dx: 0.3, dy: 0.72)).press(forDuration: 0.05, thenDragTo: v.coordinate(withNormalizedOffset: CGVector(dx: 0.8, dy: 0.72)))
        waitFor("sliding does not move through the match, still at \(a)") { place() != a }
        let s = place()
        v.coordinate(withNormalizedOffset: CGVector(dx: 0.85, dy: 0.4)).doubleTap()
        waitFor("double tap does not jump, still at \(s)") { place() != s }
        v.pinch(withScale: 2, velocity: 2)
        XCTAssertEqual(app.state, .runningForeground)
    }
    /// The workflow serves changed texts on this address: they must appear without a new version.
    func testNewContentArrives() {
        open(["-tab", "0", "-site", "http://localhost:8123/"])
        XCTAssertTrue(app.staticTexts["Online United"].firstMatch.waitForExistence(timeout: 20), "the new texts did not arrive")
        open(["-tab", "0", "-site", "http://localhost:1/"])
        XCTAssertTrue(app.staticTexts["Online United"].firstMatch.waitForExistence(timeout: 8), "the new texts were not kept")
    }
}
