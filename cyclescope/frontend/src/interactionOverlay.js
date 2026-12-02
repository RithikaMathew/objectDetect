// Observed bottom-contact proxies only. Never bridge missing or reconstructed rows.
export function observedTrail(track,frame,fps,times){
 const rows=track.source==='manual'?Object.entries(track.keys||{}).map(([f,b])=>({frame:Number(f)+1,foot_x:(b[0]+b[2])/2,foot_y:b[3],point_source:'manual_keyframe'})):track.observations||[];
 return rows.filter(r=>Number(r.frame)-1<=frame&&(times?.[frame]!=null&&times?.[Number(r.frame)-1]!=null?times[frame]-times[Number(r.frame)-1]<=3:Number(r.frame)-1>=frame-Math.ceil(fps*3))&&!['1','true','yes'].includes(String(r.coasted||'').toLowerCase())&&!['predicted','interpolated'].some(k=>['1','true','yes'].includes(String(r[k]||'').toLowerCase()))).map(r=>({frame:Number(r.frame)-1,x:Number(r.foot_x),y:Number(r.foot_y),manual:r.point_source==='manual_keyframe',t:times?.[Number(r.frame)-1]??(Number(r.frame)-1)/fps})).filter(r=>[r.frame,r.x,r.y].every(Number.isFinite)).sort((a,b)=>a.frame-b.frame);
}
export function drawObservedTrail(ctx,rows,color,sx,sy){
 ctx.save();ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=2;
 let previous=null;
 for(const r of rows){if(previous&&r.frame===previous.frame+1&&r.t-previous.t<=.20){ctx.beginPath();ctx.moveTo(previous.x*sx,previous.y*sy);ctx.lineTo(r.x*sx,r.y*sy);ctx.stroke();}ctx.beginPath();ctx.arc(r.x*sx,r.y*sy,r.manual?4:2,0,2*Math.PI);ctx.fill();previous=r;}
 ctx.restore();
}
