import { useMemo, useState } from 'react';
import CountComparison from './CountComparison';
import VideoStorage from './VideoStorage';

const statusLabel=j=>{
  if(j.status!=='failed'||!j.remote?.job_id)return j.status;
  if(j.remote.phase==='cancelled')return 'Stopped';
  if(j.remote.phase==='completed')return 'Results need import';
  if(j.remote.phase==='reconnecting')return 'Connection interrupted';
  return j.status;
};

export default function VideoLibrary({jobs,remove,deleting,setDeleting,removing}){
  const [query,setQuery]=useState('');
  const folders=useMemo(()=>{
    const groups=new Map();
    for(const job of jobs){const name=job.location||'Other videos';if(!groups.has(name))groups.set(name,[]);groups.get(name).push(job);}
    return [...groups].sort(([a],[b])=>a.localeCompare(b)).map(([name,videos])=>[name,videos.sort((a,b)=>(a.name||'').localeCompare(b.name||'',undefined,{numeric:true}))]);
  },[jobs]);
  const recent=[...jobs].sort((a,b)=>(b.uploaded_at||0)-(a.uploaded_at||0)).slice(0,5);
  return <section id="library" className="library-section"><div className="section-heading"><div><p className="eyebrow">YOUR WORKSPACE</p><h2>Previous videos</h2><p className="muted">Open a location folder. Finish each video review to earn the folder’s check mark.</p></div><span className="chip">{jobs.length} videos</span></div>
    <div className="filter-bar"><label>Find a location or video<input aria-label="Search video library" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Aloma, Pleasant Hill, date…"/></label><details><summary>Research review tools</summary><div className="btns">{[['cyclist-clips','Known cyclist passages'],['gate-review','Candidate crossings'],['facility-review','Rider facilities'],['pleasant-timing','Pleasant Hill timing'],['timing-line-frames','Inspect timing lines']].map(([route,label])=><a className="btn" key={route} href={`#/${route}`}>{label}</a>)}</div></details></div>
    {!!recent.length&&<section aria-label="Recent uploads" className="editor"><h3>Recent uploads</h3><p className="muted">New uploads appear here even while queued, processing, or failed. Failed uploads are retained for retry.</p><ul className="jobs">{recent.map(j=><li key={j.id}><a href={`#/job/${j.id}`}>{j.name||j.id}</a><span className={`chip status-${j.status}`}>{statusLabel(j)}</span><small>{j.location||'Other videos'}{j.remote?.job_id?` · Slurm ${j.remote.job_id}`:''}</small>{j.status==='failed'&&<><a className="btn" href={`#/job/${j.id}`}>View error / retry</a><details><summary>Why processing failed</summary><pre>{j.error||'Open this video for the saved processing error.'}</pre></details></>}</li>)}</ul></section>}
    {!jobs.length&&<p className="empty-state">No uploaded videos yet.</p>}
    {folders.map(([name,all])=>{
      const videos=all.filter(j=>`${name} ${j.name}`.toLowerCase().includes(query.toLowerCase()));if(!videos.length)return null;
      const done=all.filter(j=>j.review_complete).length,complete=done===all.length;
      return <details className="video-folder" key={name}><summary><span aria-hidden="true">📁</span><strong>{name}</strong><span className={`folder-status ${complete?'complete':'pending'}`}>{complete?'✓ All reviewed':`✕ ${all.length-done} pending`}</span><span className="muted">{done}/{all.length} reviewed</span></summary><div className="btns"><a className="btn" href={`#/location-results/${encodeURIComponent(name)}`}>Analyze reviewed videos</a><a className="btn" href={`#/location-setup/lines/${encodeURIComponent(name)}`}>Draw yellow lines</a><a className="btn" href={`#/location-setup/segments/${encodeURIComponent(name)}`}>Draw road segments</a></div><ul className="jobs">{videos.map(j=><li key={j.id}>
        <span className={`review-marker ${j.review_complete?'complete':'pending'}`} aria-label={j.review_complete?'Video reviewed':'Video review pending'}>{j.review_complete?'✓':'✕'}</span>
        <a href={`#/job/${j.id}`}>{j.name||j.id}</a><span className={`chip status-${j.status}`}>{j.research_label_only?'Research labels':statusLabel(j)}{j.processing_target==='hipergator'&&!['ready','failed'].includes(j.status)?' · GPU':''}</span><small className="muted">{j.review_complete?'Reviewed':j.status==='ready'?`${j.reviewed_objects||0}/${j.total_objects||0} objects opened · review pending`:'Not ready for review'}</small>
        <CountComparison data={j.count_comparison} compact/>
        {j.status==='ready'&&<VideoStorage id={j.id}/>}
        {deleting===j.id?<span className="btns"><button className="btn danger" disabled={removing===j.id} onClick={()=>remove(j.id)}>{removing===j.id?'Stopping and deleting…':(['queued','processing','cancelling'].includes(j.status)?'Stop processing and delete':'Delete video and results')}</button><button className="btn" disabled={removing===j.id} onClick={()=>setDeleting(null)}>Cancel</button></span>:<button className="btn quiet danger" disabled={removing===j.id} onClick={()=>setDeleting(j.id)}>Delete</button>}
      </li>)}</ul></details>;
    })}
  </section>;
}
