// All API calls mocked, including scope and review writes.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage({viewport:{width:1500,height:1000}}),errors=[],writes=[];page.on('pageerror',e=>errors.push(e.message));
 const event={key:'1-2',cyclist_id:1,subject_cls:'person',other_id:2,other_cls:'car',frame:150,time_s:5,status:'auto',mode:'pixel_approximate',metrics:{ttc:{status:'no_predicted_collision',value_s:null,reason:'No predicted overlap.'},pet:{status:'calculated',value_s:4,simultaneous_occupancy:false,reason:'Sequential passage.'}}};
 const state={id:'fixture',name:'Interaction scope fixture',status:'ready',meta:{fps:30,width:720,height:480,frames:300},tracks:[{id:1,cls:'person',source:'model',reviewed:true,boxes:[[150,20,20,40,60]]},{id:2,cls:'car',source:'model',reviewed:true,boxes:[[150,200,20,250,60]]}],analysis:{counts:{},speeds:{},facilities:{},events:[event],calibrated:false,pixel_interactions:{status:'evaluated',cell_size_px:8,zone:{polygon_px:[[10,0],[600,0],[600,480],[10,480]]}}}};
 await page.route('**/api/**',async route=>{const q=route.request(),path=new URL(q.url()).pathname;
  if(q.method()!=='GET'){writes.push({path,body:q.postDataJSON()});if(path.endsWith('/interaction-settings'))state.interaction_settings=q.postDataJSON();else if(path.endsWith('/events/1-2'))event.status=q.postDataJSON().status;else throw Error('Unexpected mutation');return route.fulfill({json:state});}
  return route.fulfill(path.endsWith('/video')?{contentType:'video/mp4',body:fs.readFileSync('/tmp/cyclescope-review-fixture.mp4')}:path.endsWith('/timing-measurements')?{json:[]}:{json:state});});
 await page.goto('http://localhost:5173/#/job/fixture');await page.getByRole('button',{name:'Interactions (1)',exact:true}).click();
 assert.equal(await page.locator('.interaction-legend').getAttribute('open'),null);assert.equal(await page.locator('.interaction-technical').getAttribute('open'),null);
 await page.getByRole('button',{name:'Watch moment',exact:true}).click();assert.equal(writes.length,0);
 await page.getByRole('button',{name:'Keep: close interaction',exact:true}).click();await page.getByRole('button',{name:'Kept for review ✓',exact:true}).waitFor();assert.equal(writes.at(-1).body.status,'confirmed');
 await page.getByRole('button',{name:'Dismiss: unrelated',exact:true}).click();await page.getByRole('button',{name:'Dismissed ✓',exact:true}).waitFor();assert.equal(writes.at(-1).body.status,'rejected');
 await page.getByText('Pair types & review area',{exact:true}).click();assert.ok(await page.getByRole('checkbox',{name:'Cyclist–vehicle',exact:true}).isChecked());assert.ok(!(await page.getByRole('checkbox',{name:'Cyclist–cyclist',exact:true}).isChecked()));
 await page.getByRole('checkbox',{name:'Cyclist–cyclist',exact:true}).check();await page.getByRole('checkbox',{name:'Cyclist–pedestrian',exact:true}).check();
 const canvas=page.locator('.interaction-scope canvas');await page.waitForFunction(()=>document.querySelector('.interaction-scope video')?.videoWidth>0);
 const box=await canvas.boundingBox();for(const [x,y] of [[.2,.2],[.7,.2],[.5,.7]])await canvas.click({position:{x:box.width*x,y:box.height*y}});
 await page.getByRole('button',{name:'Save interaction scope',exact:true}).click();await page.waitForFunction(()=>!document.body.innerText.includes('Saving correction…'));
 await page.getByText('✓ Interaction scope saved',{exact:true}).waitFor();
 const saved=writes.find(w=>w.path.endsWith('/interaction-settings')).body;assert.equal(saved.conflict_polygon_px.length,3);assert.equal(saved.pair_types.length,4);
 await page.getByRole('button',{name:'Use full yellow-line zone',exact:true}).click();await page.getByRole('button',{name:'Save interaction scope',exact:true}).click();await page.waitForTimeout(100);assert.equal(writes.at(-1).body.conflict_polygon_px,null);
 await page.getByText('Pair types & review area',{exact:true}).click();await page.setViewportSize({width:390,height:844});await page.locator('.interaction-controls').screenshot({path:'/tmp/cyclescope-interaction-controls-mobile.png'});assert.deepEqual(errors,[]);
 console.log('Short legend, context jump, keep/dismiss, optional VRU pairs, polygon clicks/reset and mobile controls passed; all writes mocked.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
