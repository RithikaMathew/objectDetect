// Real Pleasant Hill review, GETs only; never mutate production labels.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const state=await(await fetch('http://localhost:8000/api/jobs/16f2efafd3')).json();
 const events=state.analysis.events,overlaps=events.filter(e=>e.metrics.pet.simultaneous_occupancy===true),sequential=events.filter(e=>e.review_diagnostics.pet.kind==='sequential_pet');
 assert.equal(events.length,22);assert.equal(overlaps.length,14);assert.equal(sequential.length,2);
 const page=await browser.newPage({viewport:{width:1550,height:1100}}),errors=[],mutations=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/**',r=>{if(r.request().method()!=='GET'){mutations.push(r.request().url());return r.abort();}return r.continue();});
 await page.goto('http://localhost:5173/#/job/16f2efafd3');await page.getByRole('button',{name:/^Interactions \(/}).click();
 assert.equal(await page.locator('.interaction-values').filter({hasText:'Image overlap'}).count(),14);
 await page.getByRole('button',{name:'Watch moment',exact:true}).waitFor();
 assert.equal(await page.getByRole('button',{name:'Confirm near miss',exact:true}).count(),0);
 const e=overlaps.find(v=>v.review_diagnostics.flags.length)||overlaps[0];const row=page.locator('li.event').filter({has:page.getByRole('button',{name:new RegExp(`${e.subject_cls==='person'?'Pedestrian':e.subject_cls} #${e.cyclist_id} \\+ ${e.other_cls} #${e.other_id}\\b`)})});
 await row.locator('.interaction-technical>summary').click();
 assert.ok(!(await row.innerText()).includes('PET: 0.000 s'));
 await page.screenshot({path:'/tmp/cyclescope-interaction-review-live.png',fullPage:false});
 assert.deepEqual(mutations,[]);assert.deepEqual(errors,[]);
 console.log(JSON.stringify({candidates:22,simultaneous_overlap_labels:14,sequential_pet:2,review_flags_visible:true,mutations:0}));
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
