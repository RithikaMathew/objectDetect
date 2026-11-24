import { useEffect, useMemo, useState } from "react";
import Stage from "./Stage";
import SpeedEditor from "./SpeedEditor";
import CountComparison from "./CountComparison";
import { drawTimingLines, drawContact } from "./timingOverlay";
import { api } from "./api";

export const COLORS = { cyclist: "#FFB000", person: "#3DDC97", car: "#4FA3FF", truck: "#8E7CFF", bus: "#D17CFF", motorcycle: "#FF6B6B" };
const CLASSES = Object.keys(COLORS);
const speedEligible=t=>!!t&&["cyclist","car","truck","bus","motorcycle","vehicle","other_vehicle"].includes(t.cls);
const CONTACTS=[['0_crossing','Line 1 · front-wheel crossing'],['1_crossing','Line 2 · front-wheel crossing']];
const interactionStatus=(status,kind)=>({no_temporal_overlap:'No temporal overlap',insufficient_data:kind==='pet'?'Insufficient entry/exit observations':'Insufficient observations or velocity fits',no_predicted_collision:'No predicted collision',no_shared_occupancy:'No shared conflict area'}[status]||status.replaceAll('_',' '));
const clock = (s) => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;

export default function Review({ job, setJob, onCalibrate }) {
  const { tracks, analysis, meta } = job;
  const [autoReview,setAutoReview]=useState(true),[mergeTarget,setMergeTarget]=useState(''),[measurements,setMeasurements]=useState([]);
  useEffect(()=>{api.timings(job.id).then(setMeasurements).catch(()=>setMeasurements([]));},[job.id]);
  const [eventKey, setEventKey] = useState(null);
  const [tab, setTab] = useState("objects");
  const [objectTool,setObjectTool]=useState("review");
  const [sel, setSel] = useState(null);
  useEffect(()=>setMergeTarget(''),[sel]);
  const [mode, setMode] = useState("view");
  const [contactPhase,setContactPhase]=useState(0);
  const [showTimingLines,setShowTimingLines]=useState(false);
  const [lastContact,setLastContact]=useState(null);
  const [extend, setExtend] = useState(false);
  const [autoTrack,setAutoTrack]=useState(true),[trackSeconds,setTrackSeconds]=useState(10);
  const [saving, setSaving] = useState(false);
  const [newCls, setNewCls] = useState("cyclist");
  const [showHidden, setShowHidden] = useState(false);
  const [classFilter,setClassFilter]=useState(["cyclist"]);
  const [seekTo, setSeekTo] = useState(null);
  const [err, setErr] = useState("");

  const byId = useMemo(() => new Map(tracks.map((t) => [t.id, t])), [tracks]);
  const boxes = useMemo(() => new Map(tracks.map((t) => [t.id, new Map(t.boxes.map((b) => [b[0], b]))])), [tracks]);
  const hidden = (t) => t.deleted || t.suppressed;
  const shown = (t) => (showHidden || !hidden(t)) && classFilter.includes(t.cls);
  const events = analysis.events.filter((e) => e.status !== "rejected");
  const selectedEvent = analysis.events.find(e => e.key === eventKey) || analysis.events[0];
  const jump = (frame) => setSeekTo({ frame, n: Math.random() });
  const run = async (p) => { setSaving(true); try { setErr(""); setJob(await p); return true; } catch (e) { setErr(e.message); return false; } finally { setSaving(false); } };
  const t = sel != null ? byId.get(sel) : null;
  useEffect(()=>{if(t&&!speedEligible(t)&&objectTool==='speed'){setObjectTool('review');setMode('view');}},[t?.cls,objectTool]);
  const hasSavedContacts=speedEligible(t)&&CONTACTS.some(([key])=>t?.speed_contacts?.[key]);
  const timingVisible=mode==='contact'||showTimingLines||hasSavedContacts||(tab==='objects'&&objectTool==='speed'&&!!t);
  const reviewContact=index=>{
    setContactPhase(index);setMode('contact');setShowTimingLines(true);setLastContact(null);
    const saved=t?.speed_contacts?.[CONTACTS[index][0]];
    if(saved)jump(saved.frame);
  };
  const selectTrack=id=>{if(saving)return;if(mode==='contact'&&id!==sel)setMode('view');setSel(id);if(id!=null){setTab('objects');const track=byId.get(id);if(autoReview&&!track.reviewed)run(api.patchTrack(job.id,id,{reviewed:true,review_method:'opened_auto'}));}};

  const render = (ctx, frame, sx, sy) => {
    ctx.font = "600 12px IBM Plex Sans, sans-serif"; ctx.textBaseline = "top";
    const zone=analysis.pixel_interactions?.zone?.polygon_px;
    if(tab==='events'&&zone?.length){ctx.save();ctx.beginPath();zone.forEach(([x,y],i)=>i?ctx.lineTo(x*sx,y*sy):ctx.moveTo(x*sx,y*sy));ctx.closePath();ctx.fillStyle='#8461cc18';ctx.fill();ctx.strokeStyle='#8461cc';ctx.lineWidth=2;ctx.stroke();ctx.restore();}

    for (const tr of tracks) {
      const b = shown(tr) && boxes.get(tr.id).get(frame);
      if (!b) continue;
      const col = COLORS[tr.cls], off = hidden(tr), x = b[1] * sx, y = b[2] * sy;
      ctx.globalAlpha = off ? 0.4 : 1; ctx.setLineDash(off ? [5, 4] : []);
      ctx.strokeStyle = col; ctx.lineWidth = tr.id === sel ? 4 : 2;
      ctx.strokeRect(x, y, (b[3] - b[1]) * sx, (b[4] - b[2]) * sy);
      const label = `#${tr.id} ${tr.cls}${tr.source === "manual" ? " (manual)" : ""}`;
      ctx.fillStyle = col; ctx.fillRect(x, y - 18, ctx.measureText(label).width + 8, 18);
      ctx.fillStyle = "#111"; ctx.fillText(label, x + 4, y - 15);
    }
    ctx.globalAlpha = 1; ctx.setLineDash([]);
    if(timingVisible&&job.timing_gate){
      drawTimingLines(ctx,job.timing_gate.lines,sx,sy,meta.width,meta.height,mode==='contact'?contactPhase:null);
      Object.entries(t?.speed_contacts||{}).filter(([key,c])=>key.endsWith('_crossing')&&c.frame===frame).forEach(([key,c])=>{
        drawContact(ctx,c.point,sx,sy,`Line ${Number(key[0])+1} ${key.endsWith('crossing')?'crossing':key.endsWith('before')?'before':'after'} · saved`);
      });
      if(lastContact?.trackId===sel&&lastContact.frame===frame&&lastContact.status!=='saved'){
        drawContact(ctx,lastContact.point,sx,sy,`Line ${lastContact.line+1} ${lastContact.side} · ${lastContact.status}`);
      }
    }

  };

  const pick = ([x, y], frame) => {
    if(mode==='contact'&&t&&!saving){
      const [key]=CONTACTS[contactPhase];const [line,side]=key.split('_');
      const marker={trackId:t.id,line:Number(line),side,frame,point:[x,y],status:'saving'};
      setLastContact(marker);
      run(api.speedContact(job.id,t.id,{line:Number(line),side,frame,point:[x,y]})).then(ok=>{
        setLastContact({...marker,status:ok?'saved':'not saved'});
        if(ok)setContactPhase(p=>Math.min(1,p+1));
      });return;
    }

    let best = null, area = Infinity;
    for (const tr of tracks) {
      const b = shown(tr) && boxes.get(tr.id).get(frame);
      if (!b || x < b[1] || x > b[3] || y < b[2] || y > b[4]) continue;
      const a = (b[3] - b[1]) * (b[4] - b[2]);
      if (a < area) { area = a; best = tr.id; }
    }
    selectTrack(best);
    if (best != null) setTab("objects");
  };

  const onBox = (box, frame) => {
    if (saving) return;
    if (extend && t && t.source === "manual") return run(api.addKeyframe(job.id, t.id, { frame, box, track_forward_seconds:autoTrack?trackSeconds:0 }));
    const previous=new Set(tracks.map(t=>t.id));setSaving(true);setErr('');
    api.addTrack(job.id,{cls:newCls,frame,box,track_forward_seconds:autoTrack?trackSeconds:0})
      .then(next=>{setJob(next);setSel(next.tracks.find(t=>!previous.has(t.id))?.id??null);setMode('view');})
      .catch(e=>setErr(e.message)).finally(()=>setSaving(false));
  };

  return (
    <div className="split">
      <div>
        {!job.timing_gate && <div className="banner">To estimate crossing speeds, mark the two timing lines once for this camera. <button className="link" onClick={onCalibrate}>Set timing lines</button></div>}
        <CountComparison data={analysis.count_comparison}/>
        <div className="video-review-status"><span>{job.review_completion?'✓ Video review finished':'✕ Video review pending'}</span><button className="btn" disabled={saving} onClick={()=>run(api.completeReview(job.id,!job.review_completion))}>{job.review_completion?'Reopen video review':'Finish video review'}</button><small>Review scope: cyclists and pedestrians, including missed and incorrect objects. Later corrections reopen the review.</small></div>
        <div className="toolbar">
          <div className="seg" role="group" aria-label="Tool">
            <button className={mode === "view" ? "on" : ""} onClick={() => setMode("view")}>Select</button>
            <button className={mode === "draw" ? "on" : ""} onClick={() => { setMode("draw"); setExtend(false); }}>Add missing object</button>
          </div>
          {mode === "draw" && (
            <label>New object class{" "}
              <select aria-label="New object class" disabled={extend || saving} value={newCls} onChange={(e) => setNewCls(e.target.value)}>{CLASSES.map((c) => <option key={c}>{c}</option>)}</select>
            </label>
          )}
          {mode==='draw'&&<><label className="check"><input type="checkbox" checked={autoTrack} onChange={e=>setAutoTrack(e.target.checked)}/> Track forward from drawn box</label><label>Seconds <input aria-label="Track forward seconds" type="number" min="1" max="30" value={trackSeconds} onChange={e=>setTrackSeconds(Math.max(1,Math.min(30,Number(e.target.value)||1)))}/></label></>}
          <label className="check"><input type="checkbox" checked={autoReview} onChange={e=>setAutoReview(e.target.checked)}/> Automatically mark selected objects reviewed</label>
          <label className="check"><input type="checkbox" checked={showHidden} onChange={(e) => setShowHidden(e.target.checked)} /> Show deleted and hidden</label>
        </div>
        {mode === "draw" && t?.source === "manual" && <label className="check"><input type="checkbox" checked={extend} onChange={e => setExtend(e.target.checked)} /> Add keyframes to #{t.id} ({t.cls}) instead of a new object</label>}
        {timingVisible&&job.timing_gate&&<div className="timing-legend" aria-label="Timing line legend"><strong style={{color:'#9b6400'}}>Line 1 — orange</strong><strong style={{color:'#087979'}}>Line 2 — cyan</strong><span>Solid = marked stripe; dashed = extension.</span>{mode==='contact'&&<strong>Marking: {CONTACTS[contactPhase][1]}</strong>}</div>}
        {lastContact?.trackId===sel&&mode==='contact'&&<p role="status">Red dot: line {lastContact.line+1}, {lastContact.side}, frame {lastContact.frame} · X {lastContact.point[0].toFixed(1)}, Y {lastContact.point[1].toFixed(1)} · {lastContact.status}. The dot appears only on that frame.</p>}
        {mode==='contact'&&t&&<div className="hint"><strong>Object #{t.id}: click where the front tire touches the ground.</strong><p>At each line, select the first frame where the front tire’s ground contact is on or just beyond the line. Click that contact point once. Either line can be marked first. Dashed lines are the extensions. Each click saves automatically.</p><label>Contact to mark<select aria-label="Speed contact step" value={contactPhase} disabled={saving} onChange={e=>reviewContact(Number(e.target.value))}>{CONTACTS.map(([key,label],i)=><option key={key} value={i}>{t.speed_contacts?.[key]?'✓ ':''}{label}{t.speed_contacts?.[key]?` · frame ${t.speed_contacts[key].frame}`:''}</option>)}</select></label><button className="btn" onClick={()=>setMode('view')}>Done marking contacts</button><button className="link" disabled={saving} onClick={()=>run(api.speedContact(job.id,t.id,{line:0,side:"crossing",frame:0,point:[0,0],clear:true})).then(ok=>{if(ok){setContactPhase(0);setLastContact(null);}})}>Clear two crossing clicks</button><p>{CONTACTS.filter(([key])=>t.speed_contacts?.[key]).length}/2 crossings saved. Speed updates after one crossing click for each line.</p></div>}
        {saving && <p role="status">Saving correction…</p>}
        {mode === "draw" && (
          <p className="hint">Pause on a frame and drag a box around the object.
            {extend && t?.source === "manual" ? ` Dragging now adds a keyframe to #${t.id}; the box is interpolated between keyframes.` : " Each drag creates a new object with the chosen class. With tracking enabled, it follows forward automatically; check for drift during playback."}</p>
        )}
        {err && <p className="error" role="alert">{err}</p>}
        <Stage src={api.videoUrl(job.id)} fps={meta.fps} render={render} mode={saving ? "view" : mode} onPoint={pick} onBox={onBox} seekTo={seekTo} />
        {t&&(mode==='contact'||hasSavedContacts)&&<section className="saved-speed-contacts" aria-label="Saved speed contact clicks">
          <h3>Your two crossing clicks · object #{t.id}</h3>
          <p>Review any saved click to return to its frame and red dot. Click the correct tire contact on the video to replace only that point; it saves automatically.</p>
          <table><thead><tr><th>Click</th><th>Frame / time</th><th>Image X, Y</th><th/></tr></thead><tbody>{CONTACTS.map(([key,label],i)=>{
            const saved=t.speed_contacts?.[key];return <tr key={key}><th scope="row">{saved?'✓ ':''}{label}</th><td>{saved?<>Frame {saved.frame}<small className="facility">{(saved.frame/meta.fps).toFixed(3)} s</small></>:'Not marked'}</td><td>{saved?`${saved.point[0].toFixed(1)}, ${saved.point[1].toFixed(1)} px`:'—'}</td><td><button className="btn" disabled={saving} onClick={()=>reviewContact(i)} aria-label={`${saved?'Review / correct':'Mark'} ${label}`}>{saved?'Review / correct':'Mark point'}</button>{saved&&<button className="btn danger" disabled={saving} aria-label={`Delete Line ${i+1} crossing`} onClick={()=>run(api.speedContact(job.id,t.id,{line:i,side:'crossing',frame:0,point:[0,0],clear_line:true})).then(ok=>{if(ok){setLastContact(null);setContactPhase(i);}})}>Delete</button>}</td></tr>;
          })}</tbody></table>
        </section>}

      </div>

      <aside className={`panel review-panel${tab==='objects'?' objects-panel':''}`}>
        <nav className="tabs" aria-label="Panels">
          {[["objects", `Objects (${tracks.filter((x) => !hidden(x)).length})`], ["events", `Interactions (${events.length})`], ["summary", "Summary"]].map(([k, label]) => (
            <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{label}</button>
          ))}
        </nav>

        {tab === "objects" && (
          <>
            {!t && <section className="editor"><p className="muted">Select an object to review it.</p><div className="btns"><button className="btn danger" disabled>Delete object</button><button className="btn" disabled>Mark reviewed</button><button className="btn" disabled>Go to start</button></div></section>}
            {t && (
              <section className="editor object-editor">
                <h3>Object #{t.id} <small className="muted">{t.cls}</small></h3>
                <div className="btns">
                  {hidden(t)
                    ? <button className="btn" disabled={saving||Boolean(t.merged_into)} onClick={() => run(api.patchTrack(job.id, t.id, { deleted: false, suppressed: false }))}>Restore</button>
                    : <button className="btn danger" onClick={() => run(api.patchTrack(job.id, t.id, { deleted: true }))}>Delete: not a real object</button>}
                  <button className="btn" onClick={() => run(api.patchTrack(job.id, t.id, { reviewed: !t.reviewed, review_method:t.reviewed?"unreviewed":"explicit_confirmation" }))}>
                    {t.reviewed ? "Reviewed ✓" : "Mark reviewed"}</button>
                  <button className="btn" onClick={() => jump(t.boxes[0][0])}>Go to start</button>
                </div>
                <nav className="object-tool-tabs" role="tablist" aria-label="Selected object tools">
                  {[["review","Class & tracking"],...(speedEligible(t)?[["speed","Speed"]]:[]),["identity","Merge IDs"]].map(([key,label])=><button key={key} id={`object-tool-${key}`} role="tab" aria-selected={objectTool===key} aria-controls="object-tool-content" onClick={()=>setObjectTool(key)}>{label}</button>)}
                </nav>
                <div id="object-tool-content" role="tabpanel" aria-labelledby={`object-tool-${objectTool}`} className={`object-tool-card tool-${objectTool}`}>
                  {objectTool==='review'&&<><h4>Classification & tracking</h4>
                <label className="field">Class
                  <select disabled={saving} value={t.cls} onChange={(e) => run(api.patchTrack(job.id, t.id, { cls: e.target.value }))}>
                    {CLASSES.map((c) => <option key={c}>{c}</option>)}
                  </select>
                </label>
                {t.orig_cls && t.orig_cls !== t.cls && <p className="muted">Original pipeline label: {t.orig_cls}. Current class: {t.cls}.</p>}
                {t.source==='manual'&&<div className="manual-follow"><button className="btn" disabled={saving} onClick={()=>run(api.follow(job.id,t.id,trackSeconds))}>Track forward {trackSeconds}s</button>{t.tracking_proposal&&<><p role="status">{t.tracking_proposal.frames||0} assisted frames · {t.tracking_proposal.stop_reason}. Check that the box follows the same object; add a new keyframe if it drifts.</p><button className="link" disabled={saving} onClick={()=>run(api.follow(job.id,t.id,trackSeconds,true))}>Clear assisted tracking</button></>}</div>}
                {t.suppressed && <p className="muted">Auto-hidden: this person is riding a bicycle.</p>}                  </>}
                  {objectTool==='speed'&&speedEligible(t)&&<><h4>Speed measurement</h4>
                <SpeedEditor markLine={reviewContact} measure={job.timing_gate?()=>{setMode('contact');setContactPhase(Math.max(0,CONTACTS.findIndex(([key])=>!t.speed_contacts?.[key])));}:null} jump={f=>{setShowTimingLines(true);jump(f);}} measurements={measurements} bind={id=>run(api.linkTiming(job.id,t.id,id))} key={t.id} track={t} analysis={analysis} busy={saving} save={body=>run(api.setSpeed(job.id,t.id,body))}/>
                  </>}
                  {objectTool==='identity'&&<>
                <div className="identity-form"><h4>Merge duplicate tracks</h4><p>Keep one existing ID for the same person. Both tracks must have the same class. Manual and detector tracks can be combined. The kept ID wins on overlapping frames; gaps stay unfilled.</p><label>Keep ID<input aria-label="Keep tracking ID" type="number" min="1" value={mergeTarget} onChange={e=>setMergeTarget(e.target.value)}/></label><button disabled={saving||!mergeTarget||Number(mergeTarget)===t.id} onClick={async()=>{const target=Number(mergeTarget);if(await run(api.mergeTrack(job.id,t.id,target)))setSel(target);}}>Merge #{t.id} into #{mergeTarget||'…'}</button></div>
                {job.track_merge_history?.filter(r=>!r.undone).slice(-1).map(r=><button key={r.id} disabled={saving} onClick={()=>run(api.undoMerge(job.id,r.id))}>Undo merge #{r.source_id} → #{r.target_id}</button>)}
                  </>}
                </div>
              </section>
            )}
            <fieldset className="class-filters"><legend>Show object classes</legend><div className="filter-checks">{CLASSES.map(c=><label className="check" key={c}><input type="checkbox" aria-label={`Show ${c==='person'?'pedestrians':c}`} checked={classFilter.includes(c)} onChange={e=>{setClassFilter(values=>e.target.checked?[...values,c]:values.filter(v=>v!==c));setSel(null);setMode('view');}}/>{c==='person'?'Pedestrians':c.charAt(0).toUpperCase()+c.slice(1)}</label>)}</div><button className="link" onClick={()=>setClassFilter([...CLASSES])}>Select all classes</button></fieldset>
            <ul className="list">
              {tracks.filter(shown).map((x) => {
                const sp = speedEligible(x)?analysis.speeds[x.id]:null;
                return (
                  <li key={x.id}>
                    <button className={x.id === sel ? "row on" : "row"} disabled={saving} onClick={() => { selectTrack(x.id); jump(x.boxes[0][0]); }}>
                      <i style={{ background: COLORS[x.cls] }} />
                      <span>#{x.id} {x.cls}<small className="facility">{analysis.facilities?.[x.id] || x.facility || "unassigned"}</small>{speedEligible(x)&&!sp&&<small className="speed-unavailable-reason">{analysis.speed_status?.[x.id]||"No eligible measurement yet. Select this object for measurement options."}</small>}{sp?.coarse_timing&&sp.timing_bound_mph&&<small className="speed-unavailable-reason">Timing range {sp.timing_bound_mph[0].toFixed(1)}–{sp.timing_bound_mph[1].toFixed(1)} mph · gap {sp.maximum_crossing_gap_s.toFixed(2)} s</small>}{sp?.equivalent_rate&&<small className="speed-unavailable-reason">Outside marked corridor: assumed-distance rate; actual detour speed unknown.</small>}</span>
                      <span className="meta" title={analysis.speed_status?.[x.id] || "Calibration and sufficient observed samples required"}>
                        {sp ? `${Number(sp.median_mph).toFixed(1)} mph${sp.source==='reviewed_override'?' · reviewed':sp.equivalent_rate?' equiv. · extended/detour':sp.coarse_timing?' · coarse estimate':sp.source==='reviewed_gate_contacts'?' · contact timing':sp.source==='automatic_gate'?' · line estimate':''}` : speedEligible(x)?"Speed unavailable":""}{x.source === "manual" ? " manual" : ""}
                        {hidden(x) ? " hidden" : ""}{x.reviewed ? " ✓" : ""}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </>
        )}

        {tab === "events" && <section className="editor frozen-actions">
          <h3>Interaction controls</h3><button className="btn" disabled={saving} onClick={()=>run(api.get(job.id))}>Refresh interactions</button><p className="muted interaction-help">Review moments when a cyclist or pedestrian is near a vehicle. Select a pair, jump to that moment, then confirm or reject it after watching the video. A candidate is not an automatically proven near miss.</p>
          {selectedEvent ? <>
            <label className="field">Selected interaction<select aria-label="Selected interaction" value={selectedEvent.key} onChange={e=>setEventKey(e.target.value)}>{analysis.events.map(e=><option key={e.key} value={e.key}>#{e.cyclist_id} with #{e.other_id} · {clock(e.time_s)}</option>)}</select></label>
            <div className="btns"><button className="btn" onClick={()=>jump(selectedEvent.frame)}>Go to interaction</button><button className="btn" disabled={saving} onClick={()=>run(api.setEvent(job.id,selectedEvent.key,selectedEvent.status==='confirmed'?'auto':'confirmed'))}>{selectedEvent.status==='confirmed'?'Confirmed near miss ✓':'Confirm near miss'}</button><button className="btn" disabled={saving} onClick={()=>run(api.setEvent(job.id,selectedEvent.key,selectedEvent.status==='rejected'?'auto':'rejected'))}>{selectedEvent.status==='rejected'?'Rejected ✓':'Not a near miss'}</button></div>
          </> : <p className="muted">{analysis.pixel_interactions?.reason||'No eligible interactions to review. Metric comparisons need measured calibration, observed tracks and enough moving vehicles to establish road direction.'}</p>}
        </section>}
        {tab === "summary" && <section className="editor frozen-actions"><h3>Summary exports</h3><div className="btns"><a className="btn" href={api.exportUrl(job.id,"csv")}>Download CSV</a><a className="btn" href={api.exportUrl(job.id,"json")}>Download JSON</a></div></section>}
        {tab === "events" && (
          <ul className="list">
            <li className="muted pad">{analysis.pixel_interactions?<><strong>Approximate image-space TTC/PET.</strong> {analysis.pixel_interactions.warning} {analysis.pixel_interactions.reason} Zone: between extended yellow lines within the image; the 25-foot reference is not used to convert pixels to metres. PET uses shared pixel cells (up to 10 seconds apart); TTC uses a five-second horizon. Missing frames are not interpolated. {analysis.pixel_interactions.output_truncated&&"Up to 2,000 pair results are shown, prioritizing calculated results."}</>:<>Closest distance is between ground-contact centers. Clearance uses assumed object dimensions. TTC predicts collision under current motion; PET estimates the gap between occupying a shared area. Missing values mean insufficient evidence, not zero. {analysis.note} {analysis.interaction_status}</>}</li>
            {analysis.events.length === 0 && <li className="muted pad">{analysis.calibrated ? "No eligible interaction candidates found." : analysis.pixel_interactions?.reason||'Set timing lines to inspect approximate image-space interactions.'}</li>}
            {analysis.events.map((e) => (
              <li key={e.key} className={`event ${e.status}`}>
                <span className="chip">{e.status==='confirmed'?'Confirmed by reviewer':e.status==='rejected'?'Rejected by reviewer':'Unreviewed candidate'}</span>
                <button className={selectedEvent?.key===e.key?"row on":"row"} onClick={() => { jump(e.frame); setSel(e.cyclist_id); setEventKey(e.key); }}>
                  <span>{e.subject_cls || "cyclist"} #{e.cyclist_id} and {e.other_cls} #{e.other_id}</span>
                  <span className="meta">{clock(e.time_s)} · {e.status==='auto'?'Unreviewed':e.status==='confirmed'?'Confirmed near miss':'Rejected'}</span>
                </button>
                {e.mode==='pixel_approximate'?<div className="muted pad"><strong>Approximate · pixels, not calibrated ground coordinates</strong>{['ttc','pet'].map(kind=>{const result=e.metrics[kind];return <div key={kind}><strong>{kind.toUpperCase()}: </strong>{result.status==='calculated'?`${result.value_s.toFixed(3)} s`:interactionStatus(result.status,kind)}. {result.reason}{result.interval_s&&<span> Sampling interval: {result.interval_s.map(v=>v.toFixed(3)).join(' to ')} s.</span>}{result.footprint_sensitivity_s&&<span> Footprint size sensitivity (75% / 100% / 125%): {result.footprint_sensitivity_s.map(v=>v==null?'no predicted overlap':`${v.toFixed(3)} s`).join(' / ')}. This is not a confidence interval.</span>}</div>;})}</div>:<p className="muted pad">{e.min_dist_m} m closest{e.min_ttc_s != null ? `, predicted collision time ${e.min_ttc_s} s` : ""}. {e.metrics?.min_sampled_clearance_m != null ? `Assumed footprint clearance: ${e.metrics.min_sampled_clearance_m.toFixed(2)} m.` : "Footprint clearance unavailable."} {e.metrics?.sampled_occupancy_pet_s != null ? `Sampled PET: ${e.metrics.sampled_occupancy_pet_s.toFixed(2)} s.` : "Sampled PET unavailable."}</p>}

              </li>
            ))}
          </ul>
        )}

        {tab === "summary" && (
          <div className="summary">
            <h3>Road users</h3>
            <p>{Object.entries(analysis.counts).map(([c, n]) => `${n} ${c}`).join(", ") || "None"}</p>
            <h3>Object speeds</h3>
            {Object.keys(analysis.speeds).length === 0
              ? <p className="muted">{analysis.calibrated ? "No object was tracked long enough inside the calibrated area." : "Set timing lines and their distance to estimate crossing speeds."}</p>
              : <table><thead><tr><th>Object</th><th>Median</th><th>Fit windows</th></tr></thead>
                  <tbody>{Object.entries(analysis.speeds).map(([id, s]) => (
                    <tr key={id}><td>#{id}</td><td>{s.median_mph} mph</td><td>{s.source==='reviewed_override'?'Reviewed override':s.source==='automatic_gate'?'Two line crossings':s.samples}</td></tr>))}</tbody></table>}
            <h3>Reviewed interactions</h3>
            <p>{events.length} candidates retained ({analysis.events.filter((e) => e.status === "confirmed").length} confirmed)</p>

          </div>
        )}
      </aside>
    </div>
  );
}
