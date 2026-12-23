// Serve pitchcam/web on localhost, then run with playwright-core and Chromium available.
// node pitchcam/web/club-flow.test.cjs http://127.0.0.1:8000/app/
// Set CHROMIUM_PATH for a system binary. To exercise replay too, set CLUB_MEDIA to a
// folder containing the existing published follow_clean.mp4 and match.json.
const assert = require("node:assert/strict");
const { chromium } = require("playwright-core");
const base = process.argv[2] || "http://127.0.0.1:8000/app/";
(async () => {
 const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 try {
 for (const width of process.env.WIDTH ? [+process.env.WIDTH] : [1440,390]) {
  const page = await browser.newPage({viewport:{width,height:900},reducedMotion:"reduce"});
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror",e=>{errors.push(e.message); console.log(e.stack)});
  if (process.env.CLUB_MEDIA) {
  await page.route("**/follow_clean.mp4",route=>route.fulfill({path:process.env.CLUB_MEDIA+"/follow_clean.mp4",contentType:"video/mp4"}));
  await page.route("**/match.json",route=>route.fulfill({path:process.env.CLUB_MEDIA+"/match.json",contentType:"application/json"}));
  }
  const click = q => page.locator(q).first().click();
  const contains = async (q,t) => {await page.locator(q).filter({hasText:t}).first().waitFor()};
  const check = async name => {
    await page.waitForTimeout(100);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth),name);
    if (process.env.CLUB_SHOTS) await page.screenshot({path:process.env.CLUB_SHOTS+"/"+name+"-"+width+".png",fullPage:true});
  };
  await page.goto(base);
  await contains(".clubHero","Northvale FC");
  await check("overview");
  assert.equal(await page.locator(".summary .form .res").count(),5);
  assert.equal(await page.locator("video").count(),0);
  await click(".pickTeam summary");await click('.pickTeam a[href*="u19"]');
  await contains(".nextUp","Kingsbridge");
  await click(".pickTeam summary");await click('.pickTeam a[href*="u13"]');
  await contains(".cover","Brookfield");
  if(process.env.CLUB_MEDIA) {
  await click(".cover .watch");
  await page.waitForSelector("#gv");
  await click("#pp");await page.waitForFunction(()=>document.querySelector("#gv").currentTime>0);
  await page.waitForSelector("#mks button");
  // a wrong event can be removed and put back, and the numbers follow
  const passes = () => page.locator("#tiles .v[data-k=pass][data-v=A]").innerText();
  assert.equal(await passes(),"6");
  await click("#editB");await click(".mo .see");await click("[data-del]");
  assert.equal(await passes(),"5");
  await click("#undo");assert.equal(await passes(),"6");await click("#editB");
  // every number opens its own picture and clips, for both teams
  for (const k of ["pos","won","lost","shape","run"]) {await click(`#tiles .v[data-k=${k}][data-v=A]`);assert.equal(await page.locator(`#tiles .v[data-k=${k}][data-v=A]`).getAttribute("aria-pressed"),"true");assert.ok((await page.locator("#fact").innerText()).length>20);}
  await click("#mSide [data-v=B]");assert.equal(await page.locator("#mTeam [data-v=B]").getAttribute("aria-pressed"),"true");await click("#mSide [data-v=A]");
  // a temporary number becomes the shirt number once it is typed, and no number is used twice in a team
  await click('#tab [data-p="A3"]');await click("#nameB");assert.equal(await page.locator("#pnr").inputValue(),"80");
  await page.fill("#pnr","7");await page.press("#pnr","Enter");assert.equal(await page.locator("#pnr").inputValue(),"80");
  await page.fill("#pnr","5");await page.press("#pnr","Enter");await contains("#tab","Finn Becker");   // the name comes from the squad list
  assert.equal(await page.locator('#tab [data-p="A3"] .c.q').count(),0);
  assert.equal(await page.locator("body").innerText().then(t=>/\bwide\b/i.test(t)),false);
  await page.fill("#pn","Jonas");await page.press("#pn","Enter");await contains("#tab","Jonas");
  await click("#px");
  await check("replay");
  }
  // visitors get the same page without the coach's tools
  await page.goto(base+"dashboard.html#club/u13");await contains(".fanBar","Northvale FC");
  assert.equal(await page.locator("nav a,.clubHero .tools").count(),0);
  if(process.env.CLUB_MEDIA) {
  await click(".still");await page.waitForSelector(".mo");
  assert.equal(await page.locator("#editB").count(),0);
  await check("visitor");
  }
  // squad: a pasted list, no number twice, and the name follows the shirt number into the stats
  await page.goto(base+"dashboard.html#t/u13/members");await contains(".pl","Nils Lindqvist");
  assert.equal(await page.locator(".pl").count(),16);
  await click(".squadCard .btn");await page.fill("#sqList","21 Aaron Fox\nBilly Stone, 22\n#7 Carl Reed\nDan Webb");await click("#sqSave");
  assert.equal(await page.locator(".pl").count(),20);await contains(".pl","22Billy Stone");await contains(".pl","–Carl Reed");
  await page.locator(".pl",{hasText:"Carl Reed"}).click();await page.fill("#plNo","9");await click("#plSave");await contains("#toast","taken by Jonas Weber");
  await page.fill("#plNo","23");await click("#plPos [data-v=DF]");await click("#plSave");await contains(".lines4 .pl","Carl Reed");
  await check("team");
  if(process.env.CLUB_MEDIA) {await page.goto(base+"dashboard.html#game/u13/m1");await contains("#tab","Daniel Osei");}
  // club: every team and person, requests from all teams, and matches that overlap on the one camera
  await page.goto(base+"dashboard.html#org");await contains(".orgRow","Women's First Team");
  assert.equal(await page.locator(".slot.bad").count(),2);
  await click("#pk [data-k=Parents]");assert.equal(await page.locator("#plist>div:visible").count(),1);
  await click("#pk [data-k='']");await page.fill("#pq","u18");assert.equal(await page.locator("#plist>div:visible").count(),2);
  await page.locator(".ask .person",{hasText:"Tom Price"}).locator(".main").click();await contains("#plist","Tom Price");
  await click('[data-who="Sam Ortiz"]');await page.selectOption('[data-t="u18"]',"Team manager");await click("#whoSave");await contains("#plist","Team manager, U18");
  await click('[data-who="Tom Price"]');await page.selectOption('[data-t="u18"]',"");await click("#whoSave");assert.equal(await page.locator("#plist",{hasText:"Tom Price"}).count(),0);
  await check("club");
  await page.goto(base);
  await click("nav a:nth-child(2)");
  await click('[data-f="W"]');
  assert.equal(await page.locator("#library article:visible").count(),3);
  await page.fill("#search","riverside");
  await page.waitForSelector("#noResults");
  await click('[data-f="D"]');await contains("#library article:visible","Riverside");
  await click("article:visible .scoreBtn");await click("#scoreBody [data-d='1']");await click("#scSave");
  await click("nav a");
  await contains(".summary","80%");
  await click("nav a:nth-child(2)");await click(".fixture:nth-child(2)");
  await contains(".top","Brookfield");
  await check("fixture");
  await click(".clubBack");
  await click(".setupLink");
  await page.fill("#clubName","Cedar United");
  await page.fill("#coachName","Sam Diaz");
  await page.fill("#squadName","First team");
  await page.selectOption("#lengthSelect","35");
  await click("#colour button:nth-child(6)");
  await check("create");
  await contains("#identity","Cedar United");
  await click("#saveClub");
  await contains(".brand","Cedar United");
  await check("new-club");
  await page.reload();await contains(".nextUp","Nothing planned yet");
  await click("nav a:nth-child(5)");await contains(".cam","Cedar United");
  await click("nav a");await click(".nextUp .btn");
  await page.fill("#nmOpp","Bay City");
  await click("#nmKit .kit:nth-child(6)");
  await click("#nmSave");
  await contains("#toast","Same colour");
  await click("#nmKit .kit:nth-child(3)");
  await click("#nmSave");
  await contains(".nextUp","Bay City");
  await check("local");
  await click(".nextUp .btn");
  await contains(".top","Bay City");
  await contains(".matchIntro","35 min");
  await click(".clubBack");
  await click("nav a:nth-child(3)");
  const invitation = await page.locator("#inv").innerText();
  await page.goto(invitation);await click('[data-r="Player"]');
  await page.fill("#nm","Will Parker");await page.fill("#em","w@example.org");
  await click("#go");await click(".stores a");
  await contains(".person","Will Parker");
  await click(".person .main");
  await contains(".person","Will Parker");
  await click(".pickTeam summary");await click(".pickTeam .pop button");
  await page.fill("#ntName","U18s");await click("#ntSave");
  await contains(".pickTeam","U18s");
  await click(".setupLink");await page.fill("#clubName","Cedar Town");await click("#saveClub");
  await contains(".brand","Cedar Town");
  await click(".brand summary");await click('button[onclick="changeWorkspace()"]');
  await contains(".brand","Northvale FC");await contains(".summary","80%");
  await click(".setupLink");await contains(".brand","Cedar Town");
  await click(".pickTeam summary");await click(".pickTeam .pop a");
  await contains(".nextUp","Bay City");
  await page.goto(base+"index.html#watch");
  await contains(".body","No live games");
  assert.deepEqual(errors,[]);
  console.log("PASS",width);
  await page.close();
 }
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
