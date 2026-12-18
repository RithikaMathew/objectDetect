import { useEffect, useState } from "react";
import { api } from "./api";
import Review from "./Review";
import Independent from "./Independent";
import TimingSetup from "./TimingSetup";
import Quality from "./Quality";

export default function Job({ id, riderId }) {
  const [job, setJob] = useState(null);
  const [view, setView] = useState("review");
  const [err, setErr] = useState("");
  const [notice,setNotice]=useState("");

  // Poll while the backend is detecting + tracking.
  useEffect(() => {
    let stop = false, timer;
    const tick = async () => {
      try {
        const j = await api.get(id,riderId);
        if (stop) return;
        setJob(j);
        if (j.status === "queued" || j.status === "processing" || j.status === "cancelling") timer = setTimeout(tick, 1500);
      } catch (e) { setErr(e.message); }
    };
    tick();
    return () => { stop = true; clearTimeout(timer); };
  }, [id,riderId]);

  const resultRecovery=job?.processing_target==='hipergator'&&job?.remote?.job_id&&['completed','reconnecting','downloading'].includes(job?.remote?.phase);
  const reprocess = async () => {
    try { await (resultRecovery?api.resumeResultImport(id):api.reprocess(id)); location.reload(); }
    catch(e){setErr(e.message);}
  };
  if (err) return <p className="error" role="alert">{err}</p>;
  if (!job) return <p className="muted">Loading…</p>;
  if (job.status === "failed") return <section className="failure-card"><p className="eyebrow">PROCESSING INTERRUPTED</p><h1>{resultRecovery?'Reconnect saved GPU results':'Let’s get this video running.'}</h1><p>{job.name}</p><p className="muted">{resultRecovery?'Your submitted GPU job is retained. Retry result collection without running detection again.':'The upload is preserved. You can retry with the updated pipeline without uploading again.'}</p><div className="btns"><button className="btn primary" onClick={reprocess}>{resultRecovery?'Retry result collection':'Retry processing'}</button><a className="btn" href="#/">Back to dashboard</a></div><details><summary>Technical error details</summary><pre>{job.error}</pre></details></section>;
  if (job.status !== "ready")
    return (
      <div className="progress-wrap">
        <h2>{job.status==='queued'?'Queued: ':'Analyzing: '}{job.name}</h2>
        <a href="#/">Back to dashboard / queue more videos</a>
        <progress value={job.progress} max="1" />
        {job.processing_target==='hipergator'&&<div className="hint"><strong>HiPerGator GPU · {job.remote?.phase?.replaceAll('_',' ')||'preparing selected clip'}</strong>{job.remote?.job_id&&<p>Slurm job {job.remote.job_id}</p>}{job.remote?.connection_error&&<p role="status">Connection interrupted; monitoring will reconnect. Your GPU job is retained. Run bash cyclescope/connect_hipergator.sh if UF login expired.</p>}{job.remote?.job_id&&<button className="btn danger" onClick={async()=>{try{const result=await api.cancelRemote(id);setNotice(result.message);}catch(e){setNotice(e.message);}}}>Cancel GPU job</button>}{job.remote?.job_id&&<button className="btn" onClick={async()=>{try{await api.resumeResultImport(id);location.reload()}catch(e){setNotice(e.message)}}}>Collect completed result</button>}<p role="status">{notice}</p><p>Slurm queue time is separate from processing time. Frame progress is unavailable while the remote job runs.</p></div>}
        <p className="muted">{job.processing_target==='hipergator'?'Results will download automatically.':`${Math.round(job.progress * 100)}%.`} {job.status==='queued'?'Waiting for a processing slot. Other videos can run in parallel.':job.processing_target==='hipergator'&&!job.remote?'Preparing the selected video locally before transfer.':job.processing_target==='hipergator'&&job.remote?.phase!=='running'?'GPU stage: '+(job.remote?.phase?.replaceAll('_',' ')||'preparing')+'.':'Detecting and tracking road users.'}</p>
      </div>
    );

  if (job.research_label_only) return <><h1>{job.name}</h1><button className="btn" onClick={async()=>{try{setJob(await api.completeReview(id,!job.review_completion));}catch(e){setNotice(e.message);}}}>{job.review_completion?'✓ Review finished · reopen':'Finish video review'}</button><p role="status">{notice}</p><Independent id={job.id} inspectionOnly={job.research_purpose==='timing_line_inspection'}/></>;

  const legacy = job.meta?.pipeline !== 'xclip_overlay_v19_colonial.py';
  return (
    <>
      {legacy && <div className="banner">This video was processed by the old standalone model. Existing metric results are excluded. <button className="btn" onClick={reprocess}>Reprocess with RT-DETR + X-CLIP</button></div>}
      {job.meta?.source_offset_s != null && <p className="muted">Review timeline starts at 0. Selected original-file interval: {job.meta.source_offset_s.toFixed(1)}–{(job.meta.source_offset_s+job.meta.selected_duration_s).toFixed(1)} seconds. Camera clock: {job.meta.clip_camera_clock || "unknown; elapsed time is used"}.</p>}
      <nav className="tabs main" aria-label="Workflow">
        <button className={view === "review" ? "on" : ""} onClick={() => setView("review")}>Review</button>
        <button className={view==="quality"?"on":""} onClick={()=>setView("quality")}>Model quality</button>
        <span className="file">{job.name}</span>
      </nav>
      {view === "quality" ? <Quality job={job} setJob={setJob}/> : view === "review"
        ? <Review key={riderId??'review'} job={job} setJob={setJob} riderId={riderId} onCalibrate={() => setView("calibrate")} />
        : <TimingSetup job={job} setJob={setJob} done={() => setView("review")} />}
    </>
  );
}
