// GET-only diagnostic. Do not start an inference job or edit the reviewed rider.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await b.newPage({viewport:{width:1440,height:1080}}),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 p.setDefaultTimeout(15000);
 await p.route('**/api/**',route=>{
   const req=route.request(),path=new URL(req.url()).pathname;
   if(req.method()!=='GET')return route.fulfill({json:{status:'unavailable'}});
   if(path.endsWith('/video'))return route.abort();
   return route.continue();
 });
 await p.goto('http://localhost:5173/#/job/c842626de9?rider=5');
 const methods=p.locator('.speed-workspace-controls select').last();
 await methods.locator('option[value="direction_shift"]').waitFor({state:'attached'});
 assert.equal(await methods.locator('option').count(),9);
 await methods.selectOption('direction_shift');
 const section=p.getByRole('region',{name:'Selected method crossings'});
 const text=await section.innerText();
 console.log(text);
 assert.match(text,/18.30 mph/);
 assert.match(text,/Human-assisted/);
 assert.match(text,/Extrapolated/);
 assert.match(text,/Interpolated/);
 assert.match(text,/Low confidence/);
 assert.match(text,/64 stationary/);
 await methods.selectOption('manual');
 assert.match(await section.innerText(),/Manual tire-contact mark/);
 assert.deepEqual(errors,[]);
 }finally{await b.close();}
})().catch(e=>{console.error(e);process.exit(1)});
