import {useEffect,useState} from 'react';
import {api} from './api';
export function InspectionFrames({id}){
 const [session,setSession]=useState(null),[index,setIndex]=useState(0),[error,setError]=useState('');
 useEffect(()=>{api.independentList(id).then(async rows=>{if(!rows.length)throw Error('No inspection images found');setSession(await api.independentGet(id,rows[0].id));}).catch(e=>setError(e.message));},[id]);
 if(error)return <p role="alert" className="error">{error}</p>;
 if(!session)return <p>Loading inspection frames…</p>;
 const d=session.design,image=d.frames[index],source=d.source;
 return <section><a href="#/timing-line-frames">All five inspection locations</a><h2>Independent labels · timing-line inspection</h2><p>Inspect these clean images for yellow timing lines. No object labels are required. This purposeful sample is separate from the frozen detection evaluation.</p><p className="hint"><strong>{source.year} · {source.camera}</strong><br/>{source.study_correspondence}</p><div className="toolbar"><button disabled={index===0} onClick={()=>setIndex(i=>i-1)}>Previous image</button><strong>Image {index+1}/{d.frames.length}</strong><button disabled={index===d.frames.length-1} onClick={()=>setIndex(i=>i+1)}>Next image</button></div><p>{image.source_offset_s==null?'Original archived camera image; exact frame time unverified':`Requested playback offset: ${image.source_offset_s} seconds in the source hourly video`}</p><img src={`/api/jobs/${id}/independent/${d.id}/frames/${image.frame}.png`} alt={`${source.camera} timing-line inspection image ${index+1}`} style={{width:'100%',maxWidth:1200}}/><p>The presence of markings does not establish their separation or match them to the speed workbook.</p></section>;
}
export default function TimingLineFrames(){
 const [data,setData]=useState(null),[error,setError]=useState('');
 useEffect(()=>{fetch('/api/research/timing-line-frames').then(async r=>{const v=await r.json();if(!r.ok)throw Error(v.detail||'Unable to load inspection images');return v;}).then(setData).catch(e=>setError(e.message));},[]);
 if(error)return <p className="error" role="alert">{error}</p>;
 if(!data)return <p>Loading timing-line inspection locations…</p>;
 return <section><h1>Timing-line inspection · five locations</h1><p>Clean camera frames for checking whether yellow timing lines are visible. These images are separate from the frozen independent detection sample. Open a view to see its available images; no object labeling is required.</p>{!data.entries.length&&<p>Inspection images are not available yet.</p>}{data.entries.map(r=><article key={r.job_id} style={{marginBottom:32}}><h2>{r.site} · {r.camera}</h2>{r.line_visibility_review&&<p className="hint">{r.line_visibility_review.label}</p>}<p className="hint"><strong>{r.year}</strong> · {r.study_correspondence}</p><a className="btn" href={`#/job/${r.job_id}`}>Open inspection frames</a><a href={`#/job/${r.job_id}`}><img src={`/api/jobs/${r.job_id}/independent/${r.session_id}/frames/${r.images[0].frame}.png`} alt={`${r.camera} inspection preview`} loading="lazy" style={{display:'block',width:'100%',maxWidth:900,marginTop:12}}/></a></article>)}</section>;
}
