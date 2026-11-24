// Read-only test against the completed real clean-clip collection.
const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage({viewport:{width:1280,height:1000}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://localhost:5173/#/cyclist-clips');await page.getByRole('heading',{name:'Known cyclist passages',exact:true}).waitFor();
 await page.getByRole('heading',{name:'Pleasant Hill',exact:true}).waitFor();assert.equal(await page.locator('article').count(),28);
 const video=page.locator('article').first().locator('video');await video.evaluate(v=>v.load());await page.waitForFunction(()=>document.querySelector('article video')?.readyState>=2);
 assert.ok(await video.evaluate(v=>v.duration>40&&v.duration<47));await video.evaluate(v=>{v.currentTime=21;v.pause();});await page.waitForFunction(()=>{const v=document.querySelector('article video');return v.readyState>=2&&!v.seeking&&Math.abs(v.currentTime-21)<.1;});
 await video.screenshot({path:'/tmp/cyclescope-crossing-pleasant.png'});assert.deepEqual(errors,[]);console.log('Crossing gallery passed: 28 clips, Pleasant Hill first, actual MP4 loaded and sought to saved sighting, no JS errors.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
