const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await browser.newPage(),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/api/**',async route=>{
   if(route.request().method()!=='GET'){errors.push(route.request().method());return route.abort()}
   // Exercise the unmarked workflow even after the location is saved.
   if(route.request().url().endsWith('/440b613996/camera-setup')){
     const response=await route.fetch();
     return route.fulfill({response,json:{...await response.json(),regions:null,region_profile:null}});
   }
   return route.continue();
 });
 // Record actual canvas labels on each redraw, including after a reload.
 await p.addInitScript(()=>{
   const proto=CanvasRenderingContext2D.prototype,fill=proto.fillText;
   proto.fillText=function(label,...args){
     if(this.canvas.getAttribute('aria-label')==='Camera drawing surface'){
       window.labels.push(label);
     }
     return fill.call(this,label,...args);
   };
   window.labels=[];
 });
 const response=p.waitForResponse(r=>r.url().endsWith('/440b613996/facility-drafts'));
 await p.goto('http://localhost:5173/#/location-setup/segments/Edgewater%20N');
 const data=(await (await response).json()).regions;
 const names=data.map(r=>r.name);
 const top=p.locator('.road-pick').first();
 await top.waitFor();
 assert.match(await top.innerText(),/Bike lane 1.*Excel · Bike Lane/s);
 await top.click();
 const canvas=p.getByLabel('Camera drawing surface');
 await canvas.scrollIntoViewIfNeeded();
 const box=await canvas.boundingBox();
 const [x,y]=data.find(r=>r.name==='Bike lane 1').points.find(([x,y])=>x>20&&x<680&&y>20&&y<440);
 await p.mouse.move(box.x+x*box.width/720,box.y+y*box.height/480);
 await p.mouse.down();
 await p.mouse.move(box.x+(x+12)*box.width/720,box.y+(y+5)*box.height/480,{steps:6});
 await p.mouse.up();
 async function check(){
   await p.waitForFunction(names=>names.every(n=>window.labels.slice(-names.length).includes(n)),names,{timeout:5000});
 }
 await check();
 const key='cyclescope-road-segments:Edgewater N:720x480';
 const expected=await p.evaluate(key=>{
   const {items}=JSON.parse(localStorage.getItem(key));
   const {points:draft,name,type}=items.find(r=>r.name==='Bike lane 1');
   const regions=[],edit={proposal:name,type,index:-1};
   localStorage.setItem(key,JSON.stringify({draft,regions,name,edit}));
   return draft;
 },key);
 assert.notDeepEqual(expected,data.find(r=>r.name==='Bike lane 1').points);
 await p.reload();
 await check();
 const lane=()=>p.evaluate(key=>JSON.parse(localStorage.getItem(key)).items.find(r=>r.name==='Bike lane 1').points,key);
 assert.deepEqual(await lane(),expected);
 await p.reload();
 await check();
 assert.deepEqual(await lane(),expected);
 const rows=p.locator('.road-row');
 assert.equal(await rows.count(),names.length);
 await p.getByLabel('Delete Bike lane 1').click();
 assert.equal(await rows.count(),names.length-1);
 await p.getByRole('button',{name:'Undo',exact:true}).click();
 assert.deepEqual(await lane(),expected);
 await p.getByRole('button',{name:/Add segment/}).click();
 assert.equal(await canvas.evaluate(el=>getComputedStyle(el).cursor),'crosshair');
 assert.equal(await p.getByLabel('Facility type').inputValue(),'Bike lane');
 await p.getByLabel('Facility type').selectOption('Shoulder');
 const undoPoint=p.getByRole('button',{name:'Undo last point'});
 assert(await undoPoint.isDisabled());
 await canvas.click({position:{x:32,y:42}});
 await undoPoint.click();
 assert(await undoPoint.isDisabled());
 assert.equal(await p.getByLabel('Facility type').inputValue(),'Shoulder');
 for(const [x,y] of [[50,100],[150,60],[200,140]])await canvas.click({position:{x,y}});
 await undoPoint.click();
 assert(await p.getByText('Finish segment (2)').isDisabled());
 await canvas.click({position:{x:200,y:140}});
 await p.getByText('Finish segment (3)').click();
 assert.equal(await rows.count(),names.length+1);
 assert.equal(await canvas.evaluate(el=>getComputedStyle(el).cursor),'grab');
 await p.getByText('Add corner',{exact:true}).click();
 assert.equal(await canvas.evaluate(el=>getComputedStyle(el).cursor),'crosshair');
 await p.getByText('Cancel adding corner').click();
 let payload;
 await p.route('**/camera-regions',route=>{
   payload=route.request().postDataJSON();
   return route.fulfill({json:{regions:payload.regions}});
 });
 await p.getByRole('button',{name:/Save .* segments/}).click();
 await p.getByText(/Saved segments/).waitFor();
 assert.equal(payload.regions.length,names.length+1);
 assert.deepEqual(payload.regions.find(r=>r.name==='Bike lane 1').points,expected);
 assert.equal(payload.regions.at(-1).type,'Shoulder');
 assert.deepEqual(errors,[]);
 console.log(names.length,'areas visible through drag, accept and reload');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
