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

const methods=Object.keys(registry).filter(k=>!['manual','current','excel'].includes(k));
function Diagnostics({r,ids}){
  return ids.map(k=>{
    const d=r.diagnostics?.[k], speed=r.speeds[k];
    return <details key={k} className="queue-method">
      <summary>{registry[k].name} · {speed==null?'Missing':speed.toFixed(2)+' mph'} · {d?.confidence?d.confidence+' speed confidence':'speed confidence unavailable'}</summary>
      <p>{d?.reason||r.missing[k]||'Review saved prediction'}</p>
      {d?.assistance&&<small>{d.assistance}</small>}
      {d?.crossings?.map(c=><div key={c.line}>Line {c.line} · frame {c.frame.toFixed(2)} · {c.origin||'origin unavailable'} {c.confidence&&' · '+c.confidence} {c.basis&&' · '+c.basis} {c.stagnant_boxes>0&&' · '+c.stagnant_boxes+' stalled samples excluded'}</div>)}
      {[...new Set(Object.values(d?.notes||{}))].filter(n=>n&&n!==d.reason).map(n=><small key={n}>{n}</small>)}
      <p><b>{d?.action||'Open Speed to inspect the track.'}</b></p>
    </details>;
  });
}

export function SpeedReviewQueue({inventory,initialFilter='all'}){
  const [filter,setFilter]=useState(initialFilter);
  const [cohort,setCohort]=useState('development');
  const [decisionFilter,setDecisionFilter]=useState('all');
  const [updates,setUpdates]=useState({});
  if(!inventory?.cyclists&&!inventory?.review_only?.length)return <p>No cyclists in this selection.</p>;
  const groups=[[],[]],seen=new Set();
  for(const r of [...inventory.riders,...(inventory.review_only||[])]){
    const key=r.video_id+':'+r.track_id;
    if(seen.has(key)||(r.split==='test')!==(cohort==='holdout'))continue;
    seen.add(key);
    const decision=updates[key]||r.queue_decision;
    if(decisionFilter!=='all'&&decisionFilter!==(decision?.status||'pending'))continue;
    const missing=methods.filter(k=>!Number.isFinite(r.speeds[k]));
    const warnings=methods.filter(k=>Number.isFinite(r.speeds[k])&&(r.diagnostics?.[k]||r.unreliable.includes(registry[k].name)));
    const absent=r.speeds.current==null||missing.length>0;
    if(filter==='manual'?r.manual_mark_count>=2:filter==='current'?r.speeds.current!=null:
      filter==='missing'?!absent:filter==='warnings'?!warnings.length:!absent&&!warnings.length)continue;
    groups[absent&&filter!=='warnings'?0:1].push({r,key,decision,missing,warnings});
  }
  return <section className="results-block">
    <h2>Review Queue</h2>
    <div className="results-filters">
      <label>Rider group<select value={cohort} onChange={e=>setCohort(e.target.value)}>
        <option value="development">Development and other eligible videos</option>
        <option value="holdout">Reserved holdout</option>
      </select></label>
      <label>Issue<select value={filter} onChange={e=>setFilter(e.target.value)}>
        <option value="all">Both categories</option>
        <option value="missing">Missing Speed Estimates</option>
        <option value="warnings">Speed Predictions Need Review (including overlap)</option>
        <option value="current">Current speed missing only</option>
        <option value="manual">Incomplete manual marks</option>
      </select></label>
      <label>Review status<select value={decisionFilter} onChange={e=>setDecisionFilter(e.target.value)}>
        <option value="all">All statuses</option>
        {Object.entries(reviewLabels).map(([key,label])=><option key={key} value={key}>{label}</option>)}
      </select></label>
    </div>
    <p>{seen.size} cyclists in group · {groups[0].length+groups[1].length} shown. Missing estimates appear first with any warnings. Expand a method for evidence and next steps.</p>
    <p>Speed confidence describes trajectory support. Detector confidence measures object detection only. Neither is a probability of correct speed.</p>
    {groups.map((group,i)=>group.length>0&&<section key={i}>
      <h3>{i===0?'Missing Speed Estimates':filter==='manual'?'Incomplete manual marks':'Speed Predictions Need Review'} ({group.length})</h3>
      <div className="results-table-wrap"><table>
        <thead><tr><th>Video and cyclist</th><th>Current speed</th><th>Methods and review actions</th><th>Decision</th></tr></thead>
        <tbody>{group.map(({r,key,decision,missing,warnings})=><tr key={key}>
          <td><a href={'#/job/'+r.video_id+'?rider='+r.track_id}>{r.video_name} · cyclist #{r.track_id}</a><small>{r.video_id}</small>{r.excluded_reason&&<small>Review only · {r.excluded_reason}</small>}</td>
          <td>{r.speeds.current==null?r.missing.current:r.speeds.current.toFixed(2)+' mph'}<small>{r.manual_mark_count}/2 manual marks</small></td>
          <td><strong>{methods.length-missing.length}/{methods.length} speeds</strong> · {({available:'Calculation available',running:'Calculating',failed:'Calculation failed',ready:'Calculated',unavailable:'Calculation unavailable'})[r.live_status]||r.live_status}
            <Diagnostics r={r} ids={missing}/>
            {warnings.length>0&&<><b>Review predictions</b><Diagnostics r={r} ids={warnings}/></>}
            {!!r.assisted_methods?.length&&<small>Manual-assisted candidates · {r.assisted_methods.map(id=>registry[id].name).join(', ')}</small>}
          </td>
          <td><QueueDecision rider={r} decision={decision} onSave={decision=>setUpdates(previous=>({...previous,[key]:decision}))}/></td>
        </tr>)}</tbody>
      </table></div>
    </section>)}
  </section>;
}
