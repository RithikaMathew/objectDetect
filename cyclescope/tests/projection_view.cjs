const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await b.newPage(),errors=[];
 p.setDefaultTimeout(60000);
 p.on('pageerror',e=>errors.push(e.message));
 for(const site of ['Baxter','Pleasant Hill Path']){
 await p.goto('http://localhost:5173/#/location-results/'+encodeURIComponent(site));
 await p.getByText('Speed Analysis',{exact:true}).first().click();
 const viewer=p.locator('[aria-label="Projection viewer"]');
 await viewer.waitFor();
 if(site==='Baxter'){
 await p.locator('.projective select').selectOption('49f2107574:2');
 await viewer.getByText(/21.43 mph/).waitFor();
 assert.match(await viewer.innerText(),/Camera reference/);
 const row=await p.locator('.atomic-speed-table tbody tr').first().innerText();
 console.log(row);assert.match(row,/paired cyclists/);
 }
 await viewer.locator('image').first().waitFor({state:'attached'});
 const href=await viewer.locator('image').first().getAttribute('href');
 console.log(site,href);
 assert.equal(await viewer.locator('image').count(),2);
 if(site!=='Baxter'){
 assert.match(href,/kind=video/);
 await viewer.getByText('Next',{exact:true}).click();
 await p.waitForFunction(old=>document.querySelector('[aria-label="Projection viewer"] image')?.getAttribute('href')?.includes('kind=video')&&document.querySelector('[aria-label="Projection viewer"] image').getAttribute('href')!==old,href);
 }
 if(site==='Baxter')await p.locator('.projective select').selectOption('14d0230408:8');
 const lab=viewer.locator('.projection-limits');
 await lab.locator('summary').first().click();
 if(site==='Baxter'){
 await lab.getByText(/9.091 mph/).waitFor();
 await lab.getByText(/Compare coverage/).click();
 await lab.getByText('30/38',{exact:true}).first().waitFor();
 await lab.getByLabel('Experiment',{exact:true}).selectOption('custom');
 const svg=lab.locator('svg[aria-label="Independent area editor"]');
 await svg.locator('image').waitFor({state:'attached'});
 await svg.scrollIntoViewIfNeeded();
 const box=await svg.boundingBox();
 for(const [x,y] of [[100,200],[100,390],[630,390],[630,200]])
   await svg.click({position:{x:x*box.width/720,y:y*box.height/480}});
 await lab.getByLabel('Length AC (ft)').fill('50');
 await lab.getByLabel('Width AB (ft)').fill('20');
 await lab.getByText('Evaluate area').click();
 await lab.getByText('Save local area').click();
 await lab.getByText(/Saved in this browser/).waitFor();
 }else{
 await lab.getByLabel('Experiment',{exact:true}).selectOption('pose_across50');
 await lab.getByText(/screened positions/).waitFor();
 }
 await p.getByLabel('Compare method').selectOption('track_based');
 assert.deepEqual(errors,[]);
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
