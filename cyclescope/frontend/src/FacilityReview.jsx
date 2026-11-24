import {useEffect,useRef,useState} from 'react';
const read=async r=>{const d=await r.json();if(!r.ok)throw Error(d.detail||'Request failed');return d;};
const queues=new Map();
const cacheRead=key=>{try{return JSON.parse(localStorage.getItem(key));}catch{return null;}};
const cacheWrite=(key,value)=>{try{localStorage.setItem(key,JSON.stringify(value));}catch{/* Server storage still works without browser storage. */}};
const formFrom=label=>({in_timed_facility:label?.in_timed_facility||'',actual_facility:label?.actual_facility||'',reason:label?.reason||'',viewed_samples:label?.viewed_samples||[]});

function RiderForm({run,session,rider,annotator,onSaved,onStatus}){
 const key=`cyclescope:facility:${run}:${session}:${rider.encounter_id}`;
 const cached=cacheRead(key);
 const restoredLabel=cached?.label&&(!rider.label||cached.label.saved>rider.label.saved)?cached.label:rider.label;
 const [form,setForm]=useState(()=>cached?.pending?cached.form:formFrom(restoredLabel));
 const [sample,setSample]=useState(0),[status,setStatus]=useState(cached?.pending?'pending':restoredLabel?'saved':'empty'),[error,setError]=useState('');
 const [label,setLabel]=useState(cached?.pending?null:restoredLabel);
 const latest=useRef({form,annotator,revision:cached?.revision||0,pending:!!cached?.pending});
 const timer=useRef(null),mounted=useRef(true),saveRef=useRef(null);
 const flush=()=>{
  clearTimeout(timer.current);timer.current=null;
  if(!latest.current.pending)return;
  const snapshot={...latest.current,form:{...latest.current.form,viewed_samples:[...latest.current.form.viewed_samples]}};
  latest.current.pending=false;
  if(mounted.current){setStatus('saving');setError('');}
  const payload={...snapshot.form,encounter_id:rider.encounter_id,annotator:snapshot.annotator,allow_draft:true};
  // Keep writes ordered even if the user immediately leaves and returns.
  const request=(queues.get(key)||Promise.resolve()).catch(()=>{}).then(()=>fetch(`/api/research/study/facilities/${run}/${session}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}).then(read));
  queues.set(key,request);
  request.then(saved=>{
   const current=cacheRead(key);
   if(!current||current.revision===snapshot.revision)cacheWrite(key,{form:snapshot.form,revision:snapshot.revision,pending:false,label:saved});
   onSaved(rider.encounter_id,saved);
   if(!current||current.revision===snapshot.revision)onStatus(rider.encounter_id,'saved');
   if(mounted.current&&latest.current.revision===snapshot.revision){setLabel(saved);setStatus('saved');setError('');}
  }).catch(e=>{
   if(latest.current.revision===snapshot.revision)latest.current.pending=true;
   const current=cacheRead(key);if(!current||current.revision===snapshot.revision)onStatus(rider.encounter_id,'error');
   if(mounted.current&&latest.current.revision===snapshot.revision){setStatus('error');setError(e.message);}
  }).finally(()=>{if(queues.get(key)===request)queues.delete(key);});
 };
 saveRef.current=flush;
 const change=patch=>{
  const next={...latest.current.form,...patch};
  latest.current={form:next,annotator,revision:latest.current.revision+1,pending:true};
  cacheWrite(key,{form:next,revision:latest.current.revision,pending:true});
  setForm(next);setStatus('pending');setError('');
  clearTimeout(timer.current);timer.current=setTimeout(()=>saveRef.current(),450);
 };
 useEffect(()=>{
  mounted.current=true;
  if(latest.current.pending)timer.current=setTimeout(()=>saveRef.current(),100);
  return()=>{mounted.current=false;saveRef.current();clearTimeout(timer.current);};
 },[]);
 useEffect(()=>{if(latest.current.annotator!==annotator){latest.current.annotator=annotator;if(latest.current.revision||rider.label)change({});}},[annotator]);
 useEffect(()=>{onStatus(rider.encounter_id,status);},[status]);
 const markViewed=()=>{if(!latest.current.form.viewed_samples.includes(sample))change({viewed_samples:[...latest.current.form.viewed_samples,sample].sort((a,b)=>a-b)});};
 const point=rider.samples[sample];
 const complete=status==='saved'&&label?.record_status!=='draft';
 const savedText=complete?'✓ Saved':status==='saved'?'✓ Draft saved':status==='saving'?'Saving…':status==='pending'?'Saving changes…':status==='error'?'Save failed — draft kept in this browser':'Not labeled yet';
 return <>
  <div role="status" aria-label="Facility save status" style={{position:'sticky',top:145,zIndex:4,padding:12,background:complete?'#e0f2e7':'#fff7db',borderRadius:8}}><strong>{savedText}</strong>{label?.saved&&status==='saved'&&<> · {new Date(label.saved).toLocaleTimeString()}</>}{status==='saved'&&label?.completion_requirements?.length>0&&<div>{label.completion_requirements.join(' · ')}</div>}{status==='error'&&<><div>{error}</div><button onClick={()=>saveRef.current()}>Retry saving</button></>}</div>
  <h2>{rider.site} · {rider.stream}</h2><p>Only the two facility selections are needed. They save automatically. Other sample images are available if you need a clearer view.</p><p>Reference facilities: <strong>{rider.reference_facilities.join(', ')}</strong>. A yellow marker identifies the contact proxy.</p>
  <label className="field">Evidence sample<select aria-label="Facility sample" value={sample} onChange={e=>setSample(Number(e.target.value))}>{rider.samples.map((p,i)=><option key={i} value={i}>Sample {i+1}{form.viewed_samples.includes(i)?' ✓':''} · {p.local_media.length?'available':'missing'}</option>)}</select></label>
  {point?.local_media.length?<div style={{position:'relative',maxWidth:960}}><img onLoad={markViewed} src={`/api/research/study/facilities/${run}/${rider.encounter_id}/${sample}.png`} alt="Facility evidence frame" style={{display:'block',width:'100%'}}/><svg viewBox="0 0 720 480" style={{position:'absolute',inset:0,width:'100%',height:'100%',pointerEvents:'none'}}><circle cx={point.x} cy={point.y} r="7" fill="none" stroke="#ffde00" strokeWidth="2"/><path d={`M${point.x-12} ${point.y}h24 M${point.x} ${point.y-12}v24`} stroke="#ffde00" strokeWidth="1"/></svg></div>:<p className="hint">No local frame. Choose Ambiguous or Cannot see rather than guessing.</p>}
  <label className="field">Actual facility<select aria-label="Actual facility" value={form.actual_facility} onChange={e=>{const actual=e.target.value;change({actual_facility:actual,...(actual?{in_timed_facility:rider.reference_facilities.includes(actual)?'yes':'no'}:{})});}}><option value="">Unknown / choose…</option>{[...new Set([...rider.reference_facilities,'Path','Bike Lane','Sidewalk','Travel Lane','Other'])].map(f=><option key={f}>{f}</option>)}</select></label>
  <label className="field">In a facility represented in the reference?<select aria-label="Facility judgment" value={form.in_timed_facility} onChange={e=>{const choice=e.target.value;change({in_timed_facility:choice,...(choice==='yes'&&rider.reference_facilities.length===1?{actual_facility:rider.reference_facilities[0]}:{})});}}><option value="">Choose…</option><option value="yes">Yes</option><option value="no">No</option><option value="ambiguous">Ambiguous</option><option value="cannot_see">Cannot see</option></select></label>
  <details><summary>Optional notes</summary><label className="field">Notes<textarea aria-label="Facility reason" value={form.reason} onChange={e=>change({reason:e.target.value})}/></label></details><p>No Save button needed. You can move to another rider immediately; pending changes are queued for saving.</p>
 </>;
}

export default function FacilityReview(){
 const [session,setSession]=useState('primary'),[active,setActive]=useState('primary'),[data,setData]=useState(null),[index,setIndex]=useState(0);
 const [annotator,setAnnotator]=useState(()=>cacheRead('cyclescope:facility:annotator')||'');
 const [error,setError]=useState(''),[notice,setNotice]=useState(''),[reporting,setReporting]=useState(false),[statuses,setStatuses]=useState({});
 const load=()=>{setData(null);return fetch(`/api/research/study/facilities?session=${encodeURIComponent(active)}`).then(read).then(d=>{setData(d);setIndex(0);}).catch(e=>setError(e.message));};
 useEffect(()=>{load();},[active]);
 const saved=(id,label)=>setData(d=>d&&d.run_id===data?.run_id&&d.session===active?{...d,riders:d.riders.map(r=>r.encounter_id===id?{...r,label}:r)}:d);
 const status=(id,value)=>setStatuses(s=>({...s,[id]:value}));
 const rider=data?.riders[index];
 const badge=r=>statuses[r.encounter_id]==='pending'||statuses[r.encounter_id]==='saving'?'… Saving':statuses[r.encounter_id]==='error'?'⚠ Save failed':cacheRead(`cyclescope:facility:${data.run_id}:${active}:${r.encounter_id}`)?.pending?'✎ Local draft':r.label?r.label.record_status==='draft'?'✎ Draft':'✓ Saved':'○ Pending';
 return <section><p className="eyebrow">HUMAN FACILITY REVIEW</p><h1>Which facility is the rider using?</h1><p>Choose the marked object’s facility. Your answers save automatically. Speeds stay hidden.</p>
  <details><summary>Manual vs automatic · Path vs sidewalk · Why label this?</summary><p>Manual encounters come from your earlier cyclist contact-point clicks. Automatic tracks come from the model and may follow the wrong object.</p><p>A path is a shared-use walking/cycling route; a sidewalk is primarily a pedestrian walkway alongside a street. Choose Ambiguous if the video does not distinguish them.</p><p>This review separates riders using Wilson’s reference facility from riders using another part of the scene, making the speed comparison more comparable.</p></details>
  <details><summary>Research tools and annotation sessions</summary><div className="btns"><a className="btn" href="#/pleasant-timing">Time the Pleasant Hill riders</a><a className="btn" href="/api/research/study/report/download">Download evidence workbook</a><button disabled={reporting} onClick={async()=>{setReporting(true);try{const r=await fetch('/api/research/study/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session:active})}).then(read);setNotice(`Built ${r.filename}. Incomplete drafts stay excluded.`);}catch(e){setError(e.message);}finally{setReporting(false);}}}>Build updated evidence workbook</button></div><label>Annotation session <input aria-label="Facility session" value={session} onChange={e=>setSession(e.target.value)}/></label><button onClick={()=>{setStatuses({});if(session===active)load();else{setData(null);setActive(session);}}}>Open session</button><p>Leave primary selected for your first pass. Other session names open a separate repeat set with earlier answers hidden.</p></details>
  <div className="toolbar" style={{position:'sticky',top:74,zIndex:5,background:'var(--bg, #f5f8fa)',padding:12}}><details><summary>Optional reviewer name</summary><label>Name<input aria-label="Facility annotator" value={annotator} onChange={e=>{setAnnotator(e.target.value);cacheWrite('cyclescope:facility:annotator',e.target.value);}}/></label></details>{rider&&<><button disabled={index===0} onClick={()=>setIndex(i=>i-1)}>Previous rider</button><strong>{index+1} / {data.riders.length}</strong><button disabled={index===data.riders.length-1} onClick={()=>setIndex(i=>i+1)}>Next rider</button></>}</div>
  {error&&<p role="alert" className="error">{error}</p>}{notice&&<p>{notice}</p>}
  {rider&&<><label className="field">Rider<select aria-label="Facility rider" value={index} onChange={e=>setIndex(Number(e.target.value))}>{data.riders.map((r,i)=><option key={r.encounter_id} value={i}>{badge(r)} · {i+1}. {r.site} · {r.stream} · {r.encounter_id}</option>)}</select></label><RiderForm key={`${data.run_id}:${active}:${rider.encounter_id}`} run={data.run_id} session={active} rider={rider} annotator={annotator} onSaved={saved} onStatus={status}/><div className="btns"><button disabled={index===0} onClick={()=>setIndex(i=>i-1)}>Previous rider</button><button disabled={index===data.riders.length-1} onClick={()=>setIndex(i=>i+1)}>Next rider</button></div></>}
  {!data&&!error&&<p>Loading local media inventory…</p>}
 </section>;
}
