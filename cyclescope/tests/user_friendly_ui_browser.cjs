const{chromium}=require('playwright'),assert=require('node:assert/strict');
const videos=[
 {id:'day',name:'Maple Path · 2020-06-01 10:00',interval_start:'2020-06-01T10:00:00',counts:{cyclist:4},excel:{expected_cyclists:4,comparable:true,difference:0,reason:'Matched interval'},speeds:{mean_mph:12.3,speed_sample:3,without_speed:1,missing_reasons:{}},decisions:{},quality_reason:'Not available'},
 {id:'night',name:'Maple Path · 2020-06-01 20:00',interval_start:'2020-06-01T20:00:00',counts:{cyclist:2},excel:{expected_cyclists:2,comparable:true,difference:0,reason:'Matched interval'},speeds:{mean_mph:10.1,speed_sample:2,without_speed:0,missing_reasons:{}},decisions:{},quality_reason:'Not available'},
 {id:'unknown',name:'Maple Path · time unknown',interval_start:null,counts:{cyclist:1},excel:{expected_cyclists:null,comparable:false,difference:null,reason:'Study interval unavailable'},speeds:{mean_mph:null,speed_sample:0,without_speed:1,missing_reasons:{}},decisions:{},quality_reason:'Not available'}
];
const results=time=>{
 const rows=time==='day'?[videos[0]]:time==='night'?[videos[1]]:videos;
 return {location:'Maple Path',reviewed:3,filtered_reviewed:rows.length,ready:3,processing_or_failed:0,aggregate:{videos:rows.length,hours:rows.length*.25,cyclists:rows.reduce((n,r)=>n+r.counts.cyclist,0),excel_cyclists:rows.length===3?6:rows.reduce((n,r)=>n+r.excel.expected_cyclists,0),count_difference:0,mean_mph:11.4,speed_sample:rows.length,without_speed:1,coverage_warnings:[]},speed_references:[{location:'Maple',mean_mph:12,sample:10,facilities:['Path'],'scope':'Whole reference group','source':'fixture'}],videos:rows,scope:'Non-overlapping source-linked intervals.',quality_note:'Review agreement is not detector accuracy.'};
};
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
  const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  const dashboard={rows:[
   {id:'path',location:'Maple Path',collection:'Study',device:'Camera 1',years:['2020'],videos:2,hours:1,bicycles:6,facilities:{path:6},study_sites:['Maple'],references:[{location:'Maple',mean_mph:12,sample:10,facilities:['Path']}],speeds:[{camera:'Camera 1',automatic_mean_mph:11.8,manual_mean_mph:12.1}]},
   {id:'road',location:'Maple Road',collection:'Study',device:'Camera 2',years:['2021'],videos:1,hours:.5,bicycles:3,facilities:{road:3},study_sites:['Maple'],references:[{location:'Maple Road',mean_mph:14,sample:8,facilities:['Road']}],speeds:[]}
  ],mapped_sites:{named_sites:1,sites:[]},sessions:[],references:[],coverage_audit:{crosswalk:{entries:[]}}};
  await page.route('**/api/**',route=>{
   const url=new URL(route.request().url()),path=url.pathname;
   if(path==='/api/dashboard')return route.fulfill({json:dashboard});
   if(path==='/api/jobs')return route.fulfill({json:[]});
   if(path==='/api/location-review-results')return route.fulfill({json:results(url.searchParams.get('time_of_day'))});
   if(path==='/api/runtime-status')return route.fulfill({json:{website_active:true,public_sharing_active:false}});
   if(path==='/api/hipergator/status')return route.fulfill({json:{connected:true}});
   return route.fulfill({json:{}});
  });
  await page.goto('http://localhost:5173/#/');
  const rows=page.locator('.evidence-unified tbody tr');await page.getByRole('heading',{name:'Recordings and speed references'}).waitFor();assert.equal(await rows.count(),2);
    await page.getByLabel('Facility',{exact:true}).selectOption({label:'Path'});assert.equal(await rows.count(),1);assert.ok((await rows.first().innerText()).includes('Maple Path'));
  await page.getByLabel('Facility',{exact:true}).selectOption('all');await page.getByRole('link',{name:'Analyze',exact:true}).click();await page.getByRole('heading',{name:'Analyze videos'}).waitFor();assert.equal(await page.locator('.home-overview').count(),0);
  await page.getByRole('link',{name:'Video library',exact:true}).click();await page.getByRole('heading',{name:'Video library'}).waitFor();
  await page.getByRole('link',{name:'How it works',exact:true}).click();await page.getByText('mph = distance (ft) ÷ elapsed time (s) × 3600 ÷ 5280',{exact:true}).waitFor();
  await page.goto('http://localhost:5173/#/location-results/Maple%20Path');await page.getByRole('heading',{name:'Maple Path'}).waitFor();
  const videoRows=page.locator('.results-video-table tbody tr');assert.equal(await videoRows.count(),3);assert.equal(await page.getByRole('columnheader',{name:'Pedestrians'}).count(),0);
  await page.getByLabel('Time of day').selectOption('day');await page.getByText('2020-06-01 10:00:00',{exact:true}).waitFor();assert.equal(await videoRows.count(),1);
  await page.getByLabel('Time of day').selectOption('night');await page.getByText('2020-06-01 20:00:00',{exact:true}).waitFor();assert.equal(await videoRows.count(),1);
  await page.setViewportSize({width:390,height:844});await page.goto('http://localhost:5173/#/');assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);console.log('Separate pages, combined facility-filtered archive, speed-method guide, day/night result filtering, no pedestrian column, and mobile overflow passed.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});