const assert=require('node:assert/strict');
(async()=>{
 const {frameAtTime,timeAtFrame}=await import('../frontend/src/frameTiming.js');
 const times=[0,.04,.12,.13,.25];
 for(let f=0;f<times.length;f++)assert.equal(frameAtTime(timeAtFrame(f,30,times),30,times),f);
 assert.equal(frameAtTime(.119,30,times),1);assert.equal(frameAtTime(.12,30,times),2);
 assert.equal(frameAtTime(.12,30,null),3);assert.equal(frameAtTime(-1,30,times),0);
 assert.equal(timeAtFrame(-1,30,times),.001);
 console.log('Irregular PTS boundaries, frame round trips and legacy FPS fallback passed.');
})().catch(e=>{console.error(e);process.exit(1)});
