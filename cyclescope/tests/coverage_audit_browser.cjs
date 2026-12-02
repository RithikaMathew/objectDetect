// Real source-backed dashboard GETs only. Never write production annotations.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{const b=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
 const p=await b.newPage({viewport:{width:1550,height:1100}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/api/**',r=>r.request().method()==='GET'?r.continue():r.abort());
 await p.goto('http://localhost:5173');await p.getByText('Research data & downloads',{exact:true}).click();await p.getByRole('button',{name:'Coverage & hourly counts',exact:true}).click();
 await p.locator('.crosswalk-table tbody tr').first().waitFor({timeout:60000});assert.equal(await p.locator('.crosswalk-table tbody tr').count(),180);
 await p.getByLabel('Crosswalk association',{exact:true}).selectOption('unmatched');assert.equal(await p.locator('.crosswalk-table tbody tr').count(),26);
 await p.getByLabel('Crosswalk association',{exact:true}).selectOption('all');await p.getByLabel('Search crosswalk',{exact:true}).fill('Lakemont');assert.equal(await p.locator('.crosswalk-table tbody tr').count(),1);
 assert.ok((await p.locator('.crosswalk-table tbody').innerText()).includes('#96 Lakemont Ave.'));
 await p.getByText('All 96 GIS sites: coverage and missing linkage',{exact:true}).click();assert.equal(await p.locator('.gis-coverage-table tbody tr').count(),96);
 assert.equal(await p.locator('.lakemont-hourly tbody tr').count(),48);await p.getByLabel('Lakemont workbook day',{exact:true}).selectOption('2019-05-02');assert.equal(await p.locator('.lakemont-hourly tbody tr').count(),24);
 const totals=await p.locator('.lakemont-hourly tbody tr').evaluateAll(rows=>rows.reduce((s,r)=>[s[0]+Number(r.cells[1].textContent),s[1]+Number(r.cells[2].textContent)],[0,0]));assert.deepEqual(totals,[108,104]);
 const promise=p.waitForEvent('download');await p.getByRole('button',{name:'Download full crosswalk and count evidence',exact:true}).click();const download=await promise;const data=JSON.parse(fs.readFileSync(await download.path(),'utf8'));assert.equal(data.crosswalk.entries.length,180);assert.equal(data.lakemont.video_hours_listed,48);
 await p.getByText('Other sites: GIS versus count workbooks (26 candidate site groups)',{exact:true}).click();assert.equal(await p.locator('.count-reconciliation tbody tr').count(),26);
 await p.getByLabel('Search crosswalk',{exact:true}).scrollIntoViewIfNeeded();await p.screenshot({path:'/tmp/cyclescope-coverage-audit.png',fullPage:false});assert.deepEqual(errors,[]);
 console.log('180 entries, 96 sites, 26 unmatched entries, 48 Lakemont hours, day totals108/104, 26-site comparison and full download passed; GET-only.');
}finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1)});
