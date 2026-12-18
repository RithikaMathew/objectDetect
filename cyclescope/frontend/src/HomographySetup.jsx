import usePlaneDraft from './usePlaneDraft';
import {useState,useEffect,useRef} from 'react';
import CameraImage from './CameraImage';

export const surfaces=['Road','Sidewalk','Bike lane','Shared-use path'];
export const extents={inside:'Inside rectangle',edge_strip:'Extend lines to frame edges',full_frame:'Entire frame'};
const key=(site,w,h,surface)=>JSON.stringify(['cyclescope-folder-h-v1',site,w,h,surface]);
export function folderArea(site,w,h,surface){
 try{return JSON.parse(localStorage.getItem(key(site,w,h,surface)))}catch{return null}
}
const order=[0,1,3,2];
const empty=()=>({corners:[null,null,null,null],length:'',width:'',extent:'edge_strip'});
function valid(q){
 if(!q.every(Boolean))return false;
 const p=order.map(i=>q[i]);
 const cross=p.map(([x,y],i)=>{
   const [u,v]=p[(i+1)%4],[a,b]=p[(i+2)%4];
   return Math.hypot(u-x,v-y)<12?0:(u-x)*(b-v)-(v-y)*(a-u);
 });
 return (cross.every(c=>c>0)||cross.every(c=>c<0))&&Math.abs(cross[0]+cross[2])>=800;
}
// Inverse sampling map from the unit square to the measured image corners.
function squareMap([[x,y],[bx,by],[cx,cy],[dx,dy]]){
 const a=cx-dx,b=bx-dx,c=cy-dy,d=by-dy;
 const rx=x-cx+dx-bx,ry=y-cy+dy-by;
 const g=(rx*d-ry*b)/(a*d-b*c),h=(a*ry-c*rx)/(a*d-b*c);
 return (u,v)=>[(x+(cx-x+g*cx)*u+(bx-x+h*bx)*v)/(1+g*u+h*v),
   (y+(cy-y+g*cy)*u+(by-y+h*by)*v)/(1+g*u+h*v)];
}
function Rectified({src,area}){
 const canvas=useRef(null);
 useEffect(()=>{
  const image=new Image();
  image.onload=()=>{
   const source=document.createElement('canvas');
   source.width=image.width;source.height=image.height;
   const ctx=source.getContext('2d');
   ctx.drawImage(image,0,0);
   const pixels=ctx.getImageData(0,0,image.width,image.height).data;
   const dest=canvas.current,scale=Math.min(850/area.length,350/(area.width||area.length*0.45));
   dest.width=Math.max(2,Math.round(area.length*scale));dest.height=Math.max(2,Math.round((area.width||area.length*0.45)*scale));
   const output=dest.getContext('2d'),frame=output.createImageData(dest.width,dest.height);
   const map=squareMap(area.corners);
   for(let y=0;y<dest.height;y++)for(let x=0;x<dest.width;x++){
    const [a,b]=map(x/(dest.width-1),y/(dest.height-1));
    const sourceIndex=4*(Math.round(b)*image.width+Math.round(a));
    frame.data.set(pixels.subarray(sourceIndex,sourceIndex+4),4*(y*dest.width+x));
   }
   output.putImageData(frame,0,0);
  };
  image.src=src;
  return ()=>{image.onload=null};
 },[src,area]);
 return <figure style={{margin:'16px 0'}}><figcaption>Bird’s-eye view · {area.length} ft long · {area.width?area.width+' ft wide':'normalized width, aspect illustrative'} · reference rectangle</figcaption>
  <canvas aria-label="Rectified ground rectangle" style={{maxWidth:'100%',background:'#183341'}} ref={canvas}/></figure>
}
// Clip the image polygon against the inward side of each transverse line.
export function strip(q,w,h){
 let poly=[[0,0],[w,0],[w,h],[0,h]];
 for(const i of [0,2]){
  const [x,y]=q[i],[u,v]=q[i+1];
  const side=([a,b])=>(u-x)*(b-y)-(v-y)*(a-x);
  const sign=Math.sign(side(q[2-i]));
  poly=poly.flatMap((a,j)=>{
   const b=poly[(j+1)%poly.length],da=side(a)*sign,db=side(b)*sign;
   const out=da>=0?[a]:[];
   if((da>=0)!==(db>=0))out.push(a.map((z,k)=>z+(b[k]-z)*da/(da-db)));
   return out;
  });
 }
 return poly;
}
export default function HomographySetup({job,pair,points,distance,drawLines,placeLine,children}){
 const {width:w,height:h}=job.meta,src='/api/jobs/'+job.id+'/camera-still.jpg';
 const url='/api/jobs/'+job.id+'/ground-planes';
 const [surface,setSurface]=useState('Road'),[store,setStore]=useState(null);
 const [drafts,setDrafts]=useState({}),[modes,setModes]=useState({});
 const [overlay,show]=useState(true),[bird,preview]=useState(false);
 const [corner,setCorner]=useState(0),[message,say]=useState(''),[busy,setBusy]=useState(false);
 const id=pair+'/'+surface,approved=store?.areas[id];
 const teamDraft=usePlaneDraft(job.id,'camera/'+id,say);
 const backupKey='cyclescope-area:'+job.id+':'+id;
 let backup;
 try{backup=JSON.parse(sessionStorage.getItem(backupKey))}catch{}
 const measured=(modes[id]||approved?.mode)==='measured';
 const draft=drafts[id]||(approved?.mode==='measured'?approved:empty());
 const auto=points.slice();
 if(auto.length===4&&!valid(auto))[auto[2],auto[3]]=[auto[3],auto[2]];
 const area=measured?draft:{corners:auto,length:distance,width:null};
 const q=area.corners,ok=q.length===4&&valid(q);
 const matches=approved&&approved.mode===(measured?'measured':'automatic')&&
   approved.length===Number(area.length)&&approved.width===(measured?Number(area.width):null)&&
   JSON.stringify(approved.corners)===JSON.stringify(q);
 const ready=ok&&Number(area.length)>0&&(!measured||Number(area.width)>=.1);
 useEffect(()=>{
  let active=true;
  fetch(url).then(async r=>{
   if(!r.ok)throw Error();
   const result=await r.json();
   if(active)setStore({...result,version:r.headers.get('X-CycleScope-Version')});
  }).catch(()=>{if(active)say('Cannot load shared calibrations. Reload to retry.')});
  return ()=>{active=false};
 },[url,job]);
 useEffect(()=>{setCorner(0);say('')},[id]);
 function update(fields){
  setDrafts(old=>({...old,[id]:{...draft,...fields}}));say('Unsaved calibration');
  try{sessionStorage.setItem(backupKey,JSON.stringify({...draft,...fields}))}catch{say('Keep this tab open. Draft backup unavailable.')}
 }
 function place([x,y],i=corner){
  const next=q.slice();
  next[i]=[Math.max(0,Math.min(w-1,Math.round(x))),Math.max(0,Math.min(h-1,Math.round(y)))];
  update({corners:next});setCorner(order.find(k=>!next[k])??i);
 }
 function drag(p,scale){
  const i=q.findIndex(v=>v&&Math.hypot((p[0]-v[0])*scale[0],(p[1]-v[1])*scale[1])<12);
  if(i<0)return;
  setCorner(i);return point=>place(point,i);
 }
 async function save(){
  setBusy(true);
  try{
   const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json',...(store.version?{'X-CycleScope-Version':store.version}:{})},
    body:JSON.stringify({surface,pair,revision:store.revision,mode:measured?'measured':'automatic',corners:q,length:Number(area.length),width:measured?Number(area.width):null})});
   const result=await r.json();
   if(!r.ok)throw Error(typeof result.detail==='string'?result.detail:'Check dimensions and corners.');
   try{sessionStorage.removeItem(backupKey)}catch{}
   setStore({...result,version:r.headers.get('X-CycleScope-Version')});say('Approved and saved on the server.');
  }catch(e){say(e.message)}finally{setBusy(false)}
 }
 function render(ctx,f,sx,sy){
  ctx.save();
  if(overlay&&ready){
   ctx.beginPath();strip(q,w,h).forEach(([x,y])=>ctx.lineTo(x*sx,y*sy));ctx.closePath();
   ctx.fillStyle='#11b8cf55';ctx.fill();ctx.strokeStyle='#36e4ff';ctx.lineWidth=2;ctx.stroke();
   ctx.beginPath();order.forEach(i=>ctx.lineTo(q[i][0]*sx,q[i][1]*sy));ctx.closePath();
   ctx.fillStyle='#13e6df44';ctx.fill();ctx.setLineDash([7,4]);ctx.stroke();
  }
  ctx.restore();
  if(!measured)return drawLines(ctx,f,sx,sy);
  q.forEach((p,i)=>{
   if(!p)return;
   const x=p[0]*sx,y=p[1]*sy;
   ctx.fillStyle=i===corner?'#ffbd49':'#40edff';ctx.beginPath();ctx.arc(x,y,6,0,Math.PI*2);ctx.fill();
   ctx.font='bold 17px system-ui';ctx.strokeStyle='#112331';ctx.strokeText('ABCD'[i],x+7,y);ctx.fillText('ABCD'[i],x+7,y);
  });
 }
 return <div className="split">
  <div><CameraImage src={src} render={render} onPoint={measured?place:placeLine} placing onDragStart={measured?drag:undefined}/>
   {bird&&ready&&<Rectified src={src} area={area}/>}</div>
  <aside className="panel timing-setup">
   <h2>Homography</h2>
   <label className="field">Calibration<select aria-label="Calibration" value={measured?'measured':'automatic'} onChange={e=>{setModes({...modes,[id]:e.target.value});say('')}}>
    <option value="automatic">Yellow lines · normalized width</option>
    <option value="measured">Independent · measured length and width</option>
   </select></label>
   <label className="field">Surface<select aria-label="Surface" value={surface} onChange={e=>setSurface(e.target.value)}>{surfaces.map(s=><option key={s}>{s}</option>)}</select></label>
   <div className="btns"><label><input type="checkbox" checked={overlay} onChange={e=>show(e.target.checked)}/> Show coverage</label>
   <label><input type="checkbox" checked={bird} onChange={e=>preview(e.target.checked)}/> Bird’s-eye view</label></div>
   <p className="hint">Cyan extends to the frame edges between the two boundaries. Use only the same flat surface.</p>
   {measured?<><p>Click A → B across the path, then D → C across the other end. Drag to adjust. Yellow lines stay unchanged.</p>
   <div className="btns">{order.map(i=><button key={i} className={corner===i?'btn primary':'btn'} onClick={()=>setCorner(i)}>{'ABCD'[i]}{q[i]?' ✓':''}</button>)}
   <button className="link" onClick={()=>{update(empty());setCorner(0)}}>Clear points</button></div>
   {['length','width'].map(k=><label className="field" key={k}>{k==='length'?'Length AC (ft)':'Width AB (ft)'}<input type="number" step="any" min=".1" max="10000" value={area[k]} onChange={e=>update({[k]:e.target.value})}/></label>)}</>
   :<p>{ready?'Longitudinal scale only. Width is one normalized unit.':'Mark two lines and enter their distance, or select Independent above.'}</p>}
   {q.length===4&&q.every(Boolean)&&!ok&&<p role="alert">Check the four endpoints form a convex rectangle in perspective.</p>}
   {approved&&<small>{matches?'Approved on server':'Current preview differs from server approval'} · {approved.mode} · reference {approved.reference} · pair {pair+1}</small>}
   {measured&&<div className="btns">
    <button className="btn" disabled={!teamDraft.loaded} onClick={()=>teamDraft.save(draft)}>Save server draft</button>
    {backup&&!drafts[id]&&<button className="btn" onClick={()=>update(backup)}>Restore tab draft</button>}
    {teamDraft.draft&&<button className="btn" onClick={()=>update(teamDraft.draft)}>Load server draft</button>}
   </div>}
   <button className="btn primary" disabled={!ready||busy||!store||matches} onClick={save}>Approve calibration</button>
   <p role="status">{message}</p>
   {!measured&&children}
  </aside>
 </div>
}
