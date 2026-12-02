import { useEffect, useLayoutEffect, useState } from "react";
import { api } from "./api";
import ConnectionStatus from "./ConnectionStatus";
import UploadVideos from "./UploadVideos";
import VideoLibrary from "./VideoLibrary";
import ArchiveExplorer from "./ArchiveExplorer";

export default function Home(){
  const [jobs,setJobs]=useState([]),[data,setData]=useState(null),[err,setErr]=useState('');
  const [deleting,setDeleting]=useState(null),[removing,setRemoving]=useState(null);
  const [recording,setRecording]=useState(''),[date,setDate]=useState('');
  useEffect(()=>{let stop=false,timer;const refresh=async()=>{try{const rows=await api.list();if(!stop)setJobs(rows);}catch(e){if(!stop)setErr(e.message);}if(!stop)timer=setTimeout(refresh,5000);};refresh();api.dashboard().then(setData).catch(e=>setErr(e.message));return()=>{stop=true;clearTimeout(timer);};},[]);
  useLayoutEffect(()=>{if(data && ['#analyze','#library'].includes(location.hash)) document.getElementById(location.hash.slice(1))?.scrollIntoView({block:'start'});},[Boolean(data)]);
  const sessions=(data?.sessions||[]).filter(s=>`${s.collection}|${s.location}|${s.device}`===recording),selected=sessions.find(s=>s.date===date);
  const recordings=[...new Map((data?.sessions||[]).map(s=>[`${s.collection}|${s.location}|${s.device}`,s])).entries()];
  const remove=async id=>{setRemoving(id);setErr('');try{await api.remove(id);setJobs(j=>j.filter(x=>x.id!==id));setDeleting(null);}catch(e){setErr(e.message);}finally{setRemoving(null);}};
  return <div className="home">
    <section className="overview-hero"><div><p className="eyebrow">TRAFFIC STUDIES & VIDEO REVIEW</p><h1>CycleScope overview</h1><p className="lede">Explore study locations, find footage, and compare research results.</p></div><a className="btn primary" href="#analyze">＋ Analyze videos</a></section>
    <ConnectionStatus/>
    <ArchiveExplorer data={data} error={!data?err:null}/>
    <section id="analyze" className="analyze-section"><div className="section-heading"><div><p className="eyebrow">START A REVIEW</p><h2>Analyze a video</h2><p className="muted">Choose your clips. Keep the original evidence.</p></div><span className="chip">RT-DETR + X-CLIP</span></div>
      <details className="recording-context"><summary>Associate with a known archive recording (optional)</summary><p>Archive entries are an inventory, not locally downloaded video. Select a session for context, then choose its local file below.</p><div className="toolbar"><label className="field">Available recording<select aria-label="Available recording" value={recording} onChange={e=>{setRecording(e.target.value);setDate('');}}><option value="">Choose a recording, or upload another video</option>{recordings.map(([key,s])=><option key={key} value={key}>{s.location} · {s.device} · {s.collection}</option>)}</select></label><label className="field">Available date<select aria-label="Available date" value={date} disabled={!recording} onChange={e=>setDate(e.target.value)}><option value="">Choose a date</option>{sessions.map(s=><option key={s.date} value={s.date}>{s.date} · {s.listed_files} listed video files</option>)}</select></label></div></details>
      {selected&&<p className="hint">{selected.location} · {selected.device} · {selected.date}. {selected.listed_files} files appear in the saved listing.</p>}
      <UploadVideos jobs={jobs} recordingLabel={selected?`Archive context: ${selected.location}, ${selected.date}.`:''} onQueued={()=>api.list().then(setJobs).catch(e=>setErr(e.message))}/>
    </section>
    {err&&<p className="error" role="alert">{err}</p>}
    <VideoLibrary jobs={jobs} remove={remove} deleting={deleting} setDeleting={setDeleting} removing={removing}/>
  </div>;
}
