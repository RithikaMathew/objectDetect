// Delayed review saves and compact class patches; all writes are mocked.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage({viewport:{width:1450,height:1100}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 const state={id:'fastfixture',name:'Fast review fixture',status:'ready',meta:{fps:30,width:720,height:480,frames:90},tracks:[1,2].map(id=>({id,cls:'cyclist',source:'repository',reviewed:false,boxes:[[0,20*id,20,20*id+40,150]]})),analysis:{events:[],counts:{cyclist:2},speeds:{},facilities:{}}};
 let release;const gate=new Promise(resolve=>release=resolve);let pending=0,version=0,refreshes=0;
 await page.route('**/api/**',async r=>{const req=r.request(),url=new URL(req.url()),p=url.pathname;
  if(p.endsWith('/video'))return r.fulfill({path:'/tmp/cyclescope-reliability-fixture.mp4',contentType:'video/mp4',headers:{'Accept-Ranges':'bytes','Content-Length':String(fs.statSync('/tmp/cyclescope-reliability-fixture.mp4').size)}});
  if(req.method()==='PATCH'){assert.equal(url.searchParams.get('compact'),'true');const changes=req.postDataJSON(),id=Number(p.split('/').pop()),v=++version;
   if(!changes.cls){pending++;await gate;}
   const scientific=!!changes.cls;return r.fulfill({json:{id:state.id,compact_edit:true,edit_version:v,review_revision:String(v),track_patch:{id,changes:{...changes,reviewed:true}},analysis_map_patch:{},analysis_patch:scientific?{events:[],interactions_pending:true}:{}}});
  }
  if(p.endsWith('/interaction-analysis')){refreshes++;return r.fulfill({json:{id:state.id,review_revision:String(version),analysis:{...state.analysis,interactions_pending:false}}});}
  return r.fulfill({json:p.endsWith('/timing-measurements')?[]:p.endsWith('/interaction-frame-times')?{times:[]}:state});
 });
 await page.goto('http://localhost:5173/#/job/fastfixture');
 await page.getByRole('button',{name:/^#1 cyclist/}).click();await page.waitForTimeout(100);assert.equal(pending,1);
 await page.getByRole('button',{name:/^#2 cyclist/}).click({timeout:1500});await page.waitForTimeout(100);assert.equal(pending,2);
 assert.ok(await page.getByRole('tab',{name:'Speed',exact:true}).isEnabled());release();await page.waitForTimeout(150);
 await page.locator('.tool-review select').first().selectOption('person');await page.waitForTimeout(200);assert.equal(await page.locator('.tool-review select').first().inputValue(),'person');assert.equal(refreshes,0);
 await page.getByRole('button',{name:/^#1 cyclist/}).click();await page.getByRole('tab',{name:'Speed',exact:true}).click();
 assert.deepEqual(errors,[]);console.log('Delayed automatic review leaves selection responsive; compact class updates preserve other tracks; interactions deferred. All writes mocked.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
