const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await browser.newPage({viewport:{width:1440,height:960}}),errors=[];
 p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
 p.setDefaultTimeout(90000);
 await p.route('**/api/**',route=>{
   const req=route.request();
   if(req.method()!=='GET'){errors.push(req.method());return route.abort()}
   if(req.url().endsWith('/video'))return route.abort();
   return route.continue();
 });
 for(const id of ['eddd194b61','14d0230408']){
 await p.goto('http://localhost:5173/#/job/'+id);
 await p.getByRole('button',{name:/^Interactions \(/}).first().click();
 const panel=p.locator('.interaction-controls');
 await panel.locator('.ix-stats').waitFor();
 console.log((await panel.innerText()).slice(0,460));
 if(process.env.IX_SHOTS)await panel.screenshot({path:'/tmp/'+id+'.png'});
 assert.equal(await panel.locator('details[open]').count(),0);
 if(id==='eddd194b61'){
 assert.match(await panel.innerText(),/36 vehicle tracks skipped/);
 assert.match(await panel.innerText(),/27.79 s/);
 }else{
 for(const mode of ['Observed','Reconstructed']){
 await panel.getByRole('button',{name:new RegExp('^'+mode)}).click();
 const rows=panel.locator('tbody tr');
 assert.equal(await rows.count(),Number(await panel.locator('.ix-stats strong').nth(2).innerText()));
 await rows.last().getByRole('button').click();
 assert.equal(await rows.last().getAttribute('aria-selected'),'true');
 }
 }
 }
 assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
