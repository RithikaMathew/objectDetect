import { useEffect, useLayoutEffect, useState } from "react";
import { api } from "./api";
import UploadVideos from "./UploadVideos";
import VideoLibrary from "./VideoLibrary";
import MappedSites from "./MappedSites";
const number=v=>v==null||v===''?'—':Number(v).toLocaleString(undefined,{maximumFractionDigits:2});

export default function Home(){
  const [jobs,setJobs]=useState([]),[data,setData]=useState(null),[err,setErr]=useState('');
  const [countsOnly,setCountsOnly]=useState(false),[refsOnly,setRefsOnly]=useState(false),[query,setQuery]=useState('');
  const [year,setYear]=useState('all'),[site,setSite]=useState('all'),[deleting,setDeleting]=useState(null),[removing,setRemoving]=useState(null);
  const [evidenceView,setEvidenceView]=useState('recordings');
  const [recording,setRecording]=useState(''),[date,setDate]=useState('');
  useEffect(()=>{let stop=false,timer;const refresh=async()=>{try{const rows=await api.list();if(!stop)setJobs(rows);}catch(e){if(!stop)setErr(e.message);}if(!stop)timer=setTimeout(refresh,5000);};refresh();api.dashboard().then(setData).catch(e=>setErr(e.message));return()=>{stop=true;clearTimeout(timer);};},[]);
  useLayoutEffect(()=>{if(data && ['#analyze','#library'].includes(location.hash)) document.getElementById(location.hash.slice(1))?.scrollIntoView({block:'start'});},[Boolean(data)]);
  const rows=(data?.rows||[]).filter(r=>(year==='all'||r.years.includes(year)||(year==='unknown'&&!r.years.length))&&(site==='all'||r.location===site||r.study_sites.includes(site))&&(!countsOnly||r.bicycles!=null)&&(!refsOnly||r.references?.length)&&[r.location,r.device,...r.study_sites].join(' ').toLowerCase().includes(query.toLowerCase()));
  const sessions=(data?.sessions||[]).filter(s=>`${s.collection}|${s.location}|${s.device}`===recording),selected=sessions.find(s=>s.date===date);
  const recordings=[...new Map((data?.sessions||[]).map(s=>[`${s.collection}|${s.location}|${s.device}`,s])).entries()];
  const remove=async id=>{setRemoving(id);setErr('');try{await api.remove(id);setJobs(j=>j.filter(x=>x.id!==id));setDeleting(null);}catch(e){setErr(e.message);}finally{setRemoving(null);}};
  const speed=(r,field,sample)=>r.speeds.length?r.speeds.map(s=><div key={s.camera} title={`${s.camera}; ${s.clips} selected clips (${s.minutes} minutes)`}>{number(s[field])}<small className="sample">n={s[sample]||0}</small></div>):<span className="empty-value" title="No same-video speed comparison returned">—</span>;
  return <div className="home">
    <section className="overview-hero"><div><p className="eyebrow">THE RECORDING LIBRARY</p><h1>Recording overview</h1><p className="lede">Explore the archive. Find the evidence. Review what matters.</p></div><a className="btn primary" href="#analyze">＋ Analyze videos</a></section>
    <div className="stats">
      <div title="Distinct location/view names in the filtered table. Repeated devices and years count once; unverified aliases remain separate."><span>Unique locations</span><strong>{data?new Set(rows.map(r=>r.location.trim().toLowerCase()).filter(Boolean)).size:'—'}</strong><small>Distinct location/view names · current filters</small></div>
      <div><span>Measured playback hours</span><strong>{number(rows.reduce((n,r)=>n+(r.hours||0),0))}</strong><small>Summed file duration</small></div>
      <div><span>Inventoried videos</span><strong>{number(rows.reduce((n,r)=>n+(r.videos||0),0))}</strong><small>{new Set(rows.flatMap(r=>r.years)).size} recording years in this view</small></div>
      <div><span>Available study bicycle counts</span><strong>{number(rows.reduce((n,r)=>n+(r.bicycles||0),0))}</strong><small>Missing counts are excluded</small></div>
      <div><span>Speed-reference locations</span><strong>{new Set(rows.flatMap(r=>(r.references||[]).map(s=>s.location))).size}</strong><small>{data?.references?.length||0} workbook locations · {data?data.rows.reduce((n,r)=>n+r.speeds.length,0):0} clip comparisons overall</small></div>
    </div>
    <section className="archive-section">
      <div className="section-heading"><div><p className="eyebrow">SOURCE-BACKED DATA</p><h2>Archive and study evidence</h2></div><span className="chip">{evidenceView==='sites'?`${data?.mapped_sites?.named_sites??'—'} mapped sites`:`${rows.length} recording entries`}</span></div>
      <div className="evidence-switch" aria-label="Study evidence views"><button className="btn" aria-pressed={evidenceView==='recordings'} onClick={()=>setEvidenceView('recordings')}>Recordings &amp; video evidence</button><button className="btn" aria-pressed={evidenceView==='sites'} onClick={()=>setEvidenceView('sites')}>Mapped study sites {data?.mapped_sites?.named_sites ? `(${data.mapped_sites.named_sites})` : ''}</button></div>
      <p className="evidence-explanation">Recording entries group archive evidence by collection, location/view and device, and include study-only rows. Mapped sites are geographic records from a separate inventory. Several recording entries may relate to one site; the two inventories have different coverage and are not a verified one-to-one match.</p>
      {evidenceView==='sites'?<MappedSites data={data?.mapped_sites}/>:<>
      <div className="filter-bar">
        <label className="search-field"><span>Search</span><input aria-label="Search locations" placeholder="Location, study name or device…" value={query} onChange={e=>setQuery(e.target.value)}/></label>
        <label>Year<select aria-label="Year" value={year} onChange={e=>setYear(e.target.value)}><option value="all">All years</option>{[...new Set(data?.rows.flatMap(r=>r.years))].sort().map(y=><option key={y}>{y}</option>)}<option value="unknown">Year not established</option></select></label>
        <label>Location<select aria-label="Location" value={site} onChange={e=>setSite(e.target.value)}><option value="all">All locations</option>{[...new Set(data?.rows.flatMap(r=>[r.location,...r.study_sites]))].sort().map(s=><option key={s}>{s}</option>)}</select></label>
        <div className="filter-checks"><label className="check"><input type="checkbox" checked={countsOnly} onChange={e=>setCountsOnly(e.target.checked)}/> Only locations with bicycle counts</label><label className="check"><input type="checkbox" checked={refsOnly} onChange={e=>setRefsOnly(e.target.checked)}/> With speed references</label></div>
      </div>
      <div className="table-caption"><span>— Unavailable, never zero.</span><span>Workbook means and clip estimates have different coverage; they are not matched speed-accuracy results.</span></div>
      {!data?<p className="pad" role="status">Loading repository statistics…</p>:<div className="dashboard-table"><table><thead><tr><th>Location / view</th><th>Years / dates</th><th>Device</th><th>Videos</th><th>Hours</th><th>Study bicycles</th><th>Workbook mph (n)</th><th>Automatic mph (n)</th><th>Manual mph (n)</th><th>Evidence / coverage</th></tr></thead><tbody>{rows.map(r=><tr key={r.id}>
        <td><strong>{r.location}</strong><small className="facility">{r.collection}</small>{r.study_sites.length>0&&<small className="aliases">Study: {r.study_sites.join(' / ')}</small>}</td>
        <td>{r.years.join(', ')||'Unknown'}<small className="facility">{r.dates.join(', ')||'Exact dates unavailable'}</small></td><td><code>{r.device||'—'}</code></td><td>{number(r.videos)}</td><td>{number(r.hours)}</td>
        <td>{number(r.bicycles)}<small className="facility">{Object.entries(r.facilities).map(([k,v])=>`${k.replaceAll('_',' ')}: ${v}`).join(' · ')}</small></td>
        <td>{r.references?.length?r.references.map(ref=><div key={ref.location} title={`${ref.location}; workbook timing converted from feet/seconds to mph; camera association is a candidate alias.`}>{number(ref.mean_mph)}<small className="sample">n={ref.sample} · {ref.location}<br/>Candidate camera link</small></div>):<span className="empty-value">—</span>}</td>
        <td>{speed(r,'automatic_mean_mph','automatic_speed_sample')}</td><td>{speed(r,'manual_mean_mph','manual_speed_sample')}</td>
        <td className="coverage-notes"><details><summary>View evidence</summary>{r.speeds.map(s=><p key={s.camera}>{s.camera}: {s.clips} selected clips · {s.minutes} min. Study comparison used {s.study_mean_mph} mph (n={s.study_speed_sample}); its source conversion differs slightly from the exact-unit workbook mean.</p>)}{r.references?.map(ref=><p key={ref.location}>Workbook: {ref.location}; {ref.sample} records. Camera association: candidate alias, unverified. No matched-person accuracy claim.</p>)}<p>{r.notes.join(' ')}</p><p>Hours cover the entire archive group. Multi-year totals are combined where per-year durations were not returned.</p></details></td>
      </tr>)}</tbody></table>{!rows.length&&<p className="empty-state">No groups match these filters. Try another year or clear the filters.</p>}</div>}
      </>}
    </section>
    {data&&<details className="provenance-card"><summary>About these sources and location names</summary><p>Inventory names are preserved exactly. BL, NBL and SW are folder labels; study-camera names appear beneath them. Devices and view folders remain separate, even when street names repeat. Associations between a workbook street and a camera are candidate aliases and may need visual verification.</p><p>Hours and video counts come from the completed archive audit. Workbook speed references exist for {data.references?.length} locations; only nine have the saved same-video comparison. Silver Star has references but no mapped recording. Source files support these values; the original remote videos have not been independently remeasured here.</p><details><summary>Technical source files and fingerprints</summary>{data.source_manifest?.map(s=><p className="source-record" key={s.path}>{s.path}<br/>SHA-256: {s.sha256}</p>)}</details></details>}
    <section id="analyze" className="analyze-section"><div className="section-heading"><div><p className="eyebrow">START A REVIEW</p><h2>Analyze a video</h2><p className="muted">Choose your clips. Keep the original evidence.</p></div><span className="chip">RT-DETR + X-CLIP</span></div>
      <details className="recording-context"><summary>Associate with a known archive recording (optional)</summary><p>Archive entries are an inventory, not locally downloaded video. Select a session for context, then choose its local file below.</p><div className="toolbar"><label className="field">Available recording<select aria-label="Available recording" value={recording} onChange={e=>{setRecording(e.target.value);setDate('');}}><option value="">Choose a recording, or upload another video</option>{recordings.map(([key,s])=><option key={key} value={key}>{s.location} · {s.device} · {s.collection}</option>)}</select></label><label className="field">Available date<select aria-label="Available date" value={date} disabled={!recording} onChange={e=>setDate(e.target.value)}><option value="">Choose a date</option>{sessions.map(s=><option key={s.date} value={s.date}>{s.date} · {s.listed_files} listed video files</option>)}</select></label></div></details>
      {selected&&<p className="hint">{selected.location} · {selected.device} · {selected.date}. {selected.listed_files} files appear in the saved listing.</p>}
      <UploadVideos jobs={jobs} recordingLabel={selected?`Archive context: ${selected.location}, ${selected.date}.`:''} onQueued={()=>api.list().then(setJobs).catch(e=>setErr(e.message))}/>
    </section>
    {err&&<p className="error" role="alert">{err}</p>}
    <VideoLibrary jobs={jobs} remove={remove} deleting={deleting} setDeleting={setDeleting} removing={removing}/>
  </div>;
}
