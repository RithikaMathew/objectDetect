// Exercise real drafts and read-only cyclist analysis without submitting edits.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try{
const page=await browser.newPage(),errors=[],mutations=[],draftRequests=[];
page.on('pageerror',e=>errors.push(e.message));
page.setDefaultTimeout(60000); page.on("pageerror",e=>console.log(e.message)); page.on("response",r=>{if(r.status()>=400)console.log(r.status(),r.url())});
await page.route('**/api/**',route=>{
 const req=route.request(),url=new URL(req.url());
 if(url.pathname.endsWith('/facility-drafts'))draftRequests.push(url.pathname);
 if(req.method()!=='GET'){mutations.push(url.pathname);return route.abort()}
 if(url.pathname.endsWith('/video'))return route.abort();
 if(url.pathname.endsWith('/interaction-analysis')&&!url.searchParams.get('cyclist_only'))return route.abort();
 return route.continue();
});
const site=process.env.SITE||'http://localhost:5173';
await page.goto(site+'/#/location-setup/segments/Edgewater%20N');
await page.locator('.road-panel').waitFor();
if(await page.getByText('View AI suggestions separately').count())await page.getByText('View AI suggestions separately').click();
await page.getByRole('button',{name:/^Bike lane 1/}).click();
await page.getByText('Show only this',{exact:true}).click();
await page.getByText('Show all',{exact:true}).click();
await page.goto(site+'/#/location-setup/segments/West%20Orange%20Path');
await page.getByLabel('Reference picture').selectOption('0366a8a1e5');


const preview=page.getByText('View AI suggestions separately',{exact:true});
await preview.waitFor();
assert(!draftRequests.includes('/api/jobs/0366a8a1e5/facility-drafts'));
const count=await page.locator('.road-row').count();
await preview.click();
await page.getByText('Back to my segments').waitFor();
await page.locator('.road-pick').first().click();
await page.getByLabel('Facility type').selectOption('Shoulder');
await page.getByText('Add to my segments').click();
await preview.waitFor();
assert.equal(await page.locator('.road-row').count(),count+1);
await page.reload();
await preview.waitFor();
assert.equal(await page.locator('.road-row').count(),count+1);
for(const [id,n] of [['3e07e8f6e3',0],['14d0230408',13]]){
 await page.goto(site+'/#/job/'+id);
 await page.getByRole('button',{name:'Interactions (Pending)'}).click();
 await page.locator('.interaction-screen summary').first().click();
 const content=await page.locator('.interaction-screen').innerText();
 console.log(id,content.slice(260,550));
 assert(content.includes('Cyclist #'));
 await page.getByRole('button',{name:'Interactions ('+n+')',exact:true}).waitFor();
}
assert.deepEqual(errors,[]);assert.deepEqual(mutations,[]);
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
