// Synthetic UI fixture. No real annotation writes.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage({viewport:{width:1600,height:1100}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 const result=(status,value_s,reason)=>({status,value_s,reason});
 const event=(id,ttc,pet)=>({key:`1-${id}`,cyclist_id:1,subject_cls:'cyclist',other_id:id,other_cls:'car',frame:2,time_s:.1,min_dist_m:null,min_ttc_s:ttc.value_s,mode:'pixel_approximate',status:'auto',metrics:{ttc,pet}});
 const state={id:'fixture123',name:'Pixel interactions fixture',status:'ready',meta:{fps:30,width:720,height:480,frames:90},tracks:[{id:1,cls:'cyclist',source:'repository',reviewed:true,boxes:[[2,10,10,50,100]]},{id:2,cls:'car',source:'repository',reviewed:true,boxes:[[2,200,10,240,100]]}],timing_gate:{lines:[[[100,0],[100,480]],[[500,0],[500,480]]]},analysis:{counts:{cyclist:1},speeds:{},computed_speeds:{},speed_status:{},speed_diagnostics:{},facilities:{},calibrated:false,pixel_interactions:{status:'evaluated',warning:'Not calibrated TTC/PET.',reason:'Pixel comparisons completed.'},events:[event(2,result('calculated',1.2,'Approximate prediction.'),{...result('calculated',.8,'Sequential occupancy.'),interval_s:[.7,.9]}),event(3,result('no_predicted_collision',null,'No overlap within five seconds.'),result('insufficient_data',null,'Exit hidden by missing observations.'))]}};
 await page.route('**/api/**',async route=>{const req=route.request(),path=new URL(req.url()).pathname;assert.equal(req.method(),'GET');return route.fulfill(path.endsWith('/video')?{contentType:'video/mp4',body:fs.readFileSync('/tmp/cyclescope-review-fixture.mp4')}:path.endsWith('/timing-measurements')?{json:[]}:{json:state});});
 await page.goto('http://localhost:5173/#/job/fixture123');await page.getByRole('button',{name:'Interactions (2)',exact:true}).click();
 assert.equal(await page.getByRole('button',{name:'Independent labels',exact:true}).count(),0);
 await page.getByText('Possible interactions',{exact:true}).waitFor();
 const first=page.locator('li.event').first();assert.ok((await first.innerText()).includes('TTC 1.20 s'));assert.ok((await first.innerText()).includes('PET 0.80 s'));
 const second=page.locator('li.event').nth(1);assert.ok((await second.innerText()).includes('No predicted overlap'));assert.ok((await second.innerText()).includes('Not enough observations'));
 await first.getByText('Evidence & limitations',{exact:true}).click();await first.getByText(/Sampling interval: 0.700 to 0.900 s/).waitFor();
 assert.equal(await page.getByText(/null m closest/).count(),0);
 assert.deepEqual(errors,[]);console.log('Pixel TTC/PET statuses, sampling interval and approximate labels passed. No writes.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
