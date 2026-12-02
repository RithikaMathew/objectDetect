// UI-only test: API writes intercepted; real annotations are never changed.
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));let saved;const requests=[];page.on('request',r=>requests.push(r.url()));
 await page.route('**/api/hipergator/status',r=>r.fulfill({json:{connected:false}}));
 await page.route('**/api/jobs/*/camera-setup',async r=>{const response=await r.fetch();const data=await response.json();if(saved)data.regions=saved.regions;await r.fulfill({json:data});});
 await page.route('**/api/jobs/*/camera-regions',async r=>{saved=r.request().postDataJSON();await r.fulfill({json:{regions:saved.regions}});});
 await page.goto('http://127.0.0.1:8765');await page.getByRole('region',{name:'Connection status'}).waitFor();await page.getByText('HiPerGator: ○ Reconnect needed',{exact:true}).waitFor();
 const folder=page.locator('details.video-folder').filter({has:page.locator('summary strong',{hasText:'Pleasant Hill Path'})});await folder.locator('summary').first().click();
 await folder.getByRole('link',{name:'Draw road segments',exact:true}).click();await page.getByRole('heading',{name:'Draw road segments',exact:true}).waitFor({timeout:30000});
 if(await page.locator('video').count())throw Error('Setup must use a still image');
 const chosen=await page.getByRole('combobox',{name:'Reference picture'}).inputValue();console.log('Daylight reference job:',chosen);
 if(await page.getByRole('textbox',{name:'Segment name',exact:true}).inputValue()!=='Path')throw Error('Expected Excel Path default for Pleasant Hill');
 if(await page.getByRole('combobox',{name:'Excel facility',exact:true}).inputValue()!=='Path')throw Error('Excel facility selector missing');
 const canvas=page.locator('canvas');await canvas.waitFor();const rect=await canvas.boundingBox();if(!rect||rect.width<10)throw Error('Missing drawing canvas');
 for(const [name,pts] of [['Sidewalk',[[.2,.2],[.4,.2],[.4,.4],[.3,.45]]],['Bike lane',[[.5,.5],[.7,.5],[.6,.7]]]]){
  await page.getByRole('textbox',{name:'Segment name',exact:true}).fill(name);
  for(const [x,y] of pts)await canvas.click({position:{x:rect.width*x,y:rect.height*y}});
  await page.getByRole('button',{name:/Finish polygon/}).click();
  await page.getByRole('button',{name:'Save road segments',exact:true}).waitFor({state:'visible'});
  await page.waitForFunction(()=>!Array.from(document.querySelectorAll('button')).find(b=>b.textContent==='Saving…'));
 }
 await page.getByRole('button',{name:'Save road segments',exact:true}).click();await page.getByText('✓ Road segments saved for this camera view and matching videos.',{exact:true}).waitFor();
 const added=saved.regions.slice(-2);if(added[0].points.length!==4||added[1].points.length!==3||added[0].color===added[1].color)throw Error('Polygon vertices/colors incorrect');
 await page.getByRole('combobox',{name:'Reference picture',exact:true}).selectOption({index:1});
 await page.getByRole('heading',{name:'Draw road segments',exact:true}).waitFor();
 await page.getByText('Bike lane · 3 points',{exact:false}).waitFor();
 console.log('Automatically saved polygons reappear on another reference picture.');
 await page.getByRole('link',{name:'← Video library',exact:true}).click();await folder.locator('summary').first().click();await folder.getByRole('link',{name:'Draw yellow lines',exact:true}).click();await page.getByRole('heading',{name:'Timing lines',exact:true}).waitFor({timeout:30000});
 if(await page.locator('video').count())throw Error('Timing setup must use a still image');
 if(requests.some(u=>/\/api\/jobs\/[^/]+\/video(?:\?|$)/.test(u)||u.includes('?compact=true')))throw Error('Full video/tracking payload requested');
 if(errors.length)throw Error(errors.join('\n'));console.log('Status panel, folder links, polygon vertices/colors and mocked save, timing editor passed.');await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
