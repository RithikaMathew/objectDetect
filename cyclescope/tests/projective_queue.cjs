const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await b.newPage(),errors=[];
 p.setDefaultTimeout(120000);
 p.on('pageerror',e=>errors.push(e.message));
 for(const [site,n] of [['Baxter',38],['Pleasant Hill Path',11],['West Orange Path',27]]){
 await p.goto('http://localhost:5173/#/location-results/'+encodeURIComponent(site));
 await p.getByText('Speed Analysis',{exact:true}).first().click();
 const box=p.locator('.projective');
 await box.waitFor();
 await p.waitForFunction(n=>document.querySelectorAll('.projective select option').length===n,n);
 assert.equal(await box.locator('tbody tr').count(),18);
 if(site==='Baxter'){
 assert.match(await box.innerText(),/2.070 → 1.846/);
 await box.locator('input').check();
 assert.equal(await box.locator('select option').count(),15);
 await box.locator('select').selectOption({index:1});
 }
 await p.getByRole('button',{name:'Review Queue',exact:true}).click();
 await p.locator('.queue-method').first().waitFor();
 const links=p.locator('tbody a[href*="?rider="]:visible');
 const ids=await links.evaluateAll(a=>a.map(x=>x.href));
 assert.equal(new Set(ids).size,ids.length);
 if(site==='West Orange Path')assert(ids.some(x=>x.endsWith('3e07e8f6e3?rider=4')));
 if(site==='Baxter')assert(ids.some(x=>x.endsWith('b0e6214262?rider=4')));
 if(site==='Pleasant Hill Path')assert(!ids.some(x=>x.endsWith('16f2efafd3?rider=4562')));
 await p.locator("select:has(option[value=warnings])").selectOption("warnings");
 
 const warning=p.locator('.queue-method').filter({hasText:'mph'}).first();
 await warning.locator('summary').click();
 assert.match(await warning.innerText(),/frame/);
 console.log(site,n,ids.length,(await warning.innerText()).slice(0,180));
 }
 assert.deepEqual(errors,[]);
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exit(1)});
