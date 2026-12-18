import HomographySetup from './HomographySetup';
import { useEffect, useState } from 'react';
import Stage from './Stage';
import CameraImage from './CameraImage';
import Calibrate from './Calibrate';
import { api } from './api';
import { drawTimingLines } from './timingOverlay';

export default function TimingSetup({job,setJob,done,stillSrc}){
 const makePair=gate=>({id:gate?.id,points:(gate?.lines||[]).flat(),distance:gate?.distance_feet??''});
 const [pairs,setPairs]=useState(()=>[makePair(job.timing_gate),...(job.timing_gate?.additional_pairs||[]).map(makePair)]);
 const [selected,setSelected]=useState(0);
 const [info,setInfo]=useState(null),[name,setName]=useState(''),[reuse,setReuse]=useState(''),[err,setErr]=useState(''),[busy,setBusy]=useState(false),[advanced,setAdvanced]=useState(false);
 const {points,distance}=pairs[selected];
 const backupKey='cyclescope-lines:'+job.id;
 const [backup,setBackup]=useState(()=>{try{return JSON.parse(sessionStorage.getItem(backupKey))}catch{return null}});
 const revise=next=>{
   setPairs(next);
   try{sessionStorage.setItem(backupKey,JSON.stringify({pairs:next,name}))}catch{setErr('Timing draft could not be backed up. Keep this tab open.')}
 };
 const editPair=change=>revise(pairs.map((pair,index)=>index===selected?{...pair,...change(pair)}:pair));
 useEffect(()=>{(job.timing_setup_info?Promise.resolve(job.timing_setup_info):api.timingSetup(job.id)).then(d=>{
   setInfo(d);setName(d.location);
   if(!job.timing_gate)setPairs(old=>old.map((pair,index)=>index===0?{...pair,distance:d.workbook_distance_feet??''}:pair));
 }).catch(e=>setErr(e.message));},[job.id]);
 const render=(ctx,f,sx,sy)=>{
   for(const [index,pair] of pairs.entries()){
     ctx.save();
     if(index!==selected)ctx.globalAlpha=.55;
     drawTimingLines(ctx,[pair.points.slice(0,2),pair.points.slice(2,4)].filter(line=>line.length===2),sx,sy,job.meta.width,job.meta.height,null,index*2);
     for(const [x,y] of pair.points){
       ctx.fillStyle='#ffb000';ctx.beginPath();ctx.arc(x*sx,y*sy,5,0,Math.PI*2);ctx.fill();
     }
     ctx.restore();
   }
 };
 const serialize=pair=>{
   const feet=pair.distance===''?null:Number(pair.distance);
   return {lines:[pair.points.slice(0,2),pair.points.slice(2,4)],distance_feet:feet,
     distance_note:info?.workbook_distance_candidates?.includes(feet)?'Confirmed matching workbook timing zone (owner)':'User supplied distance; source not independently verified'};
 };
 const save=async shared=>{
   setBusy(true);setErr('');
   try{
     const saved=await api.saveTimingSetup(job.id,shared?{reuse_id:reuse}:{...serialize(pairs[0]),name,
       additional_pairs:pairs.slice(1).map(pair=>({...serialize(pair),id:pair.id}))},Boolean(stillSrc));
     try{sessionStorage.removeItem(backupKey)}catch{}
     setBackup(null);setJob(saved);setSelected(0);
     setPairs([makePair(saved.timing_gate),...(saved.timing_gate?.additional_pairs||[]).map(makePair)]);
     done();
   }catch(e){setErr(e.message);}finally{setBusy(false);}
 };
 if(advanced)return <><button className="btn" onClick={()=>setAdvanced(false)}>Back to timing lines</button><Calibrate job={job} setJob={setJob} done={done}/></>;
 const Surface=stillSrc?CameraImage:Stage;
 const place=p=>{if(!busy)editPair(pair=>({points:pair.points.length<4?[...pair.points,p]:pair.points}));};
 const controls=<><h2>Timing lines</h2>
 {backup&&<button className="btn" onClick={()=>{setSelected(0);setPairs(backup.pairs);setName(backup.name);setBackup(null)}}>Restore unsaved timing draft from this tab</button>}<p>Set these once for each camera view. They can be reused while the camera position and zoom stay the same.</p>
 {job.timing_gate&&<p className="save-notice">✓ Timing lines are already set for this camera.</p>}
 <p>Mark two lines for each speed measurement and enter that pair’s distance. Use a separate pair for each workbook distance.</p>
 <label className="field">Timing pair<select value={selected} disabled={busy} onChange={e=>setSelected(Number(e.target.value))}>
   {pairs.map((pair,i)=><option key={i} value={i}>Lines {i*2+1} and {i*2+2}{pair.distance!==''?` · ${pair.distance} ft`:''}</option>)}
 </select></label>
 <div className="btns">
   <button className="btn" disabled={busy||pairs.length>=16} onClick={()=>{setSelected(pairs.length);revise([...pairs,makePair()]);}}>Add timing pair</button>
   {selected>0&&<button className="btn" disabled={busy} onClick={()=>{revise(pairs.filter((_,i)=>i!==selected));setSelected(0);}}>Remove this pair</button>}
 </div>
 <p role="status">{points.length===4?'Both lines in this pair are marked.':`Click endpoint ${points.length%2+1} of line ${selected*2+Math.floor(points.length/2)+1}.`}</p>
 <div className="btns"><button className="btn" disabled={busy||!points.length} onClick={()=>editPair(pair=>({points:pair.points.slice(0,-1)}))}>Undo point</button><button className="btn" disabled={busy||!points.length} onClick={()=>editPair(()=>({points:[]}))}>Redraw this pair</button></div>
 <label className="field">Camera view name<input aria-label="Camera view name" value={name} onChange={e=>setName(e.target.value)}/></label>
 <label className="field">Distance for lines {selected*2+1} and {selected*2+2} (feet)<input aria-label="Timing distance feet" type="number" min="0" step="any" value={distance} onChange={e=>editPair(()=>({distance:e.target.value}))} placeholder="Leave empty if unknown"/></label>
 {!!info?.workbook_distance_candidates?.length&&<p className="hint">Workbook distances: {info.workbook_distance_candidates.join(', ')} ft. Assign each distance to its matching line pair.</p>}
 {err&&<p className="error" role="alert">{err}</p>}<button className="btn primary" disabled={busy||pairs.some(pair=>pair.points.length!==4||pair.distance!==''&&(!Number.isFinite(Number(pair.distance))||Number(pair.distance)<=0))} onClick={()=>save(false)}>{busy?'Saving…':'Save timing lines'}</button>
 {!!info?.cameras.length&&<details><summary>Use an already saved camera view</summary><p>Choose only if the image has the same camera position, zoom and line locations.</p><select aria-label="Saved camera view" value={reuse} onChange={e=>setReuse(e.target.value)}><option value="">Choose a matching camera…</option>{info.cameras.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select><button className="btn" disabled={busy||!reuse} onClick={()=>save(true)}>Use saved lines</button></details>}
 {!stillSrc&&<details><summary>Advanced setup (optional)</summary><p>Regions and measured ground coordinates are only needed for area labels or ground-plane interaction metrics.</p><button className="btn" onClick={()=>setAdvanced(true)}>Open regions and measured calibration</button></details>}
 </>;
 if(stillSrc)return <HomographySetup job={job} pair={selected} points={points} distance={distance} drawLines={render} placeLine={place}>{controls}</HomographySetup>;
 return <div className="split"><Surface src={api.videoUrl(job.id)} fps={job.meta.fps} render={render} onPoint={place}/><aside className="panel timing-setup">{controls}</aside></div>;
}
