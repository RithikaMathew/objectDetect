// Read-only verification of real extracted inspection images.
const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage({viewport:{width:1280,height:1000}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://localhost:5173/#/timing-line-frames');await page.getByRole('heading',{name:'Timing-line inspection · five locations',exact:true}).waitFor();
 await page.getByRole('heading',{name:'Baxter · Baxter',exact:true}).waitFor();assert.equal(await page.locator('article').count(),6);assert.equal(await page.getByText(/2022 camera sidecar only/).count(),2);
 const image=page.getByRole('img',{name:'Baxter inspection preview',exact:true});await image.scrollIntoViewIfNeeded();await image.evaluate(i=>i.decode());assert.ok(await image.evaluate(i=>i.naturalWidth>0));
 await page.getByRole('link',{name:'Open inspection frames',exact:true}).first().click();await page.getByRole('heading',{name:'Independent labels · timing-line inspection',exact:true}).waitFor();await page.getByText('Image 1/3',{exact:true}).waitFor();
 assert.equal(await page.getByRole('button',{name:'Save labels',exact:true}).count(),0);
 await page.getByRole('button',{name:'Next image',exact:true}).click();await page.getByText('Image 2/3',{exact:true}).waitFor();await page.getByText('Requested playback offset: 30 seconds in the source hourly video',{exact:true}).waitFor();
 await page.getByRole('img',{name:'Baxter timing-line inspection image 2',exact:true}).evaluate(i=>i.decode());await page.getByRole('img',{name:'Baxter timing-line inspection image 2',exact:true}).screenshot({path:'/tmp/cyclescope-baxter-inspection.png'});
 assert.deepEqual(errors,[]);console.log('Timing-line frames passed: five sites/six views, Silver Star 2022 warnings, clean image decode, independent inspection opens and changes image, no labeling requirement or JS errors.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
