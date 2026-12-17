const status=(s,kind)=>({no_temporal_overlap:'Different times',insufficient_data:'Not enough observations',no_predicted_collision:'No predicted overlap',no_shared_occupancy:'No shared path area'}[s]||s.replaceAll('_',' '));
export function interactionReason(event){
 const ttc=event.metrics?.ttc?.status==='calculated'?event.metrics.ttc:event.estimated_metrics?.ttc||event.metrics?.ttc;
 const pet=event.metrics?.pet?.status==='calculated'?event.metrics.pet:event.estimated_metrics?.pet||event.metrics?.pet;
 if(ttc?.status==='calculated'&&ttc.value_s>0)return 'Paths may meet if motion continues';
 if(pet?.simultaneous_occupancy)return 'Overlapping areas in the image';
 if(pet?.status==='calculated')return 'Same area, different times';
 if(pet?.eligibility?.eligible)return 'Shared path; timing incomplete';
 return 'Possible approach; observations incomplete';
}
export default function InteractionMetrics({event,showDetails=true,onJump}){
 const review=event.review_diagnostics;const support=review?.support;
 return <div className="pad interaction-metrics"><div className="interaction-values">{['ttc','pet'].map(kind=>{const observed=event.metrics[kind];const estimated=observed.status!=='calculated'&&!!event.estimated_metrics?.[kind];const r=estimated?event.estimated_metrics[kind]:observed;const overlap=kind==='pet'&&r.simultaneous_occupancy===true;
 return <span key={kind}><strong>{kind==='ttc'?'TTC':'PET'}</strong> {estimated&&'Estimated '}{overlap?(estimated?'0.00 s · image overlap':'Image overlap'):r.status==='calculated'?`${r.value_s.toFixed(2)} s`:status(r.status,kind)}</span>;
 })}</div>
 {event.estimated_metrics?.estimate_provenance?.method==='corrected_tracker_image_timing_v1'&&<p>Estimated from manual keys and tracker-supported boxes. Check cyclist identity.</p>}
 {event.estimated_metrics&&<p className="muted">Estimated values use reconstructed image paths, not verified motion or physical distances.</p>}
 {event.metrics.ttc.status==='insufficient_data'&&event.metrics.pet.status==='insufficient_data'&&!event.estimated_metrics&&<p className="muted">The boxes show an estimated path, but reliable motion and entry/exit frames are missing. You can keep or manually flag this encounter without a timing value.</p>}
 {showDetails&&<details className="interaction-technical"><summary>Evidence & limitations{review?.flags?.length?` · ${review.flags.length} review flags`:''}</summary>
 <p>Approximate image timing. Perspective and tracking errors can make separate road users look as if they share space.</p>
 {['ttc','pet'].map(kind=>{const r=event.metrics[kind];return <div key={kind}><strong>{kind==='pet'?'Sequential PET':kind.toUpperCase()}</strong>: {r.simultaneous_occupancy?'Not applicable: simultaneous image overlap. ':''}{support?.[`${kind}_explanation`]||r.reason}{r.interval_s&&<p>Sampling interval: {r.interval_s.map(v=>v.toFixed(3)).join(' to ')} s. Geometry error is not included.</p>}{r.footprint_sensitivity_s&&<p>Footprint sensitivity (75% / 100% / 125%): {r.footprint_sensitivity_s.map(v=>v==null?'no overlap':`${v.toFixed(3)} s`).join(' / ')}. Not a confidence interval.</p>}</div>;})}
 {support?.ttc_zero_image_overlap&&<p>TTC zero means estimated image footprints already overlap. Physical collision is not verified.</p>}
 {Object.entries(support?.anchors||{}).map(([kind,a])=><p key={kind}>{kind.toUpperCase()} evidence: frame {a.frame} · {a.time_s.toFixed(3)} s (source frame {a.source_frame}). {onJump&&<button className="link" onClick={()=>onJump(a.frame)}>Show {kind.toUpperCase()} evidence</button>}{a.predicted_overlap_time_s!=null&&<> Predicted overlap time: {a.predicted_overlap_time_s.toFixed(3)} s.</>}</p>)}
 {support?.tracks?.map(t=><p key={t.id}>#{t.id}: {t.observed_points} observed points · {t.continuous_runs} runs · {t.missing_frames} missing frames · {t.velocity_fits} velocity fits. {t.median_frame_interval_s!=null&&<>Typical frame interval {t.median_frame_interval_s.toFixed(4)} s.</>}</p>)}
 {review?.pet?.episodes?.map((span,i)=><p key={i}>Observed overlap span: {span.observed_span_s.toFixed(3)} s. {span.duration_bounds_s?`Sampling duration bounds: ${span.duration_bounds_s.map(v=>v.toFixed(3)).join(' to ')} s.`:'Full duration unknown: entry/exit observations missing.'}</p>)}
 {review?.flags?.map((f,i)=><p key={i}><strong>{({possible_cross_class_duplicate:'Possible duplicate / class confusion',possible_fragmented_id:'Possible split ID',possible_duplicate_id:'Possible duplicate ID',multiple_vehicle_neighborhood:'Several vehicle pairings',low_image_motion_vehicle:'Possibly stopped vehicle'})[f.code]||f.code}</strong>{f.ids&&<> · {f.ids.map(id=>`#${id}`).join(', ')}</>}<br/>{f.reason}{f.gap_s!=null&&<> Gap {f.gap_s.toFixed(3)} s; separation {f.separation_px.toFixed(1)} px; screening limit {f.threshold_px.toFixed(1)} px.</>}</p>)}
 {event.estimated_metrics&&<details><summary>Estimated path calculation</summary><pre>{JSON.stringify(event.estimated_metrics,null,2)}</pre></details>}
 <p>Calculation: {event.calculation_version||'Legacy saved result (version not recorded)'}. Review diagnostics: v2.</p><details><summary>Original metric provenance</summary><pre>{JSON.stringify(event.metrics,null,2)}</pre></details>
 </details>}
 </div>;
}
