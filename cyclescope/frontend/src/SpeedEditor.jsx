import { useEffect, useState } from "react";
export default function SpeedEditor({ track, analysis, preview, save, busy, measurements=[], bind, measure, markLine, jump }) {
  const [measurement,setMeasurement]=useState('');
  const current=analysis.speeds[track.id];
  const diagnostic=analysis.speed_diagnostics?.[track.id];
  const override=current?.source==='reviewed_override'?current:null;
  const [mph,setMph]=useState(override?.median_mph??''),[reason,setReason]=useState(override?.reason||''),[notice,setNotice]=useState('');
  const computed=analysis.computed_speeds?.[track.id]?.median_mph;
  useEffect(()=>{setMph(override?.median_mph??'');setReason(override?.reason||'');},[track.id,override?.median_mph,override?.reason]);
  const persist=async restore=>{
    setNotice('');
    const ok=await save(restore?{mph:null}:{mph:Number(mph),reason:reason.trim()||'Reviewer-entered speed correction; measurement source not specified'});
    if(ok)setNotice(restore?`Restored calculated speed for object #${track.id}.`:`Saved ${Number(mph)} mph for object #${track.id}. Other objects keep their own speeds.`);
  };
  return <div className="speed-review">
    {!!track.speed_review_warnings?.length&&<div className="hint" role="status"><strong>Saved with a review warning</strong><ul>{track.speed_review_warnings.map(issue=><li key={issue.code}>{issue.message}</li>)}</ul></div>}
    <div className="speed-current"><span>Object #{track.id} speed</span><strong>{current?`${Number(current.median_mph).toFixed(1)} mph${current.equivalent_rate?' equivalent':''}`:preview?.mph!=null?`${preview.mph.toFixed(2)} mph`:['available','running'].includes(preview?.status)?'Calculating speed…':'Speed unavailable'}</strong><small>{override?'Reviewed value':current?.equivalent_rate?'Assumed zone-distance rate; actual detour distance unknown':current?.coarse_timing?'Coarse crossing estimate · missing frames bracketed':current?.source==='reviewed_gate_contacts'?'Calculated from your saved crossing times':current?.source==='manual_path_gate'?'Estimated from displayed boxes':current?.source==='mixed_gate_contacts'?'One corrected crossing and one estimated crossing':current?.source==='automatic_gate'?'Automatic yellow-line estimate · Excel zone distance':current?'Calculated from trajectory':preview?.method||analysis.speed_status?.[track.id]||'No usable timing or calibration'}</small></div>
    {current?.coarse_timing&&current.timing_bound_mph&&<p className="hint">Timing-only range: {current.timing_bound_mph[0].toFixed(1)}–{current.timing_bound_mph[1].toFixed(1)} mph. This assumes the saved distance; manual contact clicks are optional to refine timing.</p>}
    {diagnostic&&(current||preview?.mph==null)&&<p className="speed-help">{current?diagnostic.reason:diagnostic.action}</p>}
    {measure&&<div className="speed-help"><p>One click per line: select the first frame where the front tire’s ground contact touches or passes that line, then click that contact point. You can mark either line even when the detector missed its crossing.</p><div className="btns"><button className="btn" disabled={busy} onClick={measure}>{Object.keys(diagnostic?.suggested_crossings||{}).length?'Review crossing frames':'Mark two crossing frames'}</button>{[0,1].map(i=><button className="btn" key={i} disabled={busy} onClick={()=>markLine(i)}>Mark Line {i+1} crossing</button>)}</div></div>}
    {track.cls==='cyclist'&&measurements.length>0&&<div><label>Saved yellow-line timing<select aria-label="Saved yellow-line timing" value={measurement} onChange={e=>setMeasurement(e.target.value)}><option value="">Choose this same rider…</option>{measurements.map(m=><option key={m.id} value={m.id}>{m.label}</option>)}</select></label><p>Choose only the same rider you timed. This links the saved crossing speed to this ID; it uses the workbook distance and retains coarse timing limits.</p><button disabled={busy||!measurement} onClick={async()=>{if(await bind(measurement))setNotice('Saved line-timing speed for this object.');}}>Use this rider’s saved timing</button></div>}
    <details className="speed-editor"><summary>Edit this object’s speed</summary>
      <p className="muted">This value belongs only to object #{track.id}. Save before switching objects. Trajectory-based interaction metrics keep using the original motion.</p>
      <label>Speed (mph)<input aria-label="Reviewed speed mph" type="number" min="0" step=".1" value={mph} onChange={e=>{setMph(e.target.value);setNotice('');}}/></label>
      <label>Source / note (optional)<input aria-label="Speed measurement reason" value={reason} onChange={e=>setReason(e.target.value)}/></label>
      <div className="btns"><button className="btn primary" disabled={busy||mph===''||!Number.isFinite(Number(mph))||Number(mph)<0} onClick={()=>persist(false)}>{busy?'Saving…':'Save reviewed speed'}</button>{override&&<button className="btn" disabled={busy} onClick={()=>persist(true)}>Restore calculated speed</button>}</div>
      <p className="muted">Original calculation: {computed!=null?`${computed} mph`:'unavailable'}. Reviewed changes are retained in the export history.</p>
    </details>
    {notice&&<p className="save-notice" role="status">{notice}</p>}
  </div>;
}
