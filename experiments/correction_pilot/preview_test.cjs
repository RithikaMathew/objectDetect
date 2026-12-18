const {chromium}=require('playwright'), assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await browser.newPage(),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('reports/correction_pilot/preview.html')).href);
 await p.waitForSelector('svg');
 assert.equal(await p.locator('#images svg').count(),2);
 assert.ok(await p.isDisabled('#approve'));
 await p.check('#identity');await p.check('#geometry');
 await p.click('#approve');
 await p.reload();
 assert.match(await p.innerText('#decision'),/Box only/);
 await p.click('#images svg:first-of-type',{strict:false});
 await p.click('#zoom');
 await p.check('#extra');
 await p.uncheck('#boxes');
 const download=p.waitForEvent('download');await p.click('#export');await download;
 for(const [kind,n] of [['Screened',21],['Manual',33],['Relabel',77],['Removal',103],['Filtered out',177]]){
  await p.selectOption('#kind',kind);
  assert.equal(await p.locator('#case option').count(),n);
  if(n>33)assert.ok(await p.isDisabled('#approve'));
 }
 const check=await p.evaluate(async()=>{
  for (const r of data){
    const im=new Image(); im.src=pictures[r.v+'-'+r.f];await im.decode();
    if(im.width!==720||im.height!==480)return r.id
  }return 'all decoded'
 });
 console.log(check,errors);assert.equal(check,'all decoded');assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
