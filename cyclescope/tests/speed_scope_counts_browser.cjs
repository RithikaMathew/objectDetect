// Mocked reads only; no production labels changed.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage({viewport:{width:1600,height:1200}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 const tracks=['cyclist','person','car'].map((cls,i)=>({id:i+1,cls,source:'repository',reviewed:true,boxes:[[0,10+50*i,10,50+50*i,100]]}));
 const state={id:'fixture123',status:'ready',name:'Count fixture',meta:{fps:30,frames:90,width:720,height:480},tracks,timing_gate:{lines:[[[100,0],[100,480]],[[500,0],[500,480]]]},analysis:{speeds:{},counts:{cyclist:1,person:1,car:1},computed_speeds:{},events:[],facilities:{},speed_status:{},count_comparison:{expected_cyclists:6,current_cyclist_tracks:1,reviewed_cyclist_tracks:1,difference:-5,interval_start:'2019-11-12T08:00:00',reason:'Source-linked Excel hour.',note:'Track count, not established completeness.',workbook_sources:['counts.xls']}}};
 await page.route('**/api/**',async route=>{const req=route.request(),p=new URL(req.url()).pathname;assert.equal(req.method(),'GET');return route.fulfill(p.endsWith('/video')?{contentType:'video/mp4',body:fs.readFileSync('/tmp/cyclescope-review-fixture.mp4')}:p.endsWith('/timing-measurements')?{json:[]}:{json:state});});
 await page.goto('http://localhost:5173/#/job/fixture123');await page.getByRole('region',{name:'Cyclist count comparison'}).getByText(/Excel \(full hour\): 6.*Current cyclist tracks: 1.*Difference: -5/).waitFor();
 assert.equal(await page.locator('option[value="focus"]').count(),0);
 assert.equal(await page.getByLabel('Show cyclist',{exact:true}).isChecked(),true);
 await page.getByLabel('Show pedestrians',{exact:true}).check();await page.getByRole('button',{name:/#2 person/}).click();assert.equal(await page.getByRole('tab',{name:'Speed',exact:true}).count(),0);
 assert.equal(await page.getByRole('button',{name:/#2 person/}).getByText('Speed unavailable',{exact:true}).count(),0);
 await page.getByLabel('Show car',{exact:true}).check();await page.getByRole('button',{name:/#3 car/}).click();await page.getByRole('tab',{name:'Speed',exact:true}).click();await page.getByRole('button',{name:'Mark Line 1 crossing',exact:true}).waitFor();
 state.analysis.count_comparison.interval_minutes=15;await page.reload();await page.getByRole('region',{name:'Cyclist count comparison'}).getByText(/Excel \(15 minutes\): 6/).waitFor();await page.getByText('Reference interval: 2019-11-12 08:00:00 · 15 minutes',{exact:true}).waitFor();
 assert.deepEqual(errors,[]);console.log('Separate class checkboxes, pedestrian speed exclusion, vehicle controls and Excel/current count comparison passed. No writes.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
