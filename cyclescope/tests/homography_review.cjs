const {chromium}=require('playwright'),assert=require('node:assert/strict');
const rows=require('../../experiments/trajectory_review/unresolved.json');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await browser.newPage(),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 p.setDefaultTimeout(30000);
 await p.goto('http://localhost:8765/#/location-results/Pleasant%20Hill%20Path');
 await p.getByRole('button',{name:'Homography Review'}).click();
 const area=p.getByRole('region',{name:'Homography review',exact:true});
 await area.getByRole('heading',{name:/Deleted study track/}).waitFor();
 assert.equal(await area.locator('a').count(),2);
 await area.locator('select').first().selectOption('');
 const waitFrame=f=>p.waitForFunction(f=>{
  const el=document.querySelector('.stage video');
  return el&&el.readyState>=2&&!el.seeking&&Math.floor(el.currentTime*29.97+.001)===f&&document.querySelector('.stage .time').innerText.startsWith('frame '+f+' ');
 },f);
 for(const [i,r] of rows.entries()){
   if(i)await area.getByRole('button',{name:'Next',exact:true}).click();
   await waitFrame(r.mid);
   const result=area.locator('[aria-label="Experimental result"]');
   await result.waitFor();
   const saved=require('../../experiments/interval_tracking/proposals.json').find(a=>a.video===r.video&&a.track===r.track);
   assert.ok((await result.innerText()).includes(saved.results[saved.selected].mph.toFixed(2)));
   if(i===1){
     const done=p.waitForResponse(res=>res.url().endsWith('?recalculate=true'));
     await area.getByRole('button',{name:'Recalculate trajectory'}).click();
     assert.equal((await done).status(),200);
   }
   await area.getByRole('button',{name:/Fit start/}).click();
   await waitFrame(saved.results[saved.selected].start);
   assert.equal(await area.locator('a').count(),r.active?1:2);
   console.log(r.video,r.track,'OK');
 }
 assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
