const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await b.newPage();
 p.setDefaultTimeout(25000);
 await p.goto('http://localhost:8765/#/location-results/Baxter');
 await p.getByText('Speed Analysis',{exact:true}).first().click();
 const box=p.getByRole('region',{name:'Homography width comparison'});
 await box.waitFor();
 assert.equal(await box.locator('tbody tr').count(),9);
 const ds=box.locator('tr').filter({hasText:'Direction Shift'});
 assert.match(await ds.innerText(),/0.575/);
 await box.getByLabel('Study sample').selectOption('Combined');
 assert.match(await ds.innerText(),/0.903/);
 await box.getByLabel('Coverage study').selectOption('history');
 await ds.getByText(/0.908/).waitFor();
 await box.getByLabel('Matched cyclists').check();
 await box.getByLabel(/^No H/).selectOption('original');
 assert.match(await ds.innerText(),/0.701/);
 await box.getByLabel('Measure').selectOption('frames');
 assert.match(await ds.innerText(),/1.567/);
 console.log('Width comparison passed');
 }finally{await b.close()}
})();
