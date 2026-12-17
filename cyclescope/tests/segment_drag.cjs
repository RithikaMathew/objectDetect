const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
 const p=await browser.newPage(),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/api/**',route=>{
   if(route.request().method()!=='GET'){errors.push(route.request().method());return route.abort()}
   return route.continue();
 });
 await p.goto('http://localhost:5173/#/location-setup/segments/West%20Orange%20Path');
 await p.getByLabel('Reference picture').selectOption('0366a8a1e5');
 await p.getByText('View AI suggestions separately',{exact:true}).waitFor();
 const surface=p.getByLabel('Camera drawing surface');
 const drag=async(x,y,dx,dy)=>{
   await surface.scrollIntoViewIfNeeded();
   const box=await surface.boundingBox();
   const a=box.x+x*box.width/720,b=box.y+y*box.height/480;
   await p.mouse.move(a,b);await p.mouse.down();
   await p.mouse.move(a+dx*box.width/720,b+dy*box.height/480,{steps:5});await p.mouse.up();
   await p.waitForTimeout(100);
   return p.evaluate(()=>JSON.parse(localStorage.getItem('cyclescope-road-segments:West Orange Path:720x480')).items[0].points);
 };
 const setup=await (await p.request.get('http://localhost:5173/api/jobs/0366a8a1e5/camera-setup')).json();
 const original=setup.regions[0].points;
 const moved=await drag(350,350,0,-15);
 assert.equal(original.length,moved.length);
 moved.forEach(([x,y],i)=>{assert(Math.abs(x-original[i][0])<1);assert(Math.abs(y-original[i][1]+15)<1)});
 const corner=await drag(...moved[5],12,-10);
 assert.deepEqual(corner.slice(0,5),moved.slice(0,5));
 assert.deepEqual(corner.slice(6),moved.slice(6));
 assert(Math.abs(corner[5][0]-moved[5][0]-12)<1);
 await p.getByText('Undo',{exact:true}).click();
 const res=p.waitForResponse(r=>r.url().endsWith('0366a8a1e5/facility-drafts'));
 await p.getByText('View AI suggestions separately',{exact:true}).click();
 const shape=(await (await res).json()).regions[0];
 await p.locator('.road-pick').first().click();
 const i=shape.points.findIndex(([x,y])=>x>10&&x<700&&y>10&&y<450);
 assert(i>=0);
 await drag(...shape.points[i],8,9);
 await p.getByText('Add to my segments').click();
 const edited=await p.evaluate(()=>JSON.parse(localStorage.getItem('cyclescope-road-segments:West Orange Path:720x480')).items.at(-1).points);
 assert.equal(edited.length,shape.points.length);
 assert.equal(edited.filter((q,k)=>q[0]!==shape.points[k][0]).length,1);
 assert.deepEqual(errors,[]);
 console.log('Saved area translation, single corner, proposal drag and cancel passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
