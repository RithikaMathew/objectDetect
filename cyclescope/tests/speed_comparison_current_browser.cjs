// Live GET-only test: popup text selection and current saved gate speeds.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{const b=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const p=await b.newPage({viewport:{width:1440,height:1100}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/api/**',r=>{assert.equal(r.request().method(),'GET');return r.continue();});
 await p.goto('http://localhost:5173');await p.getByRole('tab',{name:'Speed comparisons',exact:true}).click();await p.getByLabel('Search study evidence',{exact:true}).fill('Pleasant Hill');await p.getByRole('button',{name:'Compare Pleasant Hill speeds',exact:true}).click();
 const dialog=p.getByRole('dialog');await dialog.waitFor();const select=dialog.getByLabel('Current speed comparison video');await select.waitFor({timeout:30000});await select.selectOption('16f2efafd3');await dialog.getByText('Current mean · 6 cyclist tracks with speeds',{exact:true}).waitFor();assert.ok((await dialog.innerText()).includes('9.04'));
 // Text selection can produce a click targeted at the dialog itself, not its child.
 const text=dialog.getByText('Excel reference mean · 41 observations',{exact:true});const tb=await text.boundingBox(),db=await dialog.boundingBox();
 await p.mouse.move(tb.x+10,tb.y+tb.height/2);await p.mouse.down();await p.mouse.move(db.x-8,db.y+20,{steps:10});await p.mouse.up();assert.ok(await dialog.isVisible());
 await select.selectOption('13c0d9a70f');await dialog.getByText('Current mean · 1 cyclist tracks with speeds',{exact:true}).waitFor();assert.ok(await dialog.isVisible());
 await select.selectOption('16f2efafd3');await dialog.getByText('Historical selected-clip comparison',{exact:true}).click();await dialog.getByText('Historical automatic mean, mph · n=2',{exact:true}).waitFor();
 await dialog.getByRole('button',{name:'Refresh current speeds',exact:true}).click();await dialog.getByText('Current mean · 6 cyclist tracks with speeds',{exact:true}).waitFor();assert.ok(await dialog.isVisible());
 await p.keyboard.press('Escape');await dialog.waitFor({state:'hidden'});assert.deepEqual(errors,[]);console.log('Popup stays open across text drag/selection, video selection and current-speed refresh; live six-track 9.04mph result, historical n=2 and Escape passed; GET-only.');
}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
