// Canvas-label regression with synthetic API fixtures; no saved data is changed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
(async()=>{
 execFileSync('ffmpeg',['-v','error','-y','-f','lavfi','-i','color=c=gray:s=320x240:r=30:d=2','-c:v','libx264','/tmp/cyclescope-speed-toggle.mp4']);
 const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
  const page=await browser.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(()=>{window.drawnLabels=[];const original=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(text,...args){if(String(text).startsWith('#1 ')){window.drawnLabels.push(String(text));if(window.drawnLabels.length>200)window.drawnLabels.shift();}return original.call(this,text,...args);};});
  const fixture={id:'123456abcd',status:'ready',name:'Speed toggle fixture',meta:{pipeline:'xclip_overlay_v19_colonial.py',fps:30,frames:60},tracks:[{id:1,cls:'car',source:'repository',boxes:[[0,20,40,100,120]],deleted:false}],analysis:{calibrated:true,events:[],speeds:{1:{median_mph:12.345,samples:8}},counts:{car:1},facilities:{}}};
  await page.route('**/api/**',async route=>{
   if(new URL(route.request().url()).pathname.endsWith('/video'))return route.fulfill({path:'/tmp/cyclescope-speed-toggle.mp4',contentType:'video/mp4'});
   await route.fulfill({json:fixture});
  });
  await page.goto('http://localhost:5173/#/job/123456abcd');
  const toggle=page.getByLabel('Show estimated speeds on video',{exact:true});await toggle.waitFor();assert.equal(await toggle.isChecked(),false);
  await page.waitForFunction(()=>window.drawnLabels.length>0);
  assert.equal(await page.evaluate(()=>window.drawnLabels.some(s=>s.includes('mph'))),false);
  await toggle.check();await page.waitForFunction(()=>window.drawnLabels.some(s=>s.includes('12.3 mph (estimate)')));
  await toggle.uncheck();await page.evaluate(()=>{window.drawnLabels=[];});await page.waitForFunction(()=>window.drawnLabels.length>5);
  assert.equal(await page.evaluate(()=>window.drawnLabels.some(s=>s.includes('mph'))),false);
  fixture.analysis.speeds={};await page.reload();await toggle.check();await page.getByText(/No eligible mph estimates or reviewed speeds/).waitFor();
  assert.deepEqual(errors,[]);console.log('Speed overlay passed: default off, estimated label on demand, hidden again, missing-speed explanation; no JS errors.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
