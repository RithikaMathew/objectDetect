// Browser interaction checks intercept every PUT: no research labels are fabricated.
const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage({viewport:{width:1400,height:1100}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 const facilityLabels=new Map();
 let saves=0,meta=null,annotations={gates:{},passages:{},scans:[],clocks:[]};
 await page.route('**/api/research/study/**',async route=>{
  const req=route.request(),url=new URL(req.url());
  if(req.method()==='PUT'){
   saves++;const body=req.postDataJSON();
   if(url.pathname.includes('/facilities/')){assert.equal(Object.hasOwn(body,'blind_to_speed'),false);assert.equal(body.allow_draft,true);const complete=body.annotator&&body.in_timed_facility&&body.viewed_samples.length===3;const saved={...body,facility_status:complete?'matched':'unknown',record_status:complete?'complete':'draft',completion_requirements:[],saved:new Date().toISOString(),id:'fixture'};facilityLabels.set(body.encounter_id,saved);return route.fulfill({json:saved});}
   if(body.kind==='gate')annotations.gates[body.value.gate_id]=body.value;
   if(body.kind==='passage'){assert.equal(body.value.crossings.length,2);assert.equal(body.value.reference_point,'front');annotations.passages[body.value.passage_id]={...body.value,primary_eligible:true,segments:[]};}
   return route.fulfill({json:{kind:body.kind,value:body.value,id:'fixture'}});
  }
  if(url.pathname==='/api/research/study/facilities'){const response=await route.fetch();const d=await response.json();if(d.session==='primary')d.riders=d.riders.map(r=>facilityLabels.has(r.encounter_id)?{...r,label:facilityLabels.get(r.encounter_id)}:r);return route.fulfill({json:d});}
  if(/\/clips\/[^/]+\/[^/]+$/.test(url.pathname)){
   if(!meta){const response=await route.fetch();meta=await response.json();}
   return route.fulfill({json:{...meta,session:url.searchParams.get('session'),annotations:url.searchParams.get('session')==='primary'?annotations:{gates:{},passages:{},scans:[],clocks:[]}}});
  }
  return route.continue();
 });
 await page.goto('http://localhost:5173/#/facility-review');await page.getByRole('heading',{name:'Which facility is the rider using?',exact:true}).waitFor();
 await page.getByLabel('Facility rider',{exact:true}).waitFor();assert.equal(await page.getByLabel('Facility rider',{exact:true}).locator('option').count(),62);
 const image=page.getByRole('img',{name:'Facility evidence frame',exact:true});
 await page.getByText('Optional reviewer name',{exact:true}).click();await page.getByLabel('Facility annotator',{exact:true}).fill('Browser fixture');
 for(const i of ['0','1','2']){await page.getByLabel('Facility sample',{exact:true}).selectOption(i);await image.evaluate(i=>i.decode());}
 await page.getByLabel('Facility judgment',{exact:true}).selectOption('yes');await page.getByLabel('Actual facility',{exact:true}).selectOption('Path');await page.getByText('Optional notes',{exact:true}).click();await page.getByLabel('Facility reason',{exact:true}).fill('Fixture only, intercepted');assert.equal(await page.getByLabel('I made this judgment without looking up speeds',{exact:true}).count(),0);assert.equal(await page.getByRole('button',{name:'Save facility label',exact:true}).count(),0);await page.getByLabel('Facility save status',{exact:true}).getByText('✓ Saved',{exact:true}).waitFor();await page.getByRole('button',{name:'Next rider',exact:true}).first().click();await page.getByRole('button',{name:'Previous rider',exact:true}).first().click();await page.waitForFunction(()=>document.querySelector('[aria-label="Facility judgment"]')?.value==='yes');assert.equal(await page.getByLabel('Facility judgment',{exact:true}).inputValue(),'yes');assert.equal(await page.getByLabel('Actual facility',{exact:true}).inputValue(),'Path');assert.equal(await page.getByLabel('Facility reason',{exact:true}).inputValue(),'Fixture only, intercepted');await page.reload();await page.getByLabel('Facility rider',{exact:true}).waitFor();await page.waitForFunction(()=>document.querySelector('[aria-label="Facility judgment"]')?.value==='yes');assert.equal(await page.getByLabel('Facility reason',{exact:true}).inputValue(),'Fixture only, intercepted');
 await page.goto('http://localhost:5173/#/timing-study');await page.getByRole('heading',{name:'Timing study',exact:true}).waitFor();const img=page.getByRole('img',{name:'Timing study frame 0',exact:true});await img.waitFor();await img.evaluate(i=>i.decode());
 await page.getByLabel('Timing annotator',{exact:true}).fill('Browser fixture');
 const svg=page.getByLabel('Timing annotations',{exact:true});
 const click=async(x,y)=>{await svg.scrollIntoViewIfNeeded();const b=await svg.boundingBox();await page.mouse.click(b.x+b.width*x,b.y+b.height*y);};
 for(const x of [.2,.8]){await page.getByRole('button',{name:'Draw another line',exact:true}).click();await click(x,.35);await click(x,.7);}
 await page.getByRole('button',{name:'Save gate definition',exact:true}).click();await page.getByText('gate saved as a separate annotation.',{exact:true}).waitFor();
 for(const [line,before,after,x] of [['L1',1,2,.2],['L2',5,6,.8]]){
  await page.getByLabel('Crossing line',{exact:true}).selectOption(line);
  await page.getByLabel('Timing frame',{exact:true}).fill(String(before));await page.getByRole('button',{name:'Click last-before contact',exact:true}).click();await click(x-.05,.5);
  await page.getByLabel('Timing frame',{exact:true}).fill(String(after));await page.getByRole('button',{name:'Click first-after contact',exact:true}).click();await click(x+.05,.5);
 }
 await page.getByRole('button',{name:'Save passage',exact:true}).click();await page.getByText('passage saved as a separate annotation.',{exact:true}).waitFor();
 await page.getByLabel('Timing session',{exact:true}).fill('second');await page.getByRole('button',{name:'Open session',exact:true}).click();await page.getByText('Active session: second.',{exact:false}).waitFor();assert.equal(await page.getByLabel('Passage gate',{exact:true}).locator('option').count(),1);
 await page.screenshot({path:'/tmp/cyclescope-timing-study.png',fullPage:true});assert.deepEqual(errors,[]);assert.ok(saves>=3);console.log('Study browser passed: 62 riders, three evidence images, speed-blind save, two gates lines, contact brackets, passage and isolated repeat session. All writes intercepted.');
 }finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
