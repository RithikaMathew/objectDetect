
import {useEffect,useState} from 'react';
import {api} from './api';
import CameraImage from './CameraImage';
import {daylightCameras,cameraHour} from './daylightCamera';
import TimingSetup from './TimingSetup';
const color=i=>`hsl(${i*137.508%360} 75% 48%)`;
export default function FolderSetup({location,tool}){
 if(tool==='homography')tool='lines';
 const [listed,setListed]=useState(false);
 const [jobs,setJobs]=useState([]),[id,setId]=useState(''),[job,setJob]=useState(null),[err,setErr]=useState(''),[notice,setNotice]=useState(''),[saving,setSaving]=useState(false);
 useEffect(()=>{api.list().then(rows=>{const ready=daylightCameras(rows.filter(j=>j.location===location&&j.status==='ready'&&!j.research_label_only));setListed(true);setJobs(ready);setId(ready[0]?.id||'');}).catch(e=>setErr(e.message));},[location]);
 useEffect(()=>{if(!id)return;let active=true;setJob(null);setNotice('');api.cameraSetup(id).then(j=>{if(active)setJob(j);}).catch(e=>{if(active)setErr(e.message);});return()=>{active=false;};},[id]);
 return <section><a className="btn quiet" href="#library">← Video library</a><h1>{location} · {tool==='lines'?'Draw Yellow Lines & Homography':'Road segments'}</h1><label className="field">Reference picture<select aria-label="Reference picture" disabled={saving} value={id} onChange={e=>setId(e.target.value)}>{jobs.map(j=><option key={j.id} value={j.id}>{j.name}</option>)}</select></label>{tool==='lines'&&<><p className="muted">A single cached picture is loaded, preferably from a recording near 1 PM. Road segments are shared across this location’s reference pictures at the same image size. Check the view has not moved or zoomed; other camera views need their own markings.</p>{id&&<p className="muted">{cameraHour(jobs.find(j=>j.id===id)||{})==null?'Capture time is unknown; choose a visibly clear daylight picture.':cameraHour(jobs.find(j=>j.id===id)||{})<8||cameraHour(jobs.find(j=>j.id===id)||{})>=18?'No preferred daytime recording is selected. Choose another picture if this view is dark.':'Chosen by recorded clock time; check the picture is clear.'}</p>}</>}{err&&<p role="alert">{err}</p>}{notice&&<p role="status">{notice}</p>}{listed&&!jobs.length?<p>No ready reference pictures in this folder yet.</p>:!job||job.id!==id?<p>Loading camera setup…</p>:tool==='lines'?<TimingSetup stillSrc={`/api/jobs/${id}/camera-still.jpg`} key={id} job={job} setJob={setJob} done={()=>setNotice('✓ Timing lines saved for this camera view.')}/>:<Segments key={id} job={job} location={location} onBusy={setSaving} /> }</section>;
}

