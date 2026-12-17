const mean=values=>values.length?values.reduce((a,b)=>a+b,0)/values.length:null;

export function reviewStats(rows,methods){
  const paired=rows.filter(r=>Number.isFinite(r.speeds.manual));
  const crossings=rows.reduce((sum,r)=>sum+(r.manual_frames??0),0);
  const primary={},scatter={};
  for(const id of methods){
    const dots=paired.filter(r=>Number.isFinite(r.speeds[id])).map(r=>({
      video:r.video_id,track:r.track_id,manual:r.speeds.manual,predicted:r.speeds[id]
    }));
    scatter[id]=dots;
    const errors=dots.map(d=>Math.abs(d.manual-d.predicted));
    const correct=errors.filter(e=>e<=2).length;
    const frames=rows.flatMap(r=>r.frame_errors?.[id]??[]).filter(Number.isFinite);
    primary[id]={eligible:paired.length,predicted:dots.length,without_speed:paired.length-dots.length,
      within_tolerance:correct,metrics:{
        coverage:{value:paired.length?dots.length/paired.length:null},
        bias:{value:mean(dots.map(d=>d.predicted-d.manual))},
        mae:{value:mean(errors)},
        frame_mae:{value:mean(frames),predicted:frames.length,eligible:crossings},
        within_2_all:{value:paired.length?correct/paired.length:null}}};
  }
  return {reference_riders:paired.length,reference_crossings:crossings,primary,scatter};
}

export function distribution(rows){
  const sorted=rows.filter(r=>Number.isFinite(r.speeds.manual)).sort((a,b)=>a.speeds.manual-b.speeds.manual);
  const x=sorted.map(r=>r.speeds.manual);
  if(!x.length)return null;
  const quantile=p=>{
    const i=(x.length-1)*p, j=Math.floor(i);
    return x[j]+(i-j)*(x[Math.ceil(i)]-x[j]);
  };
  const q1=quantile(.25),q3=quantile(.75),margin=1.5*(q3-q1);
  const low=q1-margin,high=q3+margin,screen=x.length>=4&&margin>0;
  const width=Math.max(2,2*Math.ceil((x.at(-1)-x[0])/24));
  const start=Math.floor(x[0]/width)*width;
  const bins=Array.from({length:1+Math.floor((x.at(-1)-start)/width)},(_,i)=>({from:start+i*width,items:[]}));
  const items=sorted.map(r=>{
    const speed=r.speeds.manual;
    const item={r,speed,flag:screen&&speed<low?'Low':screen&&speed>high?'High':''};
    bins[Math.floor((speed-start)/width)].items.push(item);
    return item;
  });
  return {items,bins,width,low,high,screen,median:quantile(.5)};
}
