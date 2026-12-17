const {chromium}=require('playwright'), assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try{
 const p=await browser.newPage(),errors=[];
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
 p.setDefaultTimeout(90000);
 await p.goto((process.env.SITE||'http://localhost:5173')+'/#/location-results/Baxter');
 await p.getByText('Speed Analysis',{exact:true}).first().click();
 await p.locator('.manual-dist').waitFor();
 console.log((await p.locator('.manual-dist').innerText()).slice(0,260));
 assert.equal(await p.locator('.manual-list a').count(),38);
 assert.equal(await p.locator('.speed-stacked').count(),8);
 for(const label of ['Speed MAE','Crossing MAE']){
 const chart=p.locator('.speed-chart').filter({hasText:label}).first();
 await chart.getByText(/paired/).first().waitFor();
 console.log((await chart.innerText()).slice(0,170));
 assert.equal(await chart.locator('.speed-chart-track > span').evaluateAll(els=>els.filter(e=>e.clientWidth>0).length),8);
 }
 await p.getByText(/Detailed analysis · Predicted/).click();
 await p.locator('.speed-scatter select, .speed-chart select').last().selectOption('direction_shift');
 assert.equal(await p.locator('.speed-scatter button').count(),38);
 await p.locator('.manual-hist button:enabled').first().click();
 assert.ok(await p.locator('.manual-list a').count()<38);
 assert.match(await p.locator('.manual-list a').first().getAttribute('href'),/^#\/job\/.*\?rider=/);
 await p.getByLabel('Chart sample').selectOption('independent');
 await p.getByText(/No complete manual speeds in this sample/).waitFor();
 assert.deepEqual(errors,[]);
 console.log('Passed');
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
