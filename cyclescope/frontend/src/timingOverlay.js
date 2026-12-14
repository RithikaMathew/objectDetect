export function drawTimingLines(ctx,lines,sx,sy,width,height,activeLine=null,lineOffset=0){
  const palette=['#ffb000','#12caca'];
  ctx.save();
  lines.forEach(([a,b],i)=>{
    const dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy);if(!length)return;
    const k=4*Math.max(width,height)/length;
    ctx.strokeStyle=palette[i];ctx.lineWidth=activeLine===i?4:2;ctx.setLineDash([9,6]);
    ctx.beginPath();ctx.moveTo((a[0]-k*dx)*sx,(a[1]-k*dy)*sy);ctx.lineTo((b[0]+k*dx)*sx,(b[1]+k*dy)*sy);ctx.stroke();
    ctx.setLineDash([]);ctx.lineWidth=activeLine===i?7:5;
    ctx.beginPath();ctx.moveTo(a[0]*sx,a[1]*sy);ctx.lineTo(b[0]*sx,b[1]*sy);ctx.stroke();
    const text=`LINE ${lineOffset+i+1} · ${i?'CYAN':'ORANGE'}`;ctx.font='bold 15px system-ui';ctx.textBaseline='top';
    const w=ctx.measureText(text).width+16,x=Math.max(2,Math.min(width*sx-w-2,a[0]*sx+10)),y=Math.max(2,Math.min(height*sy-30,a[1]*sy-30));
    ctx.fillStyle='#10222df2';ctx.fillRect(x,y,w,28);ctx.fillStyle=palette[i];ctx.fillText(text,x+8,y+4);
  });
  ctx.restore();
}

export function drawContact(ctx,point,sx,sy,label,color='#ff2424'){
  ctx.save();const x=point[0]*sx,y=point[1]*sy;ctx.setLineDash([]);
  ctx.beginPath();ctx.arc(x,y,7,0,Math.PI*2);ctx.fillStyle='white';ctx.fill();
  ctx.beginPath();ctx.arc(x,y,5,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
  ctx.font='bold 12px system-ui';ctx.textBaseline='top';const w=ctx.measureText(label).width+12;
  const tx=Math.max(2,Math.min(ctx.canvas.width-w-2,x+12)),ty=Math.max(2,Math.min(ctx.canvas.height-24,y-26));
  ctx.fillStyle='#10222df2';ctx.fillRect(tx,ty,w,23);ctx.fillStyle='white';ctx.fillText(label,tx+6,ty+3);ctx.restore();
}
