// Mocked merge: production annotations are never changed.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
 const state={id:'fixture',name:'Merge visibility',status:'ready',meta:{fps:30,width:720,height:480,frames:90,pipeline:'xclip_overlay_v19_colonial.py'},tracks:[{id:76,cls:'car',source:'repository',reviewed:true,deleted:false,boxes:[[2,10,10,50,50]]},{id:97,cls:'car',source:'manual',reviewed:true,deleted:false,keys:{'4':[15,10,55,50]},boxes:[[4,15,10,55,50]]}],analysis:{counts:{car:2},speeds:{},facilities:{},calibrated:false,events:[]}};
 let merges=0;
 await page.route('**/api/**',async route=>{const req=route.request(),path=new URL(req.url()).pathname;if(req.method()==='POST'){assert.equal(path,'/api/jobs/fixture/tracks/97/merge');assert.deepEqual(req.postDataJSON(),{target_id:76});state.tracks[1].deleted=true;state.tracks[1].merged_into=76;state.tracks[0].boxes.push(...state.tracks[1].boxes);merges++;return route.fulfill({json:state});}assert.equal(req.method(),'GET');return route.fulfill(path.endsWith('/video')?{status:204}:path.endsWith('/timing-measurements')?{json:[]}:{json:state});});
 await page.goto('http://localhost:5173/#/job/fixture');await page.getByLabel('Show car',{exact:true}).check();await page.getByRole('button',{name:/^#97 car/}).click();await page.getByRole('tab',{name:'Merge IDs',exact:true}).click();await page.getByLabel('Keep tracking ID').fill('76');await page.getByRole('button',{name:'Merge #97 into #76',exact:true}).click();
 await page.getByText('Merged #97 into #76. The combined object uses ID #76; #97 is retained in merge history.',{exact:true}).waitFor();
 assert.equal(await page.getByRole('button',{name:/^#76 car/}).count(),1);assert.equal(await page.getByRole('button',{name:/^#97 car/}).count(),0);
 assert.ok(await page.getByRole('tab',{name:'Class & tracking',exact:true}).getAttribute('aria-selected')==='true');
 assert.ok((await page.locator('.object-editor h3').innerText()).includes('#76'));assert.equal(merges,1);assert.deepEqual(errors,[]);
 console.log('Merged car remains visible/selected under kept ID, source hidden, class tab and explicit confirmation passed. Writes mocked.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
