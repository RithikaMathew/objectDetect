import {useEffect,useRef,useState} from 'react';
import {api} from './api';
import {InspectionFrames} from './TimingLineFrames';

export default function Independent({id,inspectionOnly=false}) {
 return inspectionOnly ? <InspectionFrames id={id}/> : <Labels id={id}/>;
}

function Labels({id}) {
 const [sessions,setSessions]=useState([]),[session,setSession]=useState(null),[name,setName]=useState(''),[seed,setSeed]=useState(20261117),[training,setTraining]=useState('unknown');
 const [index,setIndex]=useState(0),[objects,setObjects]=useState([]),[cls,setCls]=useState('cyclist'),[complete,setComplete]=useState(false),[reason,setReason]=useState(''),[exposure,setExposure]=useState('unknown'),[error,setError]=useState(''),[notice,setNotice]=useState(''),[dirty,setDirty]=useState(false),[drag,setDrag]=useState(null);
 const svg=useRef(null),design=session?.design,frame=design?.frames[index]?.frame;
 useEffect(()=>{const warn=e=>{if(dirty){e.preventDefault();e.returnValue='';}};window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn);},[dirty]);
 useEffect(()=>{api.independentList(id).then(setSessions).catch(e=>setError(e.message));},[id]);
 const fill=(s,i)=>{const old=s.labels[String(s.design.frames[i].frame)];setObjects(old?.objects||[]);setComplete(old?.complete||false);setReason(old?.reason||'');setExposure(old?.prior_exposure||'unknown');setDirty(false);setNotice('');};
 const open=async sid=>{try{const s=await api.independentGet(id,sid);setSession(s);setIndex(0);fill(s,0);setError('');}catch(e){setError(e.message);}};
 const start=async()=>{try{const d=await api.independentStart(id,{annotator:name,seed:Number(seed),used_for_training:training});setSessions(s=>[...s,d]);await open(d.id);}catch(e){setError(e.message);}};
 const save=async()=>{try{const v=await api.independentSave(id,design.id,frame,{objects,complete,reason,prior_exposure:exposure});setSession(s=>({...s,labels:{...s.labels,[String(frame)]:v}}));setDirty(false);setNotice('Saved independently. Assisted review is unchanged.');setError('');}catch(e){setError(e.message);}};
 const point=e=>{const r=svg.current.getBoundingClientRect();return [Math.max(0,Math.min(design.meta.width,(e.clientX-r.left)*design.meta.width/r.width)),Math.max(0,Math.min(design.meta.height,(e.clientY-r.top)*design.meta.height/r.height))];};
 const up=e=>{if(!drag)return;const p=point(e),box=[Math.min(drag[0],p[0]),Math.min(drag[1],p[1]),Math.max(drag[0],p[0]),Math.max(drag[1],p[1])];setDrag(null);if(box[2]-box[0]<2||box[3]-box[1]<2)return;setObjects(o=>[...o,{cls,box}]);setComplete(false);setDirty(true);};
 return <section>
  <h2>Independent labels</h2><p>{design?'Label every visible object in this session’s selected classes, including missed objects.':'New sessions focus on cyclists and pedestrians. Label every visible cyclist and pedestrian, including missed objects.'} Model predictions are hidden. These isolated frames cannot measure tracking accuracy.</p>
  <details><summary>Create a frozen random sample / second annotator session</summary><p>Six frames per video: two uniformly sampled within each temporal third. The seed and sampling rule are saved before labeling. For a second annotator, use the same seed and a different name; labels stay separate.</p>
   <label className="field">Annotator<input value={name} onChange={e=>setName(e.target.value)}/></label>
   <label className="field">Sampling seed<input type="number" value={seed} onChange={e=>setSeed(e.target.value)}/></label>
   <label className="field">Was this video used for training?<select value={training} onChange={e=>setTraining(e.target.value)}><option value="unknown">Unknown</option><option value="no">Confirmed no</option><option value="yes">Yes</option></select></label>
   <button className="btn" disabled={!name.trim()||dirty} onClick={start}>Freeze sample</button></details>
  <label className="field">Labeling session<select aria-label="Labeling session" value={design?.id||''} disabled={dirty} onChange={e=>e.target.value&&open(e.target.value)}><option value="">Choose a session</option>{sessions.map(s=><option key={s.id} value={s.id}>{s.annotator} · seed {s.seed} · {s.created}</option>)}</select></label>
  {design&&<><div className="toolbar"><button disabled={index===0||dirty} onClick={()=>{fill(session,index-1);setIndex(index-1);}}>Previous sample</button><strong>Sample {index+1}/{design.frames.length} · frame {frame}</strong><button disabled={index===design.frames.length-1||dirty} onClick={()=>{fill(session,index+1);setIndex(index+1);}}>Next sample</button><button className="btn primary" onClick={save}>Save labels</button>{dirty&&<button onClick={()=>fill(session,index)}>Discard unsaved changes</button>}</div>
   <p className="hint">Draw a box around each object. Use a tight visible-object box consistently; record exclusions for frames that cannot be fully labeled. Training exposure: {design.used_for_training}. No predictions or assisted labels are copied.</p>
   <label>Box class <select value={cls} onChange={e=>setCls(e.target.value)}>{design.classes.map(c=><option key={c}>{c}</option>)}</select></label>
   <div style={{position:'relative',maxWidth:1000,marginTop:12}}><img alt={`Unannotated sampled frame ${frame}`} src={`/api/jobs/${id}/independent/${design.id}/frames/${frame}.png`} style={{width:'100%',display:'block'}}/>
   <svg ref={svg} aria-label="Independent label canvas" viewBox={`0 0 ${design.meta.width} ${design.meta.height}`} style={{position:'absolute',inset:0,width:'100%',height:'100%',touchAction:'none',cursor:'crosshair'}} onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);setDrag(point(e));}} onPointerMove={e=>{if(drag)setDrag([drag[0],drag[1],...point(e)]);}} onPointerCancel={()=>setDrag(null)} onPointerUp={up}>
    {drag?.length===4&&<rect x={Math.min(drag[0],drag[2])} y={Math.min(drag[1],drag[3])} width={Math.abs(drag[2]-drag[0])} height={Math.abs(drag[3]-drag[1])} fill="none" stroke="white" strokeDasharray="6 4" strokeWidth="3"/>}
    {objects.map((o,i)=><g key={i}><rect x={o.box[0]} y={o.box[1]} width={o.box[2]-o.box[0]} height={o.box[3]-o.box[1]} fill="none" stroke="#ffb000" strokeWidth="3"/><text x={o.box[0]} y={Math.max(16,o.box[1]-4)} fill="#ffb000" fontSize="18">{i+1} {o.cls}</text></g>)}
   </svg></div>
   <ol>{objects.map((o,i)=><li key={i}><select aria-label={`Class of independent object ${i+1}`} value={o.cls} onChange={e=>{setObjects(a=>a.map((v,j)=>j===i?{...v,cls:e.target.value}:v));setDirty(true);setComplete(false);}}>{design.classes.map(c=><option key={c}>{c}</option>)}</select> <button onClick={()=>{setObjects(a=>a.filter((_,j)=>i!==j));setDirty(true);setComplete(false);}}>Remove box {i+1}</button></li>)}</ol>
   <label className="check"><input type="checkbox" checked={complete} onChange={e=>{setComplete(e.target.checked);setDirty(true);}}/> I labeled all relevant objects in this frame (including zero if empty)</label>
   <label className="field">Have you previously seen model predictions for this video?<select value={exposure} onChange={e=>{setExposure(e.target.value);setDirty(true);}}><option value="unknown">Unknown</option><option value="no">No</option><option value="yes">Yes</option></select></label>
   <label className="field">Notes / reason for incomplete frame<textarea value={reason} onChange={e=>{setReason(e.target.value);setDirty(true);}}/></label>
   <p role="status">{notice}{dirty?' Unsaved changes. Save or discard before changing samples.':''}</p></>}
  {error&&<p className="error" role="alert">{error}</p>}
 </section>;
}
