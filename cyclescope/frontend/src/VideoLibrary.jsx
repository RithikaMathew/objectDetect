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
  const [openFolders,setOpenFolders]=useState({});
  const folders=useMemo(()=>{
    const groups=new Map();
    for(const job of jobs){const name=job.location;if(!name||name==='Other videos')continue;if(!groups.has(name))groups.set(name,[]);groups.get(name).push(job);}
    return [...groups].sort(([a],[b])=>a.localeCompare(b)).map(([name,videos])=>[name,videos.sort((a,b)=>(a.name||'').localeCompare(b.name||'',undefined,{numeric:true}))]);
  },[jobs]);
  const unfiled=jobs.filter(j=>(!j.location||j.location==='Other videos')&&(j.name||j.id).toLowerCase().includes(query.toLowerCase()))
    .sort((a,b)=>(b.modified_at??b.uploaded_at??0)-(a.modified_at??a.uploaded_at??0));
  const renderVideo=j=><li key={j.id}>
        <span className={`review-marker ${j.review_complete&&!j.invalid_mark_review_pending?'complete':'pending'}`} title={j.invalid_mark_review_pending?'Invalid mark removed, re-review needed':undefined} aria-label={j.invalid_mark_review_pending?'Invalid mark removed, re-review needed':j.review_complete?'Video reviewed':'Video review pending'}>{j.review_complete&&!j.invalid_mark_review_pending?'✓':'✕'}</span>
        <a href={`#/job/${j.id}`}>{j.name||j.id}</a><span className={`chip status-${j.status}`}>{j.research_label_only?'Research labels':statusLabel(j)}{j.processing_target==='hipergator'&&!['ready','failed'].includes(j.status)?' · GPU':''}</span><small className="muted">{j.review_complete?'Reviewed':j.status==='ready'?`${j.reviewed_objects||0}/${j.total_objects||0} objects opened · review pending`:'Not ready for review'}</small>
        <CountComparison data={j.count_comparison} compact/>
        {j.status==='ready'&&<VideoStorage id={j.id}/>}
        {deleting===j.id?<span className="btns"><button className="btn danger" disabled={removing===j.id} onClick={()=>remove(j.id)}>{removing===j.id?'Stopping and deleting…':(['queued','processing','cancelling'].includes(j.status)?'Stop processing and delete':'Delete video and results')}</button><button className="btn" disabled={removing===j.id} onClick={()=>setDeleting(null)}>Cancel</button></span>:<button className="btn quiet danger" disabled={removing===j.id} onClick={()=>setDeleting(j.id)}>Delete</button>}
      </li>;
  return <section id="library" className="library-section"><div className="section-heading"><div><p className="eyebrow">YOUR WORKSPACE</p><h2>Previous videos</h2><p className="muted">Open a location folder. Finish each video review to earn the folder’s check mark.</p></div><span className="chip">{jobs.length} videos</span></div>
    <div className="filter-bar"><label>Find a location or video<input aria-label="Search video library" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Aloma, Pleasant Hill, date…"/></label></div>
    {!jobs.length&&<p className="empty-state">No uploaded videos yet.</p>}
    {!!unfiled.length&&<ul className="jobs">{unfiled.map(renderVideo)}</ul>}
    {folders.map(([name,all])=>{
      const videos=all.filter(j=>`${name} ${j.name}`.toLowerCase().includes(query.toLowerCase()));if(!videos.length)return null;
      const done=all.filter(j=>j.review_complete).length,complete=done===all.length;
      return <details className="video-folder" key={name} onToggle={e=>{const open=e.currentTarget.open;setOpenFolders(previous=>previous[name]===open?previous:{...previous,[name]:open});}}><summary><span aria-hidden="true">📁</span><strong>{name}</strong><span className={`folder-status ${complete?'complete':'pending'}`}>{complete?'✓ All reviewed':`✕ ${all.length-done} pending`}</span><span className="muted">{done}/{all.length} reviewed</span></summary><div className="btns"><a className="btn" href={`#/location-results/${encodeURIComponent(name)}`}>Analyze reviewed videos</a><a className="btn" href={`#/location-setup/lines/${encodeURIComponent(name)}`}>Draw Yellow Lines &amp; Homography</a><a className="btn" href={`#/location-setup/segments/${encodeURIComponent(name)}`}>Draw road segments</a></div>{openFolders[name]&&<ul className="jobs">{videos.map(renderVideo)}</ul>}</details>;
    })}
  </section>;
}
