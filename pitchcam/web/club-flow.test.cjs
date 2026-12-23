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
 for (const width of [1440,390]) {
  const page = await browser.newPage({viewport:{width,height:900},reducedMotion:"reduce"});
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror",e=>{errors.push(e.message); console.log(e.message)});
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
  await contains(".teamHead","Home");
  await check("overview");
  assert.equal(await page.locator(".summary .form .res").count(),5);
  assert.equal(await page.locator("video").count(),0);
  await click(".pickTeam summary");await click('.pickTeam a[href*="u19"]');
  await contains(".cover","Kingsbridge");
  await click(".pickTeam summary");await click('.pickTeam a[href*="u13"]');
  await contains(".cover","Brookfield");
  if(process.env.CLUB_MEDIA) {
  await click(".cover .watch");
  await page.waitForSelector("#gv");
  await click("#pp");await page.waitForFunction(()=>document.querySelector("#gv").currentTime>0);
  await page.waitForSelector(".mk");
  await check("replay");
  }
  await click("nav a:nth-child(2)");
  await click('[data-f="W"]');
  assert.equal(await page.locator("#library article:visible").count(),3);
  await page.fill("#search","riverside");
  await page.waitForSelector("#noResults");
  await click('[data-f="D"]');await contains("#library article:visible","Riverside");
  await click("article:visible .scoreBtn");await click("#scoreBody [data-d='1']");await click("#scSave");
  await click("nav a");
  await contains(".summary","80%");
  await click(".fixture:nth-child(2)");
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
  await page.reload();await contains(".cover","Plan your first match");
  await click("nav a:nth-child(4)");await contains(".cam","Cedar United");
  await click("nav a");await click(".tools .main");
  await page.fill("#nmOpp","Bay City");
  await click("#nmKit .kit:nth-child(6)");
  await click("#nmSave");
  await contains("#toast","Same colour");
  await click("#nmKit .kit:nth-child(3)");
  await click("#nmSave");
  await contains(".fixture","Bay City");
  await check("local");
  await click(".fixture");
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
  await contains(".fixture","Bay City");
  await page.goto(base+"index.html#watch");
  await contains(".body","No live games");
  assert.deepEqual(errors,[]);
  console.log("PASS",width);
  await page.close();
 }
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
