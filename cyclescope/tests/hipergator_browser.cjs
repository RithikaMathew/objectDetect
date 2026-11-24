// Isolated API fixtures: no SSH, real submission or saved jobs are changed.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
(async()=>{
 execFileSync('ffmpeg',['-v','error','-y','-f','lavfi','-i','color=c=gray:s=160x120:r=30:d=2','-c:v','libx264','/tmp/cyclescope-gpu-ui.mp4']);
 const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 try{
  const page=await browser.newPage({viewport:{width:1200,height:900}}),errors=[];
  let uploadBody='',cancelled=false;
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/api/**',async route=>{
   const req=route.request(),path=new URL(req.url()).pathname;
   let body;
   if(path==='/api/config')body={processing_workers:2};
   else if(path==='/api/dashboard')body={rows:[],sessions:[],references:[]};
   else if(path==='/api/hipergator/status')body={connected:true,message:'Fixture: SSH and Slurm tools ready'};
   else if(path==='/api/jobs'&&req.method()==='POST'){uploadBody=req.postDataBuffer().toString();body={id:'gputest1234',status:'queued'};}
   else if(path==='/api/jobs')body=[];
   else if(path.endsWith('/cancel-remote')){cancelled=true;body={message:'Cancellation requested.'};}
   else body={id:'gputest1234',name:'GPU UI fixture',status:'processing',progress:0,processing_target:'hipergator',remote:{phase:'running',job_id:'99999'}};
   await route.fulfill({json:body});
  });
  await page.goto('http://localhost:5173/#analyze');
  await page.getByLabel('Processing location').selectOption('hipergator');
  await page.getByRole('button',{name:'Check GPU connection'}).click();
  await page.getByText('Fixture: SSH and Slurm tools ready',{exact:true}).waitFor();
  await page.getByLabel('Choose local videos').setInputFiles('/tmp/cyclescope-gpu-ui.mp4');
  await page.getByRole('button',{name:'Entire video',exact:true}).waitFor();
  await page.getByRole('button',{name:'Process 1 selected video',exact:true}).click();
  await page.getByRole('link',{name:'Open processing / review'}).waitFor();
  assert.match(uploadBody,/name="processing_target"\r\n\r\nhipergator/);
  await page.getByRole('link',{name:'Open processing / review'}).click();
  await page.getByText('Slurm job 99999',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Cancel GPU job'}).click();
  await page.getByText('Cancellation requested.',{exact:true}).waitFor();
  assert.equal(cancelled,true);assert.deepEqual(errors,[]);
  console.log('GPU UI passed: backend selection, connection check, upload target, Slurm status and cancellation; no JS errors.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
