const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const page=await browser.newPage();let pinned=false;const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/**',route=>{const request=route.request(),url=new URL(request.url());
 if(url.pathname.endsWith('/video-storage')){if(request.method()==='PUT')pinned=url.searchParams.get('pinned')==='true';return route.fulfill({json:{cached:true,pinned,managed:true}})}
 if(url.pathname==='/api/jobs')return route.fulfill({json:[{id:'1234567890',name:'Cache fixture',location:'Test location',status:'ready'}]});
 return route.fulfill({json:{locations:[],years:[],statistics:[],totals:{},available_years:[]}});
 });
 await page.goto('http://localhost:5173/#/library');
 await page.locator('.video-folder summary').click();
 await page.getByRole('button',{name:'Keep offline',exact:true}).click();
 await page.getByRole('button',{name:'✓ Kept offline · release',exact:true}).waitFor();assert.equal(pinned,true);
 await page.getByRole('button',{name:'✓ Kept offline · release',exact:true}).click();await page.getByRole('button',{name:'Keep offline',exact:true}).waitFor();assert.equal(pinned,false);assert.deepEqual(errors,[]);
 console.log('Video cache pin/release controls passed; writes mocked.');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
