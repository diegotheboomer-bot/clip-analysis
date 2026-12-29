import XCTest

/// Presses the real buttons on a simulated iPhone.
final class Fingers: XCTestCase {
    let app = XCUIApplication()
    override func setUp() { continueAfterFailure = false }
    private func open(_ a: [String]) { app.launchArguments = a + ["-want", "run"]; app.launch() }
    private func place() -> String { app.descendants(matching: .any)["Position in the match"].firstMatch.value as? String ?? "" }
    private func sec(_ s: String) -> Int { s.split(separator: ":").compactMap { Int($0) }.reduce(0) { $0 * 60 + $1 } }
    private func waitFor(_ what: String, _ s: Double = 8, _ ok: () -> Bool) {
        let end = Date.now + s
        while Date.now < end { if ok() { return }; RunLoop.current.run(until: .now + 0.3) }
        keep("9-failed"); XCTFail(what)
    }

    /// Next to the arrow but inside its circle: the place that did nothing before.
    func testArrowLeavesTheMatch() {
        open(["-tab", "0"])
        app.buttons["Play Riverside Rovers, 1–1"].firstMatch.tap()
        let b = app.buttons["Back to matches"].firstMatch
        XCTAssertTrue(b.waitForExistence(timeout: 10), "the match did not open")
        let t = sec(place())
        waitFor("the match does not start by itself", 20) { sec(place()) > t }
        RunLoop.current.run(until: .now + 2)              // the other controls have hidden by now
        XCTAssertFalse(app.buttons["Full screen"].firstMatch.isHittable, "the controls do not hide")
        b.coordinate(withNormalizedOffset: CGVector(dx: 0.8, dy: 0.25)).tap()
        waitFor("the arrow does not leave the match") { !app.buttons["Match video"].firstMatch.exists }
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
    func testOnlyPlayers() {
        open(["-tab", "1", "-part", "1"])
        XCTAssertTrue(app.buttons["U13 Boys"].firstMatch.waitForExistence(timeout: 10)); app.buttons["U13 Boys"].firstMatch.tap()      // another test may have left its own team open
        let maya = app.buttons["Let in Maya Lindqvist"].firstMatch
        XCTAssertTrue(maya.waitForExistence(timeout: 10))
        let sw = app.switches["Supporters can join"].firstMatch
        XCTAssertTrue(sw.waitForExistence(timeout: 5)); flip(sw)
        waitFor("a supporter can still ask to join") { !maya.exists }
        flip(sw)
        waitFor("the supporters do not come back") { maya.exists }
        maya.tap()
        waitFor("nobody is let in") { !maya.exists }
    }
    private func flip(_ s: XCUIElement) { s.coordinate(withNormalizedOffset: CGVector(dx: 0.93, dy: 0.5)).tap() }
    /// The whole sign-in against a stand-in for Google (Tests/google.py): connect, still there after a restart, disconnect.
    func testYouTube() {
        let g = ["-tab", "3", "-google", "http://localhost:8124"]
        open(g); app.buttons["YouTube"].firstMatch.tap()
        if app.buttons["Disconnect"].firstMatch.waitForExistence(timeout: 4) { tap("Disconnect") }        // left by the live match
        tap("Connect YouTube")
        waitFor("the channel does not appear") { app.staticTexts["Ready to go live."].exists && app.staticTexts["Northvale FC"].exists }
        open(g); app.buttons["YouTube"].firstMatch.tap()
        waitFor("the channel is forgotten after a restart") { app.staticTexts["Ready to go live."].exists }
        tap("Disconnect")
        waitFor("the channel does not go away") { app.buttons["Connect YouTube"].exists }
        open(["-tab", "3", "-google", "http://localhost:8124/off"]); app.buttons["YouTube"].firstMatch.tap(); tap("Connect YouTube")
        waitFor("it does not say that live is still off") { app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH 'Live is not switched on'")).count > 0 }
        tap("Disconnect"); waitFor("the channel does not go away") { app.buttons["Connect YouTube"].exists }
    }
    /// A whole live match, with a real picture going over a real line to a stand-in for YouTube: score, a cut line, the end, and the match in the results.
    func testLive() throws {
        open(["-tab", "3", "-google", "http://localhost:8124"]); app.buttons["YouTube"].firstMatch.tap()
        if app.buttons["Connect YouTube"].firstMatch.waitForExistence(timeout: 4) { tap("Connect YouTube") }
        waitFor("the channel does not appear") { app.staticTexts["Ready to go live."].exists }
        tap("Close"); tap("Matches"); tap("U13 Boys"); tap("Film this match")
        XCTAssertTrue(app.buttons["Close the camera"].firstMatch.waitForExistence(timeout: 10), "the camera page does not open")
        waitFor("the camera does not start", 20) { app.buttons["Go live"].firstMatch.isEnabled }
        RunLoop.current.run(until: .now + 3); keep("5-before"); tap("Go live")
        waitFor("it does not go live", 60) { says("Live ") }
        tap("Kick off")
        let ours = app.buttons.matching(NSPredicate(format: "label BEGINSWITH 'Goal Northvale FC'")).firstMatch        // testClubName may have given the club a longer name
        XCTAssertTrue(ours.waitForExistence(timeout: 8), "no goal button for the club"); ours.tap(); RunLoop.current.run(until: .now + 1); keep("5-goal"); tap("Number 20 scored")
        RunLoop.current.run(until: .now + 4); keep("5-live")
        _ = ask("kick")                                    // the line breaks
        waitFor("it does not see that the line is gone", 30) { says("Waiting") }; keep("5-lost")
        waitFor("it does not come back by itself", 60) { says("Live ") }
        tap("Goal Westgate Colts"); tap("Undo"); tap("Goal Westgate Colts"); tap("Half-time")
        RunLoop.current.run(until: .now + 6)
        tap("End"); tap("End it")
        XCTAssertTrue(app.buttons["Done"].firstMatch.waitForExistence(timeout: 40), "it does not end"); keep("5-over")
        let s = ask("seen"), show = (s["shows"] as? [[String: Any]])?.last, words = show?["words"] as? String ?? ""
        XCTAssertEqual((show?["status"] as? [String: Any])?["lifeCycleStatus"] as? String, "complete"); XCTAssertEqual((show?["status"] as? [String: Any])?["privacyStatus"] as? String, "unlisted")
        XCTAssertTrue(words.range(of: "Goal Northvale FC[^\n]* 1–0, number 20", options: .regularExpression) != nil && words.contains("Goal Westgate Colts 1–1") && words.contains("Half-time"), "wrong words: \(words)")
        XCTAssertGreaterThanOrEqual((s["parts"] as? [Int] ?? []).filter { $0 > 100_000 }.count, 2, "no picture after the cut: \(s["parts"] ?? "")")
        tap("Done")
        waitFor("the match is not in the results") { app.buttons["Play Westgate Colts, 1–1"].exists }
        waitFor("the phone stays on its side") { app.frame.width < app.frame.height }; keep("5-after")
    }
    private func says(_ s: String) -> Bool { app.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH %@", s)).firstMatch.exists }
    private func keep(_ n: String) { try? XCUIScreen.main.screenshot().image.jpegData(compressionQuality: 0.85)?.write(to: URL(fileURLWithPath: "/tmp/hauk-shots/\(n).jpg")) }
    private func ask(_ w: String) -> [String: Any] {
        var out: [String: Any] = [:]; let e = expectation(description: w)
        URLSession.shared.dataTask(with: URL(string: "http://localhost:8124/\(w)")!) { d, _, _ in out = d.flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] } ?? [:]; e.fulfill() }.resume()
        wait(for: [e], timeout: 10); return out
    }
    private func tap(_ n: String) { let b = app.buttons[n].firstMatch; XCTAssertTrue(b.waitForExistence(timeout: 8), "no button \(n)"); b.tap() }
    func testNewTeamWithPlayerAndMatch() {
        open(["-tab", "3"])
        XCTAssertTrue(app.buttons["Add"].firstMatch.waitForExistence(timeout: 10)); app.buttons["Add"].firstMatch.tap()
        type("For example U15 Girls", "U15 Girls")
        app.buttons["Add player"].firstMatch.tap(); type("Name", "Iris Holm")
        waitFor("the new player is not there") { app.buttons.matching(NSPredicate(format: "label CONTAINS 'Iris Holm'")).count > 0 }
        app.buttons["Matches"].firstMatch.tap(); app.buttons["Plan a match"].firstMatch.tap(); type("Opponent", "Lakeside Girls")
        waitFor("the planned match is not there") { app.buttons["Next match, Lakeside Girls, change"].exists }
    }
    func testClubName() {
        open(["-tab", "3"])
        let b = app.buttons.matching(NSPredicate(format: "label ENDSWITH 'change name and colour'")).firstMatch
        XCTAssertTrue(b.waitForExistence(timeout: 10)); b.tap()
        type("Club name", " One")
        waitFor("the club keeps its old name") { app.buttons.matching(NSPredicate(format: "label CONTAINS 'One, change name'")).count > 0 }
    }
    private func type(_ field: String, _ text: String) {
        let f = app.textFields[field].firstMatch
        XCTAssertTrue(f.waitForExistence(timeout: 8), "no field \(field)"); f.tap(); f.typeText(text); app.buttons["Save"].firstMatch.tap()
    }
    /// The workflow serves changed texts on this address: they must appear without a new version.
    func testNewContentArrives() {
        open(["-tab", "0", "-site", "http://localhost:8123/"])
        XCTAssertTrue(app.staticTexts["Online United"].firstMatch.waitForExistence(timeout: 20), "the new texts did not arrive")
        open(["-tab", "0", "-site", "http://localhost:1/"])
        XCTAssertTrue(app.staticTexts["Online United"].firstMatch.waitForExistence(timeout: 8), "the new texts were not kept")
    }
}
