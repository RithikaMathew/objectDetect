import {useEffect,useState} from 'react';
export default function CyclistClips(){
 const [data,setData]=useState(null),[error,setError]=useState('');
 useEffect(()=>{fetch('/api/research/cyclist-clips').then(async r=>{const v=await r.json();if(!r.ok)throw Error(v.detail||'Unable to load clips');return v;}).then(setData).catch(e=>setError(e.message));},[]);
 if(error)return <p role="alert" className="error">{error}</p>;
 if(!data)return <p>Loading known cyclist passages…</p>;
 return <section><p className="eyebrow">SAVED REVIEW EVIDENCE</p><h1>Known cyclist passages</h1><div className="btns"><a className="btn" href="#/facility-review">Review rider facilities</a><a className="btn" href="#/timing-study">Timing study · new annotations</a><a className="btn" href="#/gate-review">Earlier candidate drafts</a></div><p>Short, clean clips around previously reviewed cyclist sightings. No new model inference. Watch these to identify crossings of the yellow lines; random-frame labels are a separate detection evaluation.</p><p className="hint">The yellow lines are candidate timing boundaries. Their separation and connection to the study measurements are unconfirmed. Playback offsets below are within the existing 15-minute review clips; camera clock times are inferred.</p>
 {!data.clips.length&&<p>No completed crossing clips yet. Extraction may still be running.</p>}
 {data.clips.map(c=><article key={c.clip_id} style={{marginBottom:36}}><h2>{c.site}</h2>{c.line_visibility_review&&<p className="hint">{c.line_visibility_review.label}</p>}<p>{c.source_clip}</p><p>{c.encounter_ids.length} saved encounter{c.encounter_ids.length===1?'':'s'} · review-video offset {c.start_s.toFixed(2)}–{c.end_s.toFixed(2)} s</p><video controls preload="none" style={{width:'100%',maxWidth:960}} src={`/api/research/cyclist-clips/${data.run_id}/${c.clip_id}`} aria-label={`${c.site} cyclist crossing clip`}/><p>Saved observed portions in this short clip: {c.expected_observations.map(o=>`${(o.start_s-c.start_s).toFixed(2)}–${(o.end_s-c.start_s).toFixed(2)} s`).join('; ')}. These are not confirmed line-crossing times.</p></article>)}
 </section>;
}
