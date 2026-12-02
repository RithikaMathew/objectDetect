// API writes are mocked: never edits saved research annotations.
const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
let state={id:'fixture',name:'Bulk fixture',status:'ready',meta:{fps:30,frames:100,width:720,height:480},tracks:[1,2,3].map(id=>({id,cls:id===3?'person':'cyclist',orig_cls:'cyclist',source:'model',boxes:[[0,10*id,10,40,60]],reviewed:false})),analysis:{counts:{},speeds:{},computed_speeds:{},speed_status:{},facilities:{},events:[],calibrated:false}};
const writes=[];let reject=false;
await page.route('**/api/**',async r=>{const q=r.request(),p=new URL(q.url()).pathname;
if(q.method()!=='GET'){
 assert.equal(p,'/api/jobs/fixture/tracks/bulk');assert.equal(q.method(),'POST');const body=q.postDataJSON();writes.push(body);
 if(reject){reject=false;return r.fulfill({status:422,json:{detail:'Selection changed; try again'}});}
 for(const t of state.tracks.filter(t=>body.track_ids.includes(t.id))){if(body.action==='delete')t.deleted=true;else t.cls=body.cls;t.reviewed=true;}
 return r.fulfill({json:state});}
if(p.endsWith('/timing-measurements'))return r.fulfill({json:[]});if(p.endsWith('/video'))return r.fulfill({status:204});return r.fulfill({json:state});});
await page.goto('http://localhost:5173/#/job/fixture');await page.getByRole('button',{name:'Select multiple objects',exact:true}).click();
await page.getByLabel('Select object 1',{exact:true}).check();assert.equal(writes.length,0);assert.ok(state.tracks.every(t=>!t.reviewed));
await page.getByRole('button',{name:'Select all shown (2)',exact:true}).click();await page.getByText('2 objects selected',{exact:true}).waitFor();
await page.getByLabel('Bulk object class',{exact:true}).selectOption('person');await page.getByRole('button',{name:'Apply class',exact:true}).click();await page.getByText('2 objects changed to person.',{exact:true}).waitFor();assert.deepEqual(writes[0],{track_ids:[1,2],action:'set_class',cls:'person'});
await page.getByLabel('Show pedestrians',{exact:true}).check();await page.getByRole('button',{name:'Select all shown (3)',exact:true}).click();
// Filter changes clear selection, so invisible tracks are never included accidentally.
await page.getByLabel('Show pedestrians',{exact:true}).uncheck();await page.getByText('0 objects selected',{exact:true}).waitFor();await page.getByLabel('Show pedestrians',{exact:true}).check();
await page.getByLabel('Select object 1',{exact:true}).check();await page.getByLabel('Select object 2',{exact:true}).check();reject=true;await page.getByRole('button',{name:'Delete selected (2)',exact:true}).click();await page.getByText('Selection changed; try again',{exact:true}).waitFor();assert.ok(await page.getByLabel('Select object 1',{exact:true}).isChecked());assert.ok(state.tracks.every(t=>!t.deleted));
await page.getByRole('button',{name:'Delete selected (2)',exact:true}).click();await page.getByText('2 objects deleted. Use Show deleted to restore an object.',{exact:true}).waitFor();assert.equal(await page.getByLabel('Select object 1',{exact:true}).count(),0);assert.equal(await page.getByLabel('Select object 3',{exact:true}).count(),1);assert.deepEqual(writes.at(-1).track_ids,[1,2]);
await page.setViewportSize({width:390,height:844});await page.getByRole('button',{name:'Select all shown (1)',exact:true}).click();assert.ok(await page.getByRole('button',{name:'Delete selected (1)',exact:true}).isEnabled());await page.locator('.bulk-controls').screenshot({path:'/tmp/cyclescope-bulk-controls.png'});assert.deepEqual(errors,[]);console.log('Bulk selection, scoped edits, errors and mobile controls passed; all writes mocked.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
