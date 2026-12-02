import {useEffect,useState} from 'react';
import Stage from './Stage';
import {api} from './api';
const TYPES=[['cyclist_vehicle','Cyclist–vehicle'],['person_vehicle','Pedestrian–vehicle'],['cyclist_cyclist','Cyclist–cyclist'],['cyclist_person','Cyclist–pedestrian']];
export default function InteractionScope({job,save,busy}){
 const [open,setOpen]=useState(false),[types,setTypes]=useState(job.interaction_settings?.pair_types||['cyclist_vehicle','person_vehicle']),[points,setPoints]=useState(job.interaction_settings?.conflict_polygon_px||[]);
 const [message,setMessage]=useState('');
 useEffect(()=>setMessage(''),[types,points]);
 const render=(ctx,f,sx,sy)=>{
  const strip=job.analysis.pixel_interactions?.zone?.polygon_px;
  if(strip?.length){ctx.beginPath();strip.forEach(([x,y],i)=>i?ctx.lineTo(x*sx,y*sy):ctx.moveTo(x*sx,y*sy));ctx.closePath();ctx.strokeStyle='#9988aa';ctx.lineWidth=1;ctx.stroke();}
  if(points.length){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x*sx,y*sy):ctx.moveTo(x*sx,y*sy));if(points.length>2)ctx.closePath();ctx.fillStyle='#087e8328';ctx.fill();ctx.strokeStyle='#087e83';ctx.lineWidth=3;ctx.stroke();points.forEach(([x,y],i)=>{ctx.beginPath();ctx.arc(x*sx,y*sy,5,0,Math.PI*2);ctx.fillStyle='#e34747';ctx.fill();ctx.fillText(String(i+1),x*sx+7,y*sy);});}
 };
 return <details className="interaction-scope" open={open} onToggle={e=>setOpen(e.currentTarget.open)}><summary>Pair types & review area</summary>{open&&<>
  <fieldset disabled={busy}><legend>Which road users?</legend>{TYPES.map(([key,label])=><label className="check" key={key}><input type="checkbox" checked={types.includes(key)} onChange={e=>setTypes(v=>e.target.checked?[...v,key]:v.filter(k=>k!==key))}/>{label}</label>)}</fieldset>
  <p>Outline the area where paths could meet. Click corners in order, with no inward corners. {job.timing_gate?'The area stays inside the two yellow lines.':'No timing lines are needed for image-only review. This does not calibrate physical distances.'}</p>{!job.timing_gate&&<button className="btn" disabled={busy} onClick={()=>setPoints([[0,0],[job.meta.width,0],[job.meta.width,job.meta.height],[0,job.meta.height]])}>Select whole image</button>}
  <Stage src={api.videoUrl(job.id)} fps={job.meta.fps} render={render} onPoint={p=>{if(!busy&&points.length<32)setPoints(v=>[...v,p]);}}/>
  <div className="btns"><button className="btn" disabled={busy||!points.length} onClick={()=>setPoints(v=>v.slice(0,-1))}>Undo corner</button><button className="btn" disabled={busy||!points.length} onClick={()=>setPoints([])}>{job.timing_gate?'Use full yellow-line zone':'Use whole image'}</button><button className="btn primary" disabled={busy||!types.length||(points.length>0&&points.length<3)} onClick={async()=>{const ok=await save({pair_types:types,conflict_polygon_px:points.length?points:null});setMessage(ok?'✓ Interaction scope saved':'Not saved. Check the error above.');}}>Save interaction scope</button></div>
  {message&&<p role="status">{message}</p>}
  <p className="muted">{points.length?`${points.length} corners`:job.timing_gate?'Full yellow-line zone':'Whole image (default)'} · Saved for this video only. This outline does not measure distance.</p>
 </>}</details>;
}
