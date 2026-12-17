import {useState,useEffect,useRef} from 'react';
import Stage from './Stage';
import {api} from './api';
import {drawTimingLines} from './timingOverlay';
import cases from '../../../experiments/trajectory_review/unresolved.json';

const colors={detector:'#42efac',manual:'#ffabfa',inferred:'#bfaaff',stalled:'#ff805e'};
const key=r=>r.video+'-'+r.track;
const editor=(r,id)=> <a className="btn" key={id} target="_blank" rel="noreferrer"
  href={'#/job/'+r.video+'?rider='+id}>Open cyclist #{id} ↗</a>;

const names={anchors:'Current anchors',backward:'Backward flow',forward:'Forward flow',flow:'Bidirectional flow',sam:'SAM 2 + anchors',detector:'Re-detection + anchors',combined:'Combined evidence',wheel:'Leading wheel trial'};
function Player({r:original}){
 const [live,setLive]=useState(null),[busy,setBusy]=useState(true),[error,setError]=useState('');
 const [path,setPath]=useState('auto');
 const request=useRef(null);
 async function load(force=false){
   request.current?.abort();
   const controller=new AbortController(); request.current=controller;
   setBusy(true);setError('');
   try{
     const res=await fetch('/api/jobs/'+original.video+'/interval-recovery/'+original.track+'?recalculate='+force,{signal:controller.signal,cache:'no-store'});
     const result=await res.json();
     if(!res.ok)throw Error(result.detail||'Could not load trajectory');
     if(!controller.signal.aborted)setLive(result);
   }catch(e){if(!controller.signal.aborted){setLive(null);setError(e.message)}}
   finally{if(!controller.signal.aborted)setBusy(false)}
 }
 useEffect(()=>{
   const refresh=()=>load();
   refresh();window.addEventListener('focus',refresh);
   return ()=>{window.removeEventListener('focus',refresh);request.current?.abort()};
 },[original.video,original.track]);
 const method=path==='auto'?live?.selected:path;
 const fit=live?.results[method];
 const contacts=live?.contacts||original.contacts;
 const preview=live&&path!=='study';
 const r=preview?{...original,contacts,mid:Math.floor((contacts[0]+contacts[1])/2),lines:live.lines,
    begin:fit?.start??original.begin,last:fit?.end??original.last,
    compare:original.active?{}:live.paths,
    boxes:Object.fromEntries(Object.entries(live.paths[method]||{}).map(([f,b])=>[f,[original.active?(live.labels[f]||'inferred'):'inferred',...b]]))}:original;
 const [frame,setFrame]=useState(null),[seek,jump]=useState({frame:r.mid});
 const [overlay,show]=useState(true);
 const [compare,setCompare]=useState(true);
 const first=Math.min(...r.contacts),last=Math.max(...r.contacts);
 const marks=[['First crossing',first],['Midpoint',r.mid],['Second crossing',last],['Fit start',r.begin],['Fit end',r.last]];
 function render(ctx,f,sx,sy){
   if(!overlay)return;
   drawTimingLines(ctx,r.lines,sx,sy,720,480);
   function draw([l,t,x,y],color,name,dashed){
     ctx.save();ctx.strokeStyle=color;ctx.lineWidth=3;
     if(dashed)ctx.setLineDash([6,4]);
     ctx.strokeRect(l*sx,t*sy,(x-l)*sx,(y-t)*sy);
     ctx.fillStyle=color;ctx.fillRect((l+x)*sx/2-3,y*sy-3,6,6);
     ctx.font='bold 15px system-ui';ctx.fillStyle='#10222d';ctx.fillRect(l*sx,t*sy-21,ctx.measureText(name).width+10,21);
     ctx.fillStyle=color;ctx.fillText(name,l*sx+5,t*sy-5);ctx.restore();
   }
   if(compare)Object.entries(r.compare).forEach(([id,boxes])=>{
     if(boxes[f]&&(!preview||id!==method))draw(boxes[f],id==='4565'?'#fff':'#70e5ff','#'+id,true);
   });
   if(r.boxes[f]){
     const [kind,...box]=r.boxes[f];
     draw(box,colors[kind],'#'+r.track+' · '+kind,kind==='inferred');
   }
 }
 return <section className="results-block" aria-label="Cyclist video inspection">
  <h3>{r.title} · #{r.track}{!r.active?' · Deleted study track':''}</h3>
  <details><summary>Original rejection and review notes</summary>
   <p>{original.note}</p><p>{original.reason} · {original.n} positions · {original.feet} ft over {original.seconds} s</p>
  </details>
  <div className="btns">
   <label>Trajectory <select value={path} onChange={e=>setPath(e.target.value)}>
    <option value="auto">Automatic recovery</option>
    {Object.keys(live?.results||{}).map(k=><option key={k} value={k}>{names[k]||'Candidate #'+k}</option>)}
    <option value="study">Original study</option>
   </select></label>
   <button className="btn primary" disabled={busy} onClick={()=>{setPath('auto');load(true)}}>Recalculate trajectory</button>
   {busy&&<span role="status">Checking current corrections…</span>}
  </div>
  {error&&<p role="alert">{error} · Showing original study.</p>}
  {preview&&<p aria-label="Experimental result"><strong>{fit?.mph?fit.mph.toFixed(2)+' mph':'No reliable fit'}</strong> · {names[method]|| (method?'Candidate #'+method:'No candidate')}
  {' · '}{path==='auto'?({strict:'Strict fit · corroborated','motion review':'Review motion disagreement','identity review':'Confirm identity before use',review:'Needs review',missing:'Unavailable'}[live.confidence]):'Comparison only'}
  {fit&&<> · {fit.n} positions · {fit.feet.toFixed(2)} ft in {fit.seconds.toFixed(2)} s{!fit.mph?' · '+fit.reason:''}</>}</p>}
  {preview&&!r.active&&<p>Median overlap with the propagated historical box {Object.entries(live.overlaps).map(([k,v])=>' #'+k+' '+Math.round(100*v)+'%').join(' · ')}. No records have been merged.</p>}
  <div style={{maxWidth:960}}>
   <Stage src={api.videoUrl(r.video)+'?review=true'} fps={r.fps} seekTo={seek} onFrame={setFrame} render={render}/>
   <div className="btns">{marks.map(([name,f])=><button className="btn" key={name} onClick={()=>jump({frame:f})}>{name} · {f}</button>)}</div>
   <p><label><input type="checkbox" checked={overlay} onChange={e=>show(e.target.checked)}/> Show lines and boxes</label>
    {!r.active&&<label> <input type="checkbox" checked={compare} onChange={e=>setCompare(e.target.checked)}/> Compare active tracks</label>}
    {' · '}{frame==null?'Loading video':r.boxes[frame]?.[0]||'No study box at this frame'}</p>

   <div className="btns">{r.active?editor(r,r.track):Object.keys(r.compare).map(id=>editor(r,id))}</div>
   <p className="muted">Experimental only. Returning from the editor refreshes the current corrections. Recalculate reruns optical flow and the speed fit with saved detector and SAM 2 proposals. Manual marks locate the clip. Dashed boxes show inferred positions. The square marks the projected point. The original study stays unchanged.</p>
  </div>
 </section>;
}
export default function HomographyReview({location}){
 const [site,setSite]=useState(location),[id,select]=useState('');
 const list=cases.filter(r=>!site||r.site===site);
 const r=list.find(v=>key(v)===id)||list[0];
 const i=list.indexOf(r);
 return <section aria-label="Homography review">
  <h2>Missing homography speeds</h2>
  <div className="btns">
   <label>Location <select value={site} onChange={e=>{setSite(e.target.value);select('')}}>
    <option value="">All locations ({cases.length})</option>
    {[...new Set([location,...cases.map(v=>v.site)])].map(s=><option key={s}>{s}</option>)}
   </select></label>
   {r&&<><label>Cyclist <select value={key(r)} onChange={e=>select(e.target.value)}>
    {list.map(v=><option key={key(v)} value={key(v)}>#{v.track} · {v.title}</option>)}
   </select></label>
   <button className="btn" disabled={!i} onClick={()=>select(key(list[i-1]))}>Previous</button>
   <span>{i+1} of {list.length}</span>
   <button className="btn" disabled={i===list.length-1} onClick={()=>select(key(list[i+1]))}>Next</button></>}
  </div>
  {r?<Player key={key(r)} r={r}/>:<p>No remaining rejections in this study location. Select All locations to inspect the eleven cases.</p>}
 </section>;
}
