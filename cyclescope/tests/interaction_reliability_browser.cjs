// Mocked research data and GET-only routes. No saved annotations are modified.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),cp=require('node:child_process'),fs=require('node:fs');
(async()=>{
 const video='/tmp/cyclescope-reliability-fixture.mp4';cp.execFileSync('ffmpeg',['-v','error','-y','-f','lavfi','-i','color=c=gray:s=720x480:r=30:d=3','-c:v','libx264','-pix_fmt','yuv420p',video]);
 const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const page=await browser.newPage({viewport:{width:1450,height:1000}}),errors=[];page.setDefaultTimeout(10000);page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{window.drawnLabels=[];const old=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(text,...args){window.drawnLabels.push(text);if(window.drawnLabels.length>200)window.drawnLabels.shift();return old.call(this,text,...args);};});
 const event={key:'1-2',cyclist_id:1,other_id:2,subject_cls:'cyclist',other_cls:'car',frame:12,time_s:.4,status:'auto',mode:'pixel_approximate',calculation_version:'pixel_pairing_v2_legacy_metrics',metrics:{ttc:{status:'calculated',value_s:0,frame:12,time_s:.4,reason:'Estimated footprints overlap.'},pet:{status:'calculated',value_s:.2,frame:21,time_s:.7,reason:'Sequential occupancy.'}},review_diagnostics:{flags:[{code:'possible_cross_class_duplicate',ids:[1,2],reason:'Human review only; no automatic merge.'}],support:{ttc_zero_image_overlap:true,ttc_explanation:'Observed image overlap.',pet_explanation:'Supported entry/exit observations.',tracks:[{id:1,observed_points:8,continuous_runs:2,missing_frames:3,velocity_fits:4,median_frame_interval_s:1/30}],anchors:{ttc:{frame:12,source_frame:13,time_s:.4,predicted_overlap_time_s:.4},pet:{frame:21,source_frame:22,time_s:.7}}}}};
 const state={id:'fixture',name:'Reliability fixture',status:'ready',meta:{fps:25,width:720,height:480,frames:90},tracks:[1,2].map(id=>({id,cls:id===1?'cyclist':'car',source:'repository',reviewed:true,boxes:[12,21].map(frame=>[frame,100*id,100,100*id+80,200])})),analysis:{counts:{cyclist:1,car:1},speeds:{},facilities:{},calibrated:false,pixel_interactions:{status:'evaluated'},events:[event]}};
 await page.route('**/api/**',async route=>{const req=route.request(),path=new URL(req.url()).pathname;assert.equal(req.method(),'GET');return route.fulfill(path.endsWith('/video')?{path:video,contentType:'video/mp4',headers:{'Accept-Ranges':'bytes','Content-Length':String(fs.statSync(video).size)}}:path.endsWith('/interaction-frame-times')?{json:{times:Array.from({length:90},(_,i)=>i/30)}}:path.endsWith('/timing-measurements')?{json:[]}:{json:state});});
 await page.goto('http://localhost:5173/#/job/fixture');await page.getByRole('button',{name:'Interactions (1)',exact:true}).click();
 await page.getByRole('button',{name:'Exact event',exact:true}).click();await page.waitForFunction(()=>document.querySelector('.time')?.textContent.includes('frame 12 · 0.40 s'));
 await page.locator('summary').filter({hasText:'Evidence & limitations'}).click();
 await page.getByText('TTC zero means estimated image footprints already overlap. Physical collision is not verified.',{exact:true}).waitFor();
 await page.getByText('Possible duplicate / class confusion',{exact:true}).waitFor();
 await page.getByRole('button',{name:'Show PET evidence',exact:true}).click();await page.waitForFunction(()=>document.querySelector('.time')?.textContent.includes('frame 21 · 0.70 s'));
 await page.waitForFunction(()=>window.drawnLabels.includes('#1 cyclist')&&window.drawnLabels.includes('#2 car'));
 const t=await page.locator('video').evaluate(v=>v.currentTime);assert.ok(Math.abs(t-.701)<.01,`Unexpected PTS seek ${t}`);
 assert.equal(await page.getByRole('button',{name:'Select multiple interactions',exact:true}).count(),1);
 await page.locator('li.event').screenshot({path:'/tmp/cyclescope-reliability-diagnostics.png'});
 assert.deepEqual(errors,[]);console.log('Exact TTC/PET evidence frames, PTS vs nominal FPS, both boxes, review flags and overlap disclaimer passed; GET-only fixtures.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
