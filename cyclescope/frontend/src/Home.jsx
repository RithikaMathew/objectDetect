import { useEffect, useState } from "react";
import ufLogo from "./assets/uf-logo.png";
import labLogo from "./assets/just-green-lab.jpeg";
import { api } from "./api";
import ConnectionStatus from "./ConnectionStatus";
import UploadVideos from "./UploadVideos";
import VideoLibrary from "./VideoLibrary";
import ArchiveExplorer from "./ArchiveExplorer";

export default function Home({page='overview'}){
  const [jobs,setJobs]=useState([]),[data,setData]=useState(null),[err,setErr]=useState('');
  const [deleting,setDeleting]=useState(null),[removing,setRemoving]=useState(null);
  const [jobRevision,setJobRevision]=useState(0);
  const [recording,setRecording]=useState(''),[date,setDate]=useState('');
  useEffect(()=>{
    let stopped=false,timer;
    if(page!=='library')api.dashboard().then(value=>{if(!stopped)setData(value);})
      .catch(e=>{if(!stopped)setErr(e.message);});
    const refresh=async()=>{
      try{
        const rows=await api.list();
        if(stopped)return;
        setJobs(rows);
        if(rows.some(row=>['queued','processing','cancelling'].includes(row.status))){
          timer=setTimeout(refresh,5000);
        }
      }catch(e){if(!stopped)setErr(e.message);}
    };
    if(page!=='overview')refresh();
    return()=>{stopped=true;clearTimeout(timer);};
  },[page,jobRevision]);
  const sessions=(data?.sessions||[]).filter(s=>`${s.collection}|${s.location}|${s.device}`===recording),selected=sessions.find(s=>s.date===date);
  const recordings=[...new Map((data?.sessions||[]).map(s=>[`${s.collection}|${s.location}|${s.device}`,s])).entries()];
  const remove=async id=>{setRemoving(id);setErr('');try{await api.remove(id);setJobs(j=>j.filter(x=>x.id!==id));setDeleting(null);}catch(e){setErr(e.message);}finally{setRemoving(null);}};
  return <div className={`home home-${page}`}>
    {page==='overview'&&<><section className="overview-hero"><div><p className="eyebrow">TRAFFIC STUDIES</p><h1>CycleScope</h1><p className="lede">Browse recording evidence and speed references.</p></div>
      <div className="overview-logos">
        <img src={ufLogo} alt="University of Florida" width="3840" height="2160" />
        <img src={labLogo} alt="Just Green Transportation Lab" width="970" height="152" />
      </div>
      <a className="btn primary" href="#/analyze">Analyze videos</a></section><ArchiveExplorer data={data} error={!data?err:null}/></>}
    {page==='analyze'&&<><section className="page-heading"><p className="eyebrow">VIDEO REVIEW</p><h1>Analyze videos</h1><p className="lede">Upload clips, review detections, and save your results.</p></section><ConnectionStatus/><section className="analyze-section"><div className="section-heading"><div><h2>New review</h2></div><span className="chip">RT-DETR + X-CLIP</span></div>
      <details className="recording-context"><summary>Associate with a known archive recording (optional)</summary><p>Archive entries are an inventory, not locally downloaded video. Select a session for context, then choose its local file below.</p><div className="toolbar"><label className="field">Available recording<select aria-label="Available recording" value={recording} onChange={e=>{setRecording(e.target.value);setDate('');}}><option value="">Choose a recording, or upload another video</option>{recordings.map(([key,s])=><option key={key} value={key}>{s.location} · {s.device} · {s.collection}</option>)}</select></label><label className="field">Available date<select aria-label="Available date" value={date} disabled={!recording} onChange={e=>setDate(e.target.value)}><option value="">Choose a date</option>{sessions.map(s=><option key={s.date} value={s.date}>{s.date} · {s.listed_files} listed video files</option>)}</select></label></div></details>
      {selected&&<p className="hint">{selected.location} · {selected.device} · {selected.date}. {selected.listed_files} files appear in the saved listing.</p>}
      <UploadVideos jobs={jobs} recordingLabel={selected?`Archive context: ${selected.location}, ${selected.date}.`:''} onQueued={()=>setJobRevision(value=>value+1)}/>
    </section></>}
    {page==='library'&&<><section className="page-heading"><p className="eyebrow">YOUR WORKSPACE</p><h1>Video library</h1><p className="lede">Open a saved video or check review progress.</p></section><VideoLibrary jobs={jobs} remove={remove} deleting={deleting} setDeleting={setDeleting} removing={removing}/></>}
    {err&&<p className="error" role="alert">{err}</p>}
  </div>;
}
