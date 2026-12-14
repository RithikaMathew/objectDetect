import {useRef,useState} from 'react';
import {api} from './api';
import registry from '../../config/speed_methodologies.json';

const reviewLabels={pending:'Pending',reviewed:'✓ Reviewed',no_speed:'No measurable speed'};

function QueueDecision({rider,decision,onSave}){
  const [status,setStatus]=useState(decision?.status||'pending');
  const [note,setNote]=useState(decision?.note||'');
  const [saving,setSaving]=useState(false);
  const [error,setError]=useState('');
  const writes=useRef(Promise.resolve());
  const timer=useRef(null);
  const lastRequested=useRef({status:decision?.status||'pending',note:decision?.note||''});

  function save(nextStatus,nextNote){
    clearTimeout(timer.current);
    const next={status:nextStatus,note:nextNote.trim()};
    if(next.status===lastRequested.current?.status&&next.note===lastRequested.current?.note)return;
    lastRequested.current=next;
    setError('');
    setSaving(true);
    writes.current=writes.current.then(async()=>{
      try{
        const saved=await api.setSpeedQueueDecision(rider.video_id,rider.track_id,next);
        if(lastRequested.current===next){
          onSave(saved);
          setSaving(false);
        }
      }catch(err){
        if(lastRequested.current===next){
          lastRequested.current=null;
          setError(`Could not save. ${err.message}`);
          setSaving(false);
        }
      }
    });
  }
  return <details className="queue-decision">
    <summary>{reviewLabels[decision?.status||'pending']}</summary>
    {decision?.note&&<p>{decision.note}</p>}
    <div>
      <label className="field">Review decision<select value={status} onChange={e=>{setStatus(e.target.value);save(e.target.value,note);}}>
        {Object.entries(reviewLabels).map(([key,label])=><option value={key} key={key}>{label}</option>)}
      </select></label>
      <label className="field">Reason (optional)<textarea maxLength={500} rows={2} value={note}
        placeholder="Cyclist turned before Line 2" onBlur={()=>save(status,note)} onChange={e=>{
          const text=e.target.value;
          setNote(text);
          clearTimeout(timer.current);
          timer.current=setTimeout(()=>save(status,text),500);
        }}/></label>
      <small role="status">{saving?'Saving…':decision?.status!=='pending'&&decision?'Saved':'Saves automatically'}</small>
      {error&&<p role="alert">{error} <button className="link" type="button" onClick={()=>save(status,note)}>Retry</button></p>}
    </div>
  </details>;
}

export function SpeedReviewQueue({inventory,initialFilter='manual'}){
  const [filter,setFilter]=useState(initialFilter);
  const [cohort,setCohort]=useState('development');
  const [decisionFilter,setDecisionFilter]=useState('all');
  const [updates,setUpdates]=useState({});
  const decisionFor=r=>updates[`${r.video_id}:${r.track_id}`]||r.queue_decision;
  if(!inventory?.cyclists)return <p>No cyclists in this selection.</p>;
  const matching=inventory.riders.filter(r=>(r.split==='test')===(cohort==='holdout')).flatMap(r=>{
    const reason=filter==='manual'?(r.manual_mark_count<2?`${r.manual_mark_count} of 2 manual crossing marks saved.`:null):
      filter==='crossing'?r.missing_crossing.join(', '):
      filter==='unreliable'?r.unreliable.join(', '):r.missing[filter];
    const decision=decisionFor(r);
    const status=decision?.status||'pending';
    if(decisionFilter!=='all'&&decisionFilter!==status)return [];
    return reason||(decisionFilter===status&&status!=='pending')?[{...r,reason,decision}]:[];
  });
  return <section className="results-block">
    <h2>Review Queue</h2>
    <div className="results-filters">
      <label>Rider group<select value={cohort} onChange={e=>setCohort(e.target.value)}>
        <option value="development">Development and other eligible videos</option>
        <option value="holdout">Reserved holdout</option>
      </select></label>
      <label>Issue<select value={filter} onChange={e=>setFilter(e.target.value)}>
        <option value="current">Missing {registry.current.name}</option>
        <option value="manual">Missing manual crossing marks</option>
        <option value="crossing">Missing second crossing</option>
        <option value="unreliable">Speed prediction needs review</option>
      </select></label>
      <label>Review status<select value={decisionFilter} onChange={e=>setDecisionFilter(e.target.value)}>
        <option value="all">All statuses</option>
        {Object.entries(reviewLabels).map(([key,label])=><option key={key} value={key}>{label}</option>)}
      </select></label>
    </div>
    <p>Review decisions record your findings. Automatic coverage still shows which methods returned a speed.</p>
    <p>{matching.length} cyclists{cohort==='holdout'?' · reserved results remain sealed for selection':''}</p>
    {matching.length>0&&<div className="results-table-wrap"><table>
      <thead><tr><th>Video and cyclist</th><th>{registry.current.name}</th><th>Review action</th><th>Decision</th></tr></thead>
      <tbody>{matching.map(r=>{
        const link=`#/job/${r.video_id}?rider=${r.track_id}`;
        const key=`${r.video_id}:${r.track_id}`;
        return <tr key={link}>
          <td><a href={link}>{r.video_name} · cyclist #{r.track_id}</a><small>{r.video_id}</small>
            </td>
          <td>{r.speeds.current==null?'—':`${r.speeds.current.toFixed(2)} mph`}</td>
          <td>{r.reason}
            {!!r.assisted_methods?.length&&<small>Manual-assisted candidates: {r.assisted_methods.map(id=>registry[id].name).join(', ')}</small>}
            {filter==='crossing'&&r.crossing_details?.length>0&&<details>
              <summary>Why methods are missing speed</summary>
              <ul>{r.crossing_details.map(m=><li key={m.name}><strong>{m.name}</strong> · {m.count}/2 crossings. {m.reason}</li>)}</ul>
            </details>}
          </td>
          <td><QueueDecision rider={r} decision={r.decision} onSave={decision=>setUpdates(previous=>({...previous,[key]:decision}))}/></td>
        </tr>;
      })}</tbody>
    </table></div>}
  </section>;
}
