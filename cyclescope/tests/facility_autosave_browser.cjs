// Real API and append-only files in a temporary workspace; no production labels.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises'),os=require('node:os'),path=require('node:path'),net=require('node:net');
const {spawn}=require('node:child_process');
(async()=>{
 const fixture=await fs.mkdtemp(path.join(os.tmpdir(),'cyclescope-facility-autosave-'));
 const port=await new Promise(resolve=>{const s=net.createServer();s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p));});});
 const server=spawn('cyclescope/.venv/bin/python',['cyclescope/tests/facility_fixture_server.py','--root',fixture,'--port',String(port)],{stdio:['ignore','pipe','pipe']});
 let logs='';server.stdout.on('data',d=>logs+=d);server.stderr.on('data',d=>logs+=d);
 let browser;
 try{
  const api=`http://127.0.0.1:${port}/api/research/study`;
  let ready=false;
  for(let i=0;i<100;i++){try{const r=await fetch(api+'/facilities');if(r.ok){ready=true;break;}}catch{}await new Promise(r=>setTimeout(r,100));}
  assert.ok(ready,'Fixture failed to start: '+logs);
  browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
  const page=await browser.newPage({viewport:{width:1400,height:1100}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));let failWrites=false;
  await page.route('**/api/research/study/**',async route=>{
   if(failWrites&&route.request().method()==='PUT')return route.abort('failed');
   const url=route.request().url().replace(/^https?:\/\/[^/]+/,`http://127.0.0.1:${port}`);
   const response=await route.fetch({url});return route.fulfill({response});
  });
  await page.goto('http://localhost:5173/#/facility-review');
  await page.getByLabel('Facility rider',{exact:true}).waitFor();
  assert.equal(await page.getByLabel('Facility rider',{exact:true}).locator('option').count(),2);
  const image=page.getByRole('img',{name:'Facility evidence frame',exact:true});
  await image.evaluate(i=>i.decode());
  await page.getByLabel('Actual facility',{exact:true}).selectOption('Path');
  // Navigate before the debounce expires. Local draft plus queued request must survive.
  await page.getByRole('button',{name:'Next rider',exact:true}).first().click();
  await page.getByRole('button',{name:'Previous rider',exact:true}).first().click();
  assert.equal(await page.getByLabel('Actual facility',{exact:true}).inputValue(),'Path');
  assert.equal(await page.getByLabel('Facility judgment',{exact:true}).inputValue(),'yes');
  await page.getByLabel('Facility save status',{exact:true}).getByText('✓ Saved',{exact:true}).waitFor();
  let data=await (await fetch(api+'/facilities')).json();
  assert.equal(data.riders[0].label.record_status,'complete');
  assert.equal(data.riders[0].label.annotator,'');assert.equal(data.riders[0].label.reason,'');assert.equal(data.riders[0].label.review_coverage,'partial_or_unrecorded');
  assert.equal(data.riders[0].label.actual_facility,'Path');
  // Remove the browser cache: reloading must restore from actual server files.
  await page.evaluate(()=>localStorage.clear());await page.reload();
  await page.getByLabel('Facility rider',{exact:true}).waitFor();
  assert.equal(await page.getByLabel('Actual facility',{exact:true}).inputValue(),'Path');
  assert.equal(await page.getByLabel('Facility judgment',{exact:true}).inputValue(),'yes');
  await page.getByLabel('Facility save status',{exact:true}).getByText('✓ Saved',{exact:true}).waitFor();
  assert.equal(await page.getByRole('button',{name:'Save facility label',exact:true}).count(),0);
  assert.equal(await page.getByLabel('I made this judgment without looking up speeds',{exact:true}).count(),0);
  await page.getByLabel('Facility save status',{exact:true}).getByText('✓ Saved',{exact:true}).waitFor();
  failWrites=true;
  await page.getByLabel('Facility judgment',{exact:true}).selectOption('ambiguous');
  await page.getByLabel('Facility save status',{exact:true}).getByText('Save failed — draft kept in this browser',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Next rider',exact:true}).first().click();
  await page.getByRole('button',{name:'Previous rider',exact:true}).first().click();
  assert.equal(await page.getByLabel('Facility judgment',{exact:true}).inputValue(),'ambiguous');
  await page.getByLabel('Facility save status',{exact:true}).getByText('Save failed — draft kept in this browser',{exact:true}).waitFor();
  failWrites=false;await page.getByRole('button',{name:'Retry saving',exact:true}).click();
  await page.getByLabel('Facility save status',{exact:true}).getByText('✓ Saved',{exact:true}).waitFor();
  data=await (await fetch(api+'/facilities')).json();assert.equal(data.riders[0].label.in_timed_facility,'ambiguous');
  assert.deepEqual(errors,[]);
  await page.screenshot({path:'/tmp/cyclescope-facility-autosave.png',fullPage:true});
  console.log('Real-storage two-field autosave passed: no reviewer name, notes or sample-step requirements; immediate next/previous, server checkmark, cleared-cache reload and failed-network recovery. Production research untouched.');
 }finally{
  if(browser)await browser.close();server.kill('SIGTERM');
  await new Promise(resolve=>{if(server.exitCode!==null)return resolve();server.once('exit',resolve);});
  await fs.rm(fixture,{recursive:true,force:true});
 }
})().catch(e=>{console.error(e);process.exitCode=1;});
