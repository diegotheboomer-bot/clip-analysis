// Run with Chromium and ffmpeg installed. All playback uses generated video, not match footage.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const http=require('node:http');
const {execFileSync}=require('node:child_process');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core');
const root=path.resolve(__dirname,'..'),tmp=fs.mkdtempSync(path.join(os.tmpdir(),'hauk-dashboard-test-'));
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.jpg':'image/jpeg'};
const server=http.createServer((req,res)=>{try{let file=decodeURIComponent(new URL(req.url,'http://local').pathname);if(file.endsWith('/'))file+='index.html';const absolute=path.resolve(root,'.'+file);if(!absolute.startsWith(root+path.sep))throw Error();res.setHeader('content-type',mime[path.extname(file)]||'application/octet-stream');fs.createReadStream(absolute).on('error',()=>{res.statusCode=404;res.end();}).pipe(res);}catch{res.statusCode=404;res.end();}});
(async()=>{
 let browser;
 try{
 execFileSync('ffmpeg',['-v','error','-f','lavfi','-i','color=c=black:s=640x360:r=30','-t','30','-c:v','libx264','-preset','ultrafast','-crf','35','-pix_fmt','yuv420p','-movflags','+faststart',path.join(tmp,'video.mp4')]);
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const url=`http://127.0.0.1:${server.address().port}/`;
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage']});
 let checks=0;
 const check=(v,msg)=>{assert.ok(v,msg);checks++;};
 const video=fs.readFileSync(path.join(tmp,'video.mp4'));
 const serveVideo=r=>{const m=/bytes=(\d+)-(\d*)/.exec(r.request().headers().range||'');if(m){const a=+m[1],b=m[2]?Math.min(+m[2],video.length-1):video.length-1;return r.fulfill({status:206,headers:{'content-type':'video/mp4','accept-ranges':'bytes','content-range':`bytes ${a}-${b}/${video.length}`},body:video.subarray(a,b+1)});}return r.fulfill({contentType:'video/mp4',headers:{'accept-ranges':'bytes'},body:video});};
 for(const width of [320,390,768,1440]){
  const context=await browser.newContext({viewport:{width,height:900},isMobile:width<500,hasTouch:width<500,acceptDownloads:true});const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*.mp4',serveVideo);
  await page.goto(url);await page.waitForSelector('#filterStart');await page.waitForFunction(()=>document.querySelector('#mCount').textContent.includes('17 marks'));await page.waitForTimeout(100);
  check(await page.evaluate(()=>innerWidth)===width,`viewport at ${width}`);
  check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`no horizontal overflow at ${width}`);
  check(await page.locator('.sequence-card').count()>0,'sequence cards');check(await page.locator('#moreSequences').isHidden(),'no redundant show-more button');
  check(await page.locator('#shapeResult').textContent().then(t=>t.includes('qualifying samples')),'shape samples');
  if(width<500){await page.locator('#navToggle').click();check(await page.locator('#navToggle').getAttribute('aria-expanded')==='true','mobile nav opens');await page.locator('#nav a[href="#anSec"]').click();check(await page.locator('#navToggle').getAttribute('aria-expanded')==='false','mobile nav closes');}
  await page.locator('#filterStart').fill('10');await page.locator('#filterStart').dispatchEvent('change');await page.locator('#filterEnd').fill('20');await page.locator('#filterEnd').dispatchEvent('change');
  check((await page.locator('#filterScope').textContent()).includes('0:10.0–0:20.0'),'shared time selection');
  const expected=await page.evaluate(()=>Object.values(DASH_DATA.stats).filter((s,i)=>Object.keys(DASH_DATA.stats)[i].startsWith('A')||Object.keys(DASH_DATA.stats)[i]==='GK A').reduce((n,s)=>n+s.km,0));
  check(+(await page.locator('#kDA').textContent())===Math.round(expected*1000),'summary recalculated from same filtered data');
  check(await page.evaluate(()=>DASH_DATA.events.every(e=>(e.frame??e.start)>=300&&(e.frame??e.start)<600)),'events range filtered');
  await page.locator('#filterTeam').selectOption('B');check(await page.locator('[data-t=B]').getAttribute('aria-pressed')==='true','network follows team filter');check(await page.locator('#cNet polygon').count()>0,'team B uses triangles');
  await page.locator('#filterPosition').selectOption('keeper');check(await page.locator('#filterPlayer option').count()===2,'keeper filter');
  await page.locator('#resetFilters').click();await page.locator('#filterPlayer').selectOption('A1');check(await page.locator('#cBars .br').count()===1,'player filters comparison chart');check(await page.locator('#cNet .lk').count()>0,'selected player retains passing connections');
  await page.locator('#resetFilters').click();
  await page.locator('#sequences [data-action=save]').first().click();check(await page.locator('.review-clip').count()===1,'save sequence');
  await page.locator('[data-field=note]').fill('Work on the first touch <script>unsafe</script>');await page.locator('[data-field=note]').dispatchEvent('change');
  await page.reload();await page.waitForSelector('.review-clip');check((await page.locator('[data-field=note]').inputValue()).includes('first touch'),'notes survive reload');check(await page.locator('#reviewList script').count()===0,'notes cannot inject markup');
  const exported=page.waitForEvent('download');await page.locator('#exportReview').click();const json=JSON.parse(fs.readFileSync(await(await exported).path(),'utf8'));check(json.clips.length===1&&json.version===1,'review JSON download');
  await page.locator('[data-action=remove]').click();await page.locator('#importReview').setInputFiles({name:'review.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(json))});await page.waitForSelector('.review-clip');check(await page.locator('.review-clip').count()===1,'JSON import restores clip');
  const wrong={...json,matchId:'other-match'};await page.locator('#importReview').setInputFiles({name:'wrong.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(wrong))});await page.waitForFunction(()=>document.querySelector('#reviewMessage').textContent.includes('different match'));check(await page.locator('.review-clip').count()===1,'wrong-match import preserves review');
  const printed=page.waitForEvent('download');await page.locator('#printReview').click();const html=fs.readFileSync(await(await printed).path(),'utf8');check(html.includes('&lt;script&gt;unsafe&lt;/script&gt;')&&!html.includes('<script>unsafe'),'printable report escapes notes');
  if(width===1440){
   await page.evaluate(()=>{V.currentTime=20;});await page.locator('#saveMoment').click();check(await page.locator('.review-clip').count()===2,'second playlist clip saved');
  }
  await page.waitForFunction(()=>document.querySelector('video').readyState>=2);await page.locator('#playReview').click();await page.waitForFunction(()=>!document.querySelector('video').paused);check(await page.evaluate(()=>V.currentTime*D.fps>=0),'playlist starts playback');
  // Explicit end-of-clip check exercises the actual timeupdate listener.
  await page.evaluate(b=>{V.currentTime=b/D.fps+.05;V.dispatchEvent(new Event('timeupdate'));},json.clips[0].b);if(width===1440){
   await page.waitForFunction(()=>!V.paused&&V.currentTime>=18);check(await page.evaluate(()=>!V.paused),'playlist advances to second clip');
   await page.evaluate(()=>{V.currentTime=25.05;V.dispatchEvent(new Event('timeupdate'));});
  }
  await page.waitForFunction(()=>V.paused);check(await page.evaluate(()=>V.paused),'playlist stops at end');
  if(width<500){await page.locator('#cZone .zc').first().tap();check(await page.locator('#chartDetail').isVisible(),'touch opens chart details');await page.locator('#chartDetail button').click();check(await page.locator('#chartDetail').isHidden(),'touch details dismiss');}
  await page.locator('#anSec').scrollIntoViewIfNeeded();await page.waitForTimeout(250);await page.screenshot({path:path.join(tmp,`analysis-${width}.png`)});
  check(errors.length===0,`no page errors at ${width}: ${errors.join('; ')}`);
  console.log(`PASS ${width}px layout, filters, shape, review persistence, exports, import, playback`);await context.close();
 }
 // Empty time windows produce useful states, not broken charts or NaN counters.
 const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.route('**/*.mp4',serveVideo);await page.goto(url+'?start=28.70&end=28.73&team=B&position=keeper');await page.waitForSelector('#filterStart');await page.waitForTimeout(250);check(!(await page.locator('.kpis').innerText()).includes('NaN'),'empty range counters');check(errors.length===0,'empty range charts');
 console.log(`PASS ${checks} browser assertions. Screenshots: ${tmp}`);
 }finally{if(browser)await browser.close();await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e);process.exitCode=1;});
