const assert=require('node:assert/strict');
(async()=>{const {observedTrail,drawObservedTrail}=await import('../frontend/src/interactionOverlay.js');
const track={source:'repository',observations:[{frame:1,foot_x:1,foot_y:2},{frame:2,foot_x:2,foot_y:3,coasted:'1'},{frame:3,foot_x:3,foot_y:4},{frame:4,foot_x:4,foot_y:5,predicted:true},{frame:5,foot_x:5,foot_y:6,interpolated:'true'}]};
const points=observedTrail(track,4,30,[0,.03,.06,.1,.13]);assert.deepEqual(points.map(r=>r.frame),[0,2]);
let lines=0,dots=0;const ctx={save(){},restore(){},beginPath(){},moveTo(){},lineTo(){lines++},stroke(){},arc(){dots++},fill(){}};drawObservedTrail(ctx,points,'red',1,1);assert.equal(lines,0);assert.equal(dots,2);
const manual=observedTrail({source:'manual',keys:{'2':[0,0,10,20]}},3,30);assert.equal(manual[0].manual,true);assert.equal(manual[0].x,5);
assert.equal(observedTrail(track,4,30,[0,.03,.06,.1,5]).length,0);
console.log('Observed-only trails, missing-frame gaps, actual timestamps and manual contact proxies passed.');})().catch(e=>{console.error(e);process.exit(1)});
