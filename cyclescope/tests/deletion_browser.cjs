// API fixtures only; never deletes a real uploaded video.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
  const page=await browser.newPage(),errors=[];let removed=false;
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/api/**',async route=>{
   const req=route.request(),path=new URL(req.url()).pathname;
   if(req.method()==='DELETE'){
    await new Promise(resolve=>setTimeout(resolve,800));removed=true;
    return route.fulfill({json:{id:'123456abcd',deleted:true}});
   }
   const body=path==='/api/jobs'?(removed?[]:[{id:'123456abcd',name:'Processing deletion fixture',status:'processing'}]):path==='/api/config'?{processing_workers:2}:{rows:[],sessions:[],references:[]};
   await route.fulfill({json:body});
  });
  await page.goto('http://localhost:5173/#library');
  const button=page.getByRole('button',{name:'Delete',exact:true});await button.waitFor();assert.equal(await button.isEnabled(),true);
  await button.click();await page.getByRole('button',{name:'Stop processing and delete',exact:true}).click();
  const pending=page.getByRole('button',{name:'Stopping and deleting…',exact:true});await pending.waitFor();assert.equal(await pending.isDisabled(),true);
  await page.getByText('No uploaded videos yet.',{exact:true}).waitFor();assert.equal(removed,true);assert.deepEqual(errors,[]);
  console.log('Processing deletion UI passed: enabled Delete, explicit stop confirmation, pending state, row removal; no JS errors.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
