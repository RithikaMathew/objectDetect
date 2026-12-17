const labels={
 no_temporal_overlap:'No simultaneous observations',
 insufficient_velocity_fits:'Insufficient simultaneous motion',
 no_predicted_collision:'No predicted overlap',
 no_shared_conflict_area:'No shared area',
 shared_area_outside_window:'Shared area more than 10 s apart'
};
function Pass({info,title,jump}){
 if(!info?.screening)return null;
 const {counts:c,intervals}=info.screening;
 return <section>
   <h4>{title}</h4>
   <p>{c.vehicles_skipped} vehicles outside the time windows skipped · {c.vehicles_processed} processed · {info.pairs_evaluated} pairs tested · {info.candidate_pairs} candidates</p>
   <p>{c.without_samples} tracks without valid samples · {c.insufficient_anchors||0} tracks with insufficient anchors · {c.subjects_outside_zone} subjects outside the area · {c.outside_context||0} additional pairs beyond 10 s</p>
   <ul>{Object.entries(info.excluded_pair_reasons||{}).map(([key,n])=><li key={key}>{n} pairs · {key.split(' / ').map(k=>labels[k]||k).join(' + ')}</li>)}</ul>
   <p>{info.ttc_eligible_pairs} TTC candidates · {info.pet_eligible_pairs} PET candidates. A pair can satisfy both.</p>
   {Object.entries(intervals).map(([id,runs])=><details key={id}><summary>Cyclist #{id} · {runs.length} continuous intervals</summary>
    {runs.map(r=><button type="button" className="link" key={r.first} onClick={()=>jump(r.first)}>Frames {r.first}–{r.last} · {r.start.toFixed(2)}–{r.end.toFixed(2)} s</button>)}
   </details>)}
 </section>
}
export default function InteractionScreen({info,estimated,jump}){
 if(!info?.screening)return null;
 return <details className="interaction-screen">
  <summary>Screening and cyclist intervals</summary>
  <p>TTC looks up to 5 seconds ahead. PET checks shared space up to 10 seconds apart. Continuous runs keep separate motion fits.</p>
  <Pass title={estimated?'Reconstructed paths':'Observed positions'} info={info} jump={jump}/>
  {estimated&&<Pass title="Manual corrections" info={info.corrected_screen} jump={jump}/>}
 </details>
}

export function EmptyScreen({info,estimated}){
 if(!info)return <p>No calibrated candidates found.</p>;
 const screening=info.screening;
 const c=screening?.counts;
 const intervals=Object.values(screening?.intervals||{}).flat();
 const gap=screening?.timing?.closest_skipped_s;
 const onlyCyclists=info.pair_types?.length===1&&info.pair_types[0]==='cyclist_vehicle';
 let reason;
 if(info.status==='not_performed')reason=info.reason;
 else if(onlyCyclists&&!intervals.length&&!info.corrected_screen?.pairs_evaluated)
   reason=estimated?'No cyclist had enough usable positions for a reconstructed path.':'No cyclist had usable timestamped positions.';
 else if(c&&!c.vehicles_processed&&c.vehicles_skipped&&onlyCyclists&&!info.corrected_screen?.pairs_evaluated){
   reason=<>No vehicle observations fell within 10 seconds of a usable cyclist position. {c.vehicles_skipped} vehicle tracks skipped.
     {gap!=null&&!estimated&&<> The nearest was {gap.toFixed(2)} s away.</>}</>;
 }else if(!info.pairs_evaluated&&c?.subjects_outside_zone)reason='No eligible pair entered the selected review area.';
 else if(!info.pairs_evaluated)reason=info.status==='insufficient_evidence'?info.reason:'No eligible pairs had enough timing evidence in the selected area.';
 else reason=<>{info.pairs_evaluated} pairs checked. None showed a predicted overlap within 5 seconds or a shared area within 10 seconds.{!!info.insufficient_evidence_pairs&&' Some pairs had incomplete tracking evidence.'}</>;
 return <div className="ix-empty"><strong>{info.status==='not_performed'?'Analysis unavailable':'No candidates in this view'}</strong><p>{reason}</p>
 {intervals.length===1&&<small>Cyclist visible at {intervals[0].start.toFixed(2)}–{intervals[0].end.toFixed(2)} s.</small>}</div>;
}

function value(e,k){
 const metric=e.metrics?.[k];
 if(k==='pet'&&metric?.simultaneous_occupancy)return <span title="Simultaneous image occupancy has no sequential PET">Overlap</span>;
 const n=e.mode==='pixel_approximate'?(metric?.status==='calculated'?metric.value_s:null)
    :k==='ttc'?e.min_ttc_s:e.metrics?.sampled_occupancy_pet_s;
 return Number.isFinite(n)?n.toFixed(2)+' s':<span title={metric?.reason||'Insufficient evidence'}>—</span>;
}
export function PairTable({rows,selected,clock,open,busy,bulk,checked,toggle}){
 return <div className="ix-scroll"><table className="ix-table" aria-label="Interaction results">
  <thead><tr><th>Pair</th><th title="Playback timestamp">Time</th>
   <th><abbr title="Time to collision if current motion continues">TTC</abbr></th>
   <th><abbr title="Post-encroachment time between leaving and entering the same area">PET</abbr></th>
   <th>Review</th><th>Video</th></tr></thead>
  <tbody>{rows.map(e=>{
    const pair=(e.subject_cls==='person'?'Pedestrian':'Cyclist')+' #'+e.cyclist_id+' + '+(e.other_cls||'vehicle')+' #'+e.other_id;
    return <tr key={e.key} aria-selected={e.key===selected?.key}>
     <td>{bulk&&<input type="checkbox" aria-label={'Select interaction '+e.key} disabled={busy} checked={checked.has(e.key)} onChange={ev=>toggle(e.key,ev.target.checked)}/>}
      <span title={pair}>{e.subject_cls==='person'?'P':'C'}{e.cyclist_id}<br/>{e.other_cls||'vehicle'} {e.other_id}</span></td>
     <td>{clock(e.review_time_s??e.time_s)}</td><td>{value(e,'ttc')}</td><td>{value(e,'pet')}</td>
     <td>{e.status==='confirmed'?'Kept':e.status==='rejected'?'Dismissed':'Pending'}</td>
     <td><button className="link" disabled={busy} aria-label={'Jump to '+pair} onClick={()=>open(e)}>Jump</button></td>
    </tr>
  })}</tbody>
 </table></div>
}
