// Real isolated API fixture; independent labels never touch actual study labels.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:1200}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/**',async route=>{const u=new URL(route.request().url());u.port='8002';u.hostname='127.0.0.1';const response=await route.fetch({url:u.href});await route.fulfill({response});});
 await page.goto('http://localhost:5173/#/job/123456abcd');await page.getByRole('heading',{name:'Independent labels',exact:true}).waitFor();
 await page.getByText('Create a frozen random sample / second annotator session',{exact:true}).click();
 await page.getByLabel('Annotator',{exact:true}).fill('Browser fixture annotator');
 await page.getByLabel('Was this video used for training?').selectOption('no');
 await page.getByRole('button',{name:'Freeze sample',exact:true}).click();await page.getByText('Sample 1/6',{exact:false}).waitFor();
 const image=page.getByRole('img',{name:/Unannotated sampled frame/});await image.waitFor();await page.waitForFunction(()=>document.querySelector('img')?.naturalWidth===320);
 const canvas=page.getByLabel('Independent label canvas');await canvas.scrollIntoViewIfNeeded();const b=await canvas.boundingBox();
 await page.mouse.move(b.x+b.width*.1,b.y+b.height*.1);await page.mouse.down();await page.mouse.move(b.x+b.width*.4,b.y+b.height*.6);await page.mouse.up();
 await page.getByLabel('Class of independent object 1').selectOption('person');
 assert.equal(await page.getByRole('button',{name:'Next sample',exact:true}).isDisabled(),true);
 await page.getByLabel('I labeled all relevant objects in this frame (including zero if empty)').check();
 await page.getByLabel('Have you previously seen model predictions for this video?').selectOption('no');
 await page.getByRole('button',{name:'Save labels',exact:true}).click();await page.getByText('Saved independently. Assisted review is unchanged.',{exact:true}).waitFor();
 await page.getByRole('button',{name:'Next sample',exact:true}).click();await page.getByText('Sample 2/6',{exact:false}).waitFor();
 assert.equal(await page.getByLabel('Class of independent object 1').count(),0);
 await page.getByRole('button',{name:'Previous sample',exact:true}).click();await page.getByLabel('Class of independent object 1').waitFor();assert.equal(await page.getByLabel('Class of independent object 1').inputValue(),'person');
 await page.reload();await page.getByLabel('Labeling session',{exact:true}).waitFor();
 const opts=await page.getByLabel('Labeling session',{exact:true}).locator('option').all();assert.ok(opts.length>=2);
 assert.deepEqual(errors,[]);console.log('Independent labeling passed: frozen sample, clean decoded image, draw/relabel/save, unsaved guard, frame-specific storage, persisted session, no JS errors.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