const facilityTypes=['Travel lane','Bike lane','Sidewalk','Shared-use path','Grass','Terrain','Vegetation','Median','Shoulder','Crosswalk','Other'];
const facilityKey=value=>{
 const key=(value||'').trim().toLowerCase().replace(/\s+\d+$/,'');
 return ['path','trail','shared-use path'].includes(key)?'path':key;
};
const paint=(r,i)=>({...r,color:r.color||color(i)});
function initialWorkspace(key,job){
 let old;
 try{old=JSON.parse(localStorage.getItem(key));}catch{}
 const baseProfile=job.region_profile?.id||null;
 if(old?.version===2){
   if(old.baseProfile!==baseProfile&&job.regions?.length){
     const backup=key+':recovery:'+Date.now();
     try{localStorage.setItem(backup,JSON.stringify(old))}catch{return {...old,collision:true}}
     if(!confirm('The shared road segments changed. Load your earlier drawing for comparison? Cancel opens the latest shared version. A recovery copy is kept in this browser.'))old=null;
     else return {...old,collision:true};
   }else return old;
 }
 const items=(old?.regions??job.regions??[]).map(paint);
 const auto=!job.regions?.length&&(!old||old.group||old.edit?.proposal&&!items.length);
 const pending=auto?(old?.suggestions||[]).filter(r=>r.name!==old?.edit?.proposal):[];
 const workspace={version:2,baseProfile,items,auto:!!auto,dirty:!!old,draw:null};
 if(old?.draft?.length){
   const i=old.edit?.index??-1;
   const shape={name:old.name||'New segment',points:old.draft,type:old.edit?.type||old.name||'Other',color:items[i]?.color||color(items.length)};
   if(i>=0&&items[i])items[i]=shape;
   else if(old.edit&&shape.points.length>=3)items.push(shape);
   else workspace.draw=shape;
 }
 workspace.items=items.concat(pending);
 workspace.generate=!!auto&&!old?.suggestions?.length&&!workspace.draw;
 workspace.skip=old?.edit?.proposal;
 return workspace;
}
function Segments({job,location,onBusy}){
 const key=`cyclescope-road-segments:${location}:${job.meta.width}x${job.meta.height}`;
 const [work,setWork]=useState(()=>initialWorkspace(key,job));
 const [ai,setAi]=useState(null),[preview,setPreview]=useState(false);
 const [selected,select]=useState(-1),[vertex,setVertex]=useState(null);
 const [adding,setAdding]=useState(false),[solo,setSolo]=useState(false);
 const [mainHistory,setMainHistory]=useState([]),[aiHistory,setAiHistory]=useState([]);
 const [history,setHistory]=preview?[aiHistory,setAiHistory]:[mainHistory,setMainHistory];
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState(''),[loading,setLoading]=useState(false);
 const [retry,setRetry]=useState(0);
 const {draw,dirty}=work;
 const items=preview?ai||[]:work.items;
 const active=items[selected];
 const excel=job.workbook_facilities||[];
 const match=r=>excel.find(f=>facilityKey(f)===facilityKey(r.type||r.name));
 const missing=excel.filter(f=>!items.some(r=>match(r)===f));
 const rank=r=>excel.indexOf(match(r))<0?excel.length:excel.indexOf(match(r));
 // Sort list entries only. Shape indices and saved names stay stable while editing.
 const ordered=items.map((r,i)=>({r,i})).sort((a,b)=>rank(a.r)-rank(b.r));
 const preferred=excel.map(f=>facilityTypes.find(t=>facilityKey(t)===facilityKey(f))||f);
 const types=[...new Set([...preferred,...facilityTypes,active?.type,draw?.type].filter(Boolean))];
 const visible=solo&&active?[active]:items;
 useEffect(()=>{
   try{if(work.dirty)localStorage.setItem(key,JSON.stringify(work));else localStorage.removeItem(key);}
   catch{setError('Browser draft storage unavailable. Save before leaving.');}
 },[work,key]);
 useEffect(()=>{onBusy(busy);return()=>onBusy(false)},[busy,onBusy]);
 useEffect(()=>{
   if(!work.generate&&(!preview||ai!==null))return;
   const controller=new AbortController();
   setLoading(true);setError('');
   fetch('/api/jobs/'+job.id+'/facility-drafts',{signal:controller.signal})
     .then(async r=>{const data=await r.json();if(!r.ok)throw Error(data.detail||'Could not load suggestions');return data.regions;})
     .then(rows=>{
       if(controller.signal.aborted)return;
       const found=rows.map(paint);
       if(work.generate)setWork(w=>({...w,generate:false,items:[...w.items,...found.filter(r=>r.name!==w.skip)]}));
       else setAi(found);
     }).catch(e=>{if(!controller.signal.aborted)setError(e.message)})
     .finally(()=>{if(!controller.signal.aborted)setLoading(false)});
   return ()=>controller.abort();
 },[job.id,work.generate,preview,retry]);
 function choose(i){
   select(i);setVertex(null);setAdding(false);
   if(i<0)setSolo(false);
 }
 function switchView(value){
   choose(-1);setPreview(value);setAiHistory([]);setLoading(false);setError('');
 }
 function change(next,record=true){
   if(record)setHistory(h=>[...h.slice(-39),{work,ai,selected}]);
   if(preview)setAi(next.items);
   else setWork({...work,...next,dirty:true,generate:false});
   setError('');
 }
 function undo(){
   const last=history.at(-1);
   if(!last)return;
   setWork(last.work);setAi(last.ai);choose(last.selected);setHistory(h=>h.slice(0,-1));
 }
 function update(index,patch,record=true){
   change({items:items.map((r,i)=>i===index?{...r,...patch}:r)},record);
 }
 function remove(i){
   change({items:items.filter((_,j)=>j!==i)});choose(-1);
 }
 function importSelected(){
   const base=active.name.replace(/ \d+$/,'');
   let name=active.name,n=1;
   while(work.items.some(r=>r.name===name))name=base+' '+(++n);
   setWork({...work,dirty:true,items:[...work.items,{...active,name,color:color(work.items.length)}]});
   setAi(items.filter((_,i)=>i!==selected));
   switchView(false);setMainHistory(h=>[...h,{work,ai,selected:-1}]);choose(work.items.length);
 }
 function addSegment(){
   choose(-1);
   const type=preferred[excel.indexOf(missing[0])]||preferred[0]||'Travel lane';
   change({draw:{type,name:'',points:[],color:color(items.length)}});
 }
 function finish(){
   const shape={...draw,name:draw.name.trim()||draw.type};
   change({items:items.concat(shape),draw:null});choose(items.length);
 }
 function changePoint(p){
   if(busy||loading)return;
   if(draw){change({draw:{...draw,points:[...draw.points,p]}});return;}
   if(!active||!adding){choose(-1);return;}
   const draft=active.points;
     // Insert on the nearest edge so the closing edge stays in order.
     let after=0,best=Infinity;
     draft.forEach(([x,y],i)=>{
       const [u,v]=draft[(i+1)%draft.length],dx=u-x,dy=v-y;
       const t=Math.max(0,Math.min(1,((p[0]-x)*dx+(p[1]-y)*dy)/(dx*dx+dy*dy||1)));
       const distance=Math.hypot(x+t*dx-p[0],y+t*dy-p[1]);
       if(distance<best){best=distance;after=i+1;}
     });
   update(selected,{points:[...draft.slice(0,after),p,...draft.slice(after)]});
   setAdding(false);setVertex(after);
 }
 function startDrag(start,scale,pointer){
   if(busy||loading||draw||adding)return;
   const shapes=active?[...visible.filter(r=>r!==active),active]:visible;
   let hit=null,corner=null,best=pointer==='touch'?18:10;
   const ctx=document.createElement('canvas').getContext('2d');
   for(const shape of shapes){
     const path=new Path2D();
     shape.points.forEach(([x,y],i)=>{
       if(i)path.lineTo(x,y);else path.moveTo(x,y);
       const distance=Math.hypot((x-start[0])*scale[0],(y-start[1])*scale[1]);
       if(distance<=best){best=distance;hit=shape;corner=i;}
     });
     if(corner===null&&ctx.isPointInPath(path,...start))hit=shape;
   }
   if(!hit)return;
   const index=items.indexOf(hit);
   choose(index);let first=true;
   setVertex(corner);
   const limits=[job.meta.width,job.meta.height];
   const moving=corner===null?hit.points:[hit.points[corner]];
   const bounds=limits.map((max,k)=>[-Math.min(...moving.map(p=>p[k])),max-Math.max(...moving.map(p=>p[k]))]);
   return point=>{
     const delta=point.map((v,k)=>Math.min(bounds[k][1],Math.max(bounds[k][0],v-start[k])));
     const points=hit.points.map((p,i)=>corner===null||i===corner?[p[0]+delta[0],p[1]+delta[1]]:p);
     update(index,{points},first);first=false;
   };
 }
 const render=(ctx,f,sx,sy)=>{
   const labels=[];
   function draw(r){
     if(!r.points.length)return;
     ctx.save();ctx.beginPath();
     r.points.forEach(([x,y],i)=>i?ctx.lineTo(x*sx,y*sy):ctx.moveTo(x*sx,y*sy));
     if(r.points.length>=3)ctx.closePath();
     ctx.strokeStyle=r.color;ctx.fillStyle=r.color;ctx.lineWidth=r===active?4:2;
     ctx.globalAlpha=r===active ? 0.28 : 0.13;ctx.fill();ctx.globalAlpha=1;

     ctx.stroke();
     if(r===active||r===work.draw)r.points.forEach(([x,y],i)=>{
       ctx.beginPath();ctx.arc(x*sx,y*sy,r===active&&vertex===i?7:4,0,Math.PI*2);
       ctx.fill();ctx.setLineDash([]);ctx.strokeStyle='white';ctx.lineWidth=1;ctx.stroke();
     });
     const center=r.points.reduce(([x,y],[u,v])=>[x+u*sx/r.points.length,y+v*sy/r.points.length],[0,0]);
     labels.push([r,...center]);ctx.restore();
   }
   visible.filter(r=>r!==active).forEach(r=>draw(r,false));
   if(active)draw(active);
   if(work.draw)draw(work.draw);
   ctx.font='bold 13px system-ui';
   const placed=[];
   for(const [r,cx,cy] of labels){
     if(!r.name)continue;
     const w=ctx.measureText(r.name).width+16;
     const x=Math.max(0,Math.min(ctx.canvas.width-w,cx-w/2));
     let y=Math.max(0,Math.min(ctx.canvas.height-21,cy-10));
     for(let i=0;i<placed.length;i++){
       if(!placed.some(([u,v,b])=>x<u+b&&x+w>u&&Math.abs(y-v)<21))break;
       y=y+42>ctx.canvas.height?0:y+21;
     }
     placed.push([x,y,w]);ctx.fillStyle='#111b';ctx.fillRect(x,y,w,20);
     ctx.fillStyle=r.color;ctx.fillRect(x,y,4,20);ctx.fillStyle='white';ctx.fillText(r.name,x+9,y+15);
   }
 };
 async function save(){
   setBusy(true);setError('');
   try{
     if(work.collision&&!confirm('Saving this recovered drawing will replace the latest shared polygons. Have you compared both versions?'))return;
     const result=await api.saveCameraRegions(job.id,work.items);
     setWork({...work,dirty:false,auto:false,collision:false,baseProfile:result.profile?.id||null});setHistory([]);setAi(null);
   }catch(e){setError(e.message)}finally{setBusy(false)}
 }
 const current=draw||active;
 const patch=fields=>draw?change({draw:{...draw,...fields}}):update(selected,fields);
 const locked=busy||loading;
 return <div className="split road-workspace">
   <div className="road-photo">
     <CameraImage src={`/api/jobs/${job.id}/camera-still.jpg`} render={render} onPoint={changePoint} onDragStart={startDrag} placing={!!draw||adding}/>
     <div className="road-tools">
       <span>{draw?'Click around the boundary. Use at least 3 corners.':adding?'Click near an edge to insert a corner.':'Drag a corner to reshape. Drag inside to move.'}</span>
       {!draw&&<button className="btn" disabled={locked||!history.length} onClick={undo}>Undo</button>}
     </div>
   </div>
   <aside className="panel road-panel">
    <div className="road-tools"><h2>{preview||work.auto?'AI suggestions':'Segments'} · {items.length}</h2>
     {preview?<button className="btn" onClick={()=>switchView(false)}>Back to my segments</button>:
       !draw&&<button className="btn" disabled={locked} onClick={addSegment}>+ Add segment</button>}
    </div>
    {!preview&&!draw&&<>
      <div className="road-save">
       <small role="status">{work.auto?'Review all areas first.':dirty?'Unsaved changes.':'Saved segments.'} Applies to matching videos.</small>
       <button className="btn primary" disabled={locked||(!dirty&&!work.auto)||items.some(r=>!r.name.trim())||(!items.length&&work.auto)}
         onClick={save}>{busy?'Saving…':'Save '+items.length+(items.length===1?' segment':' segments')}</button>
      </div>
    </>}
    {loading&&<p role="status">Finding segments…</p>}
    {error&&<p role="alert">{error} {(preview||work.generate)&&<button className="link" onClick={()=>setRetry(n=>n+1)}>Retry</button>}</p>}
    {preview&&<p>Separate preview. Choose one segment to add to your drawings.</p>}
    {!loading&&!draw&&missing.length>0&&<p className="hint">Excel lists {missing.join(', ')}. No matching segment yet.{!preview&&' Use Add segment to draw it.'}</p>}
    {!draw&&<div className="road-list">
     {ordered.map(({r,i})=><div className="road-row" key={i} data-selected={i===selected}>
       <button className="road-pick" disabled={locked} aria-pressed={i===selected} onClick={()=>choose(i===selected?-1:i)}>
        <span style={{background:r.color}}/>{r.name||r.type}{match(r)&&<small className="road-excel" title="Workbook facility type. Check the boundary on the image.">(Excel · {match(r)})</small>}</button>
       <button className="road-delete" disabled={locked} aria-label={'Delete '+r.name} onClick={()=>remove(i)}>Delete</button>
     </div>)}
    </div>}
    {!items.length&&!loading&&!draw&&<p>No segments in this view.</p>}
    {current&&<fieldset disabled={locked} className="road-detail">
      <legend>{draw?'New segment':'Edit segment'}</legend>
      <label>Facility type<select value={current.type} onChange={e=>patch({type:e.target.value,name:e.target.value})}>{types.map(t=><option key={t} value={t}>{t}{preferred.includes(t)?' (Excel · '+excel[preferred.indexOf(t)]+')':''}</option>)}</select></label>
      <label>Name<input aria-label="Segment name" value={current.name} placeholder={current.type} onChange={e=>patch({name:e.target.value})}/></label>
      {draw?<div className="btns">
        <button className="btn" disabled={!draw.points.length} onClick={()=>patch({points:draw.points.slice(0,-1)})}>Undo last point</button>
        <button className="btn primary" disabled={draw.points.length<3} onClick={finish}>Finish segment ({draw.points.length})</button>
        <button className="link" onClick={()=>change({draw:null})}>Cancel drawing</button>
      </div>:<>
       <div className="btns">
        <button className="link" onClick={()=>setSolo(!solo)}>{solo?'Show all':'Show only this'}</button>
        <button className="link" onClick={()=>setAdding(!adding)}>{adding?'Cancel adding corner':'Add corner'}</button>
        {vertex!=null&&<button className="link" disabled={active.points.length<=3} onClick={()=>{patch({points:active.points.filter((_,i)=>i!==vertex)});setVertex(null)}}>Remove corner</button>}
       </div>
       {preview&&<button className="btn primary" onClick={importSelected}>Add to my segments</button>}
      </>}
    </fieldset>}
    {!preview&&!draw&&<>
      {!work.auto&&<button className="link" disabled={locked} onClick={()=>switchView(true)}>View AI suggestions separately</button>}
    </>}
   </aside>
 </div>;
}
