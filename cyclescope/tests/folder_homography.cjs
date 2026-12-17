const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await b.newPage(),errors=[];
 p.on('pageerror',e=>{console.log(e.message);errors.push(e.message)});
 p.setDefaultTimeout(20000);
 await p.route('**/api/**',route=>{if(route.request().method()!=='GET'){errors.push(route.request().method());return route.abort()}return route.continue()});
 const approvals={};
 await p.route('**/ground-planes',route=>{
   const req=route.request(),key=req.url();
   if(req.method()==='POST'){
     const a=req.postDataJSON();
     approvals[key]={revision:'1',areas:{[a.pair+'/'+a.surface]:a}}; if(Object.keys(approvals).length===2)approvals.baxter=approvals[key];
   }
   return route.fulfill({json:approvals[key]||approvals.baxter||{revision:'',areas:{}}});
 });
 const url='http://localhost:5173/';
 for(const site of ['Edgewater N','Baxter']){
 await p.goto(url+'#library');
 const folder=p.locator('.video-folder').filter({has:p.getByText(site,{exact:true})}).first();
 await folder.locator('summary').first().click();
 await folder.getByRole('link',{name:'Homography'}).click();
 const img=p.getByLabel('Camera drawing surface');
 await img.waitFor();
 if(site==='Baxter'){
   await p.waitForFunction(()=>{const c=document.querySelector('canvas');return c&&c.getContext('2d').getImageData(0,0,c.width,c.height).data.filter((x,i)=>i%4===3&&x>0).length>c.width*c.height*.05});
   await p.getByLabel('Bird’s-eye view').check();
   await p.getByLabel('Rectified ground rectangle').waitFor();
 }
 await p.locator('select').filter({hasText:'Independent · measured'}).selectOption('measured');
 const box=await img.boundingBox();
 for(const [x,y] of [[100,200],[100,390],[630,390],[630,200]])await img.click({position:{x:x*box.width/720,y:y*box.height/480}});
 await p.getByLabel('Length AC (ft)').fill('50');
 await p.getByLabel('Width AB (ft)').fill('20');
 await p.getByRole('button',{name:'Approve calibration'}).click();
 await p.getByText(/Approved and saved/).waitFor();
 await p.reload();
 await p.getByLabel('Bird’s-eye view').check();
 await p.getByLabel('Rectified ground rectangle').waitFor();
 assert.equal(await p.getByLabel('Length AC (ft)').inputValue(),'50');
 assert.equal(await p.getByLabel('Projection coverage').count(),0);
 await p.getByLabel('Surface',{exact:true}).selectOption('Sidewalk');
 await p.getByLabel('Calibration',{exact:true}).selectOption('measured');
 assert.equal(await p.getByLabel('Width AB (ft)').inputValue(),'');
 console.log(site,'saved, reloaded and checked independent presets');
 }
 await p.goto(url+'#/location-results/Baxter');
 await p.getByText('Speed Analysis',{exact:true}).first().click();
 await p.locator('.projective select').selectOption('c6f7a12238:1');
 const lab=p.locator('.projection-limits');
 await lab.locator('summary').first().click();
 const mode=lab.getByLabel('Experiment',{exact:true});
 await mode.selectOption('edge_strip');
 await lab.getByText(/11.137 mph/).waitFor();
 await mode.selectOption('custom');
 await lab.getByText('Load folder calibration').click();
 assert.equal(await lab.getByLabel('Length AC (ft)').inputValue(),'50');
 await lab.getByText('Evaluate area').click();
 await lab.getByText(/screened positions/).waitFor();
 assert.deepEqual(errors,[]);
 console.log('Baxter edge projection and custom import passed');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
