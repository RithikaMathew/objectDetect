import { useEffect, useMemo, useRef, useState } from "react";
import Stage from "./Stage";
import {observedTrail,drawObservedTrail} from "./interactionOverlay";
import ModelEvidence from "./ModelEvidence";
import SpeedEditor from "./SpeedEditor";
import SpeedMethodComparison, {SpeedMethodControls,useSpeedMethods} from "./SpeedMethodComparison";
import CountComparison from "./CountComparison";
import InteractionMetrics, {interactionReason} from "./InteractionMetrics";
import InteractionScope from "./InteractionScope";
import { drawTimingLines, drawContact } from "./timingOverlay";
import { api } from "./api";
import { applyJobEdit } from "./jobEdit";
import { observedTimingPair } from "./timingPairMatch";
import { frameIndex, cachedSet } from "./frameIndex";

export const COLORS = { cyclist: "#FFB000", person: "#3DDC97", car: "#4FA3FF", truck: "#8E7CFF", bus: "#D17CFF", motorcycle: "#FF6B6B" };
const CLASSES = Object.keys(COLORS);
const speedEligible=t=>!!t&&["cyclist","car","truck","bus","motorcycle","vehicle","other_vehicle"].includes(t.cls);
const CONTACTS=[['0_crossing','Line 1 · front-wheel crossing'],['1_crossing','Line 2 · front-wheel crossing']];
const clock = (s) => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;

export default function Review({ job, setJob, onCalibrate, riderId }) {
  const { tracks, analysis, meta } = job;
  const hasTimingLines=job.timing_gate?.lines?.length===2;
  const [speedPreviewResult,setSpeedPreviewResult]=useState(null);
  const speedPreviewKey=`${job.id}:${job.review_revision||''}:${job.edit_version||0}`;
  const speedPreviews=speedPreviewResult?.key===speedPreviewKey?speedPreviewResult.rows:{};
  useEffect(()=>{
    const controller=new AbortController();
    let timer;
    const load=()=>api.speedPreviews(job.id,controller.signal).then(rows=>{
      if(controller.signal.aborted)return;
      setSpeedPreviewResult({key:speedPreviewKey,rows});
      if(Object.values(rows).some(row=>row.status==='available'||row.status==='running')){
        timer=setTimeout(load,8000);
      }
    }).catch(()=>{
      if(!controller.signal.aborted)timer=setTimeout(load,8000);
    });
    load();
    return()=>{controller.abort();clearTimeout(timer);};
  },[job.id,speedPreviewKey]);
  const linkedRider=tracks.find(t=>t.id===riderId&&t.cls==='cyclist'&&!t.deleted&&!t.suppressed);
  const autoReviewPending=useRef(new Set());
  const [interactionLoading,setInteractionLoading]=useState(false);
  const interactionAttempt=useRef(null);
  const [autoReview,setAutoReview]=useState(true),[mergeTarget,setMergeTarget]=useState(''),[measurements,setMeasurements]=useState([]);
  useEffect(()=>{api.timings(job.id).then(setMeasurements).catch(()=>setMeasurements([]));},[job.id]);
  const [interactionTimes,setInteractionTimes]=useState(null);
  const [mergeNotice,setMergeNotice]=useState(null);
  useEffect(()=>setMergeNotice(null),[job.id]);
  const currentFrame=useRef(0);
  const [flagSubject,setFlagSubject]=useState(''),[flagOther,setFlagOther]=useState(''),[flagNote,setFlagNote]=useState('');
  const [eventKey, setEventKey] = useState(null);
  const [eventBulkMode,setEventBulkMode]=useState(false),[eventBulkKeys,setEventBulkKeys]=useState([]),[eventBulkMessage,setEventBulkMessage]=useState('');
  const [focusPair,setFocusPair]=useState(false),[showTrajectories,setShowTrajectories]=useState(false);
  const [interactionView,setInteractionView]=useState('all'),[showInteractionArea,setShowInteractionArea]=useState(false);
  const [tab, setTab] = useState("objects");
  useEffect(()=>{let cancelled=false;setInteractionTimes(null);if(tab==='events')fetch(`/api/jobs/${job.id}/interaction-frame-times`).then(r=>r.ok?r.json():null).then(data=>{if(!cancelled)setInteractionTimes(Array.isArray(data?.times)?data.times:[]);}).catch(()=>{if(!cancelled)setInteractionTimes([]);});return()=>{cancelled=true;};},[job.id,tab]);
  const [objectTool,setObjectTool]=useState(linkedRider&&hasTimingLines?'speed':'review');
  const [speedMethodId,setSpeedMethodId]=useState('manual');
  const [pairSelection,setPairSelection]=useState(null);
  const [sel, setSel] = useState(linkedRider?.id??null);
  const [bulkMode,setBulkMode]=useState(false),[bulkIds,setBulkIds]=useState([]),[bulkClass,setBulkClass]=useState('cyclist'),[bulkMessage,setBulkMessage]=useState('');
  useEffect(()=>setMergeTarget(''),[sel]);
  const [mode, setMode] = useState("view");
  const [contactPhase,setContactPhase]=useState(0);
  const [capture,setCapture]=useState(null);
  const [showTimingLines,setShowTimingLines]=useState(false);
  const [lastContact,setLastContact]=useState(null);
  const pendingCrossing=useRef(null);
  const [extend, setExtend] = useState(false);
  const [autoTrack,setAutoTrack]=useState(true),[trackSeconds,setTrackSeconds]=useState(10);
  const [saving, setSaving] = useState(false);
  const [newCls, setNewCls] = useState("cyclist");
  const [showHidden, setShowHidden] = useState(false);
  const [classFilter,setClassFilter]=useState(["cyclist"]);
  const [seekTo, setSeekTo] = useState(()=>linkedRider?{frame:linkedRider.speed_contacts?.['0_crossing']?.frame??linkedRider.boxes?.[0]?.[0]??0,n:1}:null);
  const [err, setErr] = useState("");
  const [geometryLoading,setGeometryLoading]=useState(false);
  const speedRiderGeometry=tab==='objects'&&objectTool==='speed';
  const geometryClasses=tab==='events'?CLASSES.join(','):speedRiderGeometry?'cyclist':classFilter.join(',');
  const geometryRider=speedRiderGeometry?sel:null;
  useEffect(()=>{
    const classes=geometryClasses.split(',');
    const missing=[...new Set(tracks.filter(t=>t.geometry_loaded===false&&classes.includes(t.cls)&&
      (!speedRiderGeometry||t.id===geometryRider)).map(t=>t.cls))];
    if(!missing.length){setGeometryLoading(false);return;}
    const controller=new AbortController();
    setGeometryLoading(true);
    api.geometry(job.id,missing,{rider:geometryRider,signal:controller.signal}).then(result=>{if(!controller.signal.aborted)setJob(current=>{
      if(current.id!==result.id||current.review_revision!==result.review_revision||(current.edit_version||0)!==(result.edit_version||0))return current;
      const patches=new Map(result.tracks.map(t=>[t.id,t]));
      const next={...current.analysis};
      for(const key of ['speeds','computed_speeds','trajectory_speeds','speed_status','speed_diagnostics','facilities','model_evidence','assisted_paths']){
        next[key]={...next[key],...result.analysis[key]};
      }
      return {...current,tracks:current.tracks.map(t=>patches.get(t.id)||t),analysis:next};
    });}).catch(e=>{if(!controller.signal.aborted)setErr(e.message)}).finally(()=>{if(!controller.signal.aborted)setGeometryLoading(false)});
    return()=>controller.abort();
  },[job.id,job.review_revision,job.edit_version,geometryClasses,geometryRider,speedRiderGeometry]);
  useEffect(()=>{setBulkIds([]);setBulkMessage('');},[job.id,classFilter,showHidden]);

  const byId = useMemo(() => new Map(tracks.map((t) => [t.id, t])), [tracks]);
  const boxes = useMemo(() => new Map(tracks.map((t) => [t.id, frameIndex(t.boxes)])), [tracks]);
  const gapBoxes=useMemo(()=>new Map(tracks.map(t=>[t.id,frameIndex(t.display_gap_proposal?.boxes)])),[tracks]);
  const hidden = (t) => t.deleted || t.suppressed;
  const shown = (t) => t.geometry_loaded!==false && (showHidden || !hidden(t)) && classFilter.includes(t.cls);
  const selectable=tracks.filter(x=>shown(x)&&!hidden(x)&&!x.merged_into);
  const selectableIds=new Set(selectable.map(x=>x.id));
  const selectedIds=bulkIds.filter(id=>selectableIds.has(id));
  const selectedSet=new Set(selectedIds);
  const canMerge=selectedIds.length>=2&&selectedIds.length<=50&&
    new Set(selectedIds.map(id=>byId.get(id)?.cls)).size===1;
  const mergeKeep=canMerge?Math.min(...selectedIds):null;
  const mergeSelection=async()=>{
    if(saving||!canMerge)return;
    if(await run(api.mergeSelected(job.id,{track_ids:selectedIds,keep_id:mergeKeep,estimate_gaps:false}))){
      setBulkIds([]);setBulkMode(false);setSel(mergeKeep);setObjectTool('review');setMode('view');setBulkMessage('');
      setMergeNotice({source:selectedIds.filter(id=>id!==mergeKeep).join(', #'),target:mergeKeep});
    }
  };


  const applyBulk=async action=>{
    const count=selectedIds.length;
    if(!count||saving)return;
    if(await run(api.bulkTracks(job.id,{track_ids:selectedIds,action,...(action==='set_class'?{cls:bulkClass}:{})}))){
      setBulkIds([]);setSel(null);setMode('view');
      setBulkMessage(action==='delete'?`${count} objects deleted. Use Show deleted to restore an object.`:`${count} objects changed to ${bulkClass}.`);
    }
  };
  const events = analysis.events.filter((e) => e.status !== "rejected");
  const filteredEvents=analysis.events.filter(e=>interactionView==='all'||interactionView==='kept'&&e.status==='confirmed'||interactionView==='dismissed'&&e.status==='rejected'||interactionView==='unreviewed'&&e.status==='auto'||interactionView==='approach'&&e.metrics?.ttc?.status==='calculated'&&e.metrics.ttc.value_s>0||interactionView==='sequential'&&e.metrics?.pet?.status==='calculated'&&!e.metrics.pet.simultaneous_occupancy||interactionView==='overlap'&&e.metrics?.pet?.simultaneous_occupancy);
  const interactionScopeSignature=JSON.stringify(job.interaction_settings||null);
  useEffect(()=>{setEventBulkKeys([]);setEventBulkMessage('');},[job.id,interactionView,interactionScopeSignature]);
  const visibleEventKeys=new Set(filteredEvents.map(e=>e.key));
  const selectedEventKeys=eventBulkKeys.filter(key=>visibleEventKeys.has(key));
  const selectedEventSet=new Set(selectedEventKeys);
  const applyEventBulk=async status=>{
    const count=selectedEventKeys.length;
    if(!count||saving)return;
    if(await run(api.bulkEvents(job.id,selectedEventKeys,status))){
      setEventBulkKeys([]);
      setEventBulkMessage(`${count} ${count===1?'interaction':'interactions'} ${status==='confirmed'?'kept for review':status==='rejected'?'dismissed':'marked unreviewed'}. Saved.`);
    }
  };
  const refreshInteractions=async()=>{interactionAttempt.current=`${job.id}:${job.review_revision||''}`;setInteractionLoading(true);setErr('');try{const result=await api.interactions(job.id);setJob(current=>current.id===result.id&&current.review_revision===result.review_revision?{...current,analysis:result.analysis}:current);}catch(e){setErr(e.message);}finally{setInteractionLoading(false);}};
  useEffect(()=>{if(tab==='events'&&analysis.interactions_pending&&!interactionLoading&&interactionAttempt.current!==`${job.id}:${job.review_revision||''}`)refreshInteractions();},[tab,job.id,job.review_revision,interactionLoading]);
  const selectedEvent = filteredEvents.find(e => e.key === eventKey) || filteredEvents[0];
  const jump = (frame) => setSeekTo({ frame, n: Math.random() });
  const run = async (p,onSave) => { setSaving(true); try { setErr(""); const result=await p;setJob(current=>applyJobEdit(current,result)); onSave?.(result); return true; } catch (e) { setErr(e.message); return false; } finally { setSaving(false); } };
  const t = sel != null ? byId.get(sel) : null;
  useEffect(()=>{if(objectTool==='speed'&&(!hasTimingLines||(t&&!speedEligible(t)))){setObjectTool('review');setMode('view');}},[t?.cls,objectTool,hasTimingLines]);
  const suggestedContacts=job.speed_manual_first&&!job.speed_method_review?.[t?.id]?.revealed_at?null:analysis.speed_diagnostics?.[t?.id]?.suggested_crossings;
  const crossingContacts={...suggestedContacts,...t?.speed_contacts};
  const hasSavedContacts=speedEligible(t)&&CONTACTS.some(([key])=>t?.speed_contacts?.[key]);
  const hasCrossingContacts=speedEligible(t)&&CONTACTS.some(([key])=>crossingContacts[key]);
  const speedTabVisible=hasTimingLines&&tab==='objects'&&objectTool==='speed'&&speedEligible(t);
  useEffect(()=>{
    if(speedTabVisible&&job.speed_manual_first&&t?.cls==='cyclist'){
      api.speedMethods(job.id,t.id,true).catch(()=>{});
    }
  },[speedTabVisible,job.id,job.speed_manual_first,t?.id,t?.cls]);
  const speedWorkspace=hasTimingLines&&tab==='objects'&&objectTool==='speed'&&(!t||t.cls==='cyclist');
  const riders=useMemo(()=>tracks.filter(track=>track.cls==='cyclist'&&!hidden(track)),[tracks]);
  const additionalPairs=job.timing_gate?.additional_pairs||[];
  const automaticPair=useMemo(()=>job.timing_gate?.additional_pairs?.length
    ?observedTimingPair(t,[job.timing_gate,...job.timing_gate.additional_pairs]):'', [t,job.timing_gate]);
  const explicitPair=pairSelection?.video===job.id&&pairSelection.rider===t?.id?pairSelection.id:null;
  const savedPairCounts=new Map([
    ['',Object.keys(t?.speed_contacts||{}).length],
    ...additionalPairs.map(pair=>[pair.id,Object.keys(t?.timing_pair_contacts?.[pair.id]||{}).length])
  ]);
  const mostMarks=Math.max(...savedPairCounts.values());
  const markedPairs=[...savedPairCounts].filter(([,count])=>count===mostMarks&&count>0).map(([id])=>id);
  const selectedPair=explicitPair??automaticPair??markedPairs[0]??'';
  const activeCapture=capture?.video===job.id&&capture.rider===t?.id?capture:null;
  const extraIndex=speedWorkspace?additionalPairs.findIndex(pair=>pair.id===selectedPair):-1;
  const speedPair=additionalPairs[extraIndex]||job.timing_gate;
  const pairId=extraIndex>=0?selectedPair:'';
  const lineOffset=extraIndex>=0?(extraIndex+1)*2:0;
  const pairContacts=pairId?t?.timing_pair_contacts?.[pairId]:t?.speed_contacts;
  const savedSlots=[0,1].filter(slot=>pairContacts?.[`${slot}_crossing`]);
  const choosingPair=additionalPairs.length>0&&t?.geometry_loaded===false&&explicitPair==null;
  const [speedResult,runSpeedMethods]=useSpeedMethods(job,t?.id,speedWorkspace&&!choosingPair,pairId);
  const methods=speedResult?.data?.methods||[];
  const selectedMethod=methods.find(method=>method.id===speedMethodId)||methods[0];
  const selectedMethodId=selectedMethod?.id||speedMethodId;
  const manualOverlay=CONTACTS.flatMap(([key],slot)=>{
    const mark=pairContacts?.[key];
    return mark?.point?[{...mark,slot}]:[];
  });
  const visibleSpeedDots=selectedMethodId==='manual'?manualOverlay:(selectedMethod?.crossings||[]);
  const timingVisible=mode==='contact'||showTimingLines||hasSavedContacts||speedTabVisible;
  const reviewContact=index=>{
    if(speedWorkspace){
      setSpeedMethodId('manual');
      setCapture({video:job.id,rider:t.id,correcting:true});
    }
    setContactPhase(index);setMode('contact');setShowTimingLines(true);setLastContact(null);
    const saved=(speedWorkspace?pairContacts:crossingContacts)?.[CONTACTS[index][0]];
    if(saved)jump(saved.frame);
  };
  const selectTrack=id=>{if(saving)return;if(mode==='contact'&&id!==sel)setMode('view');setSel(id);if(id!=null){setTab('objects');const track=byId.get(id);const key=`${job.id}:${id}`;if(autoReview&&!track.reviewed&&!autoReviewPending.current.has(key)){autoReviewPending.current.add(key);api.patchTrack(job.id,id,{reviewed:true,review_method:'opened_auto'}).then(result=>setJob(current=>applyJobEdit(current,result))).catch(e=>setErr(e.message)).finally(()=>autoReviewPending.current.delete(key));}}};

  const displayBox=(track,frame)=>{
    const raw=boxes.get(track.id).get(frame);
    const observation=frameIndex(track.observations,'frame').get(frame+1);
    const predicted=['coasted','predicted','interpolated'].some(key=>
      ['1','true','yes'].includes(String(observation?.[key]).toLowerCase()));
    const key=track.keys?.[String(frame)];
    if(key||raw&&observation&&!predicted)return {box:key?[frame,...key]:raw,kind:key?'manual':'detection'};
    const path=analysis.assisted_paths?.[String(track.id)]||track.assisted_path;
    const inferred=frameIndex(path?.points,'frame').get(frame);
    if(inferred){
      const anchor=path.anchor_frames?.at(-1);
      const last=track.keys?.[String(anchor)]||boxes.get(track.id).get(anchor)?.slice(1);
      if(inferred.kind==='predicted_continuation'&&last){
        const [x1,y1,x2,y2]=inferred.box;
        const halfWidth=(last[2]-last[0])/2,halfHeight=(last[3]-last[1])/2;
        const x=(x1+x2)/2,y=(y1+y2)/2;
        return {box:[frame,Math.max(0,x-halfWidth),Math.max(0,y-halfHeight),
          Math.min(meta.width,x+halfWidth),Math.min(meta.height,y+halfHeight)],kind:'inferred path'};
      }
      return {box:[frame,...inferred.box],kind:'inferred path'};
    }
    if(raw){
      const assisted=cachedSet(track.manual_display_frames).has(frame)||track.source==='manual';
      return {box:raw,kind:assisted?'assisted':predicted?'tracker prediction':'unverified display'};
    }
    return {box:gapBoxes.get(track.id)?.get(frame),kind:'estimated gap'};
  };

  const render = (ctx, frame, sx, sy) => {
    ctx.font = "600 12px IBM Plex Sans, sans-serif"; ctx.textBaseline = "top";
    const zone=analysis.pixel_interactions?.zone?.polygon_px;
    if(tab==='events'&&showInteractionArea&&zone?.length){ctx.save();ctx.beginPath();zone.forEach(([x,y],i)=>i?ctx.lineTo(x*sx,y*sy):ctx.moveTo(x*sx,y*sy));ctx.closePath();ctx.fillStyle='#8461cc18';ctx.fill();ctx.strokeStyle='#8461cc';ctx.lineWidth=2;ctx.stroke();ctx.restore();}

    if(tab==='events'&&showTrajectories&&selectedEvent){for(const id of [selectedEvent.cyclist_id,selectedEvent.other_id]){const track=byId.get(id);if(track&&!hidden(track))drawObservedTrail(ctx,observedTrail(track,frame,meta.fps,interactionTimes),COLORS[track.cls]||'#fff',sx,sy);}}
    if(tab==='events'&&showTrajectories&&selectedEvent){for(const id of [selectedEvent.cyclist_id,selectedEvent.other_id]){const tr=byId.get(id);if(!tr||hidden(tr))continue;const pts=(analysis.assisted_paths?.[String(tr.id)]||tr.assisted_path)?.points?.filter(p=>p.frame<=frame&&p.frame>=frame-Math.ceil(meta.fps*3))||[];ctx.save();ctx.strokeStyle=COLORS[tr.cls]||'#fff';ctx.setLineDash([5,4]);ctx.lineWidth=2;let prev=null;for(const p of pts){const [a,b,c,d]=p.box;const x=(a+c)/2*sx,y=d*sy;if(prev&&p.frame===prev.frame+1){ctx.beginPath();ctx.moveTo(prev.x,prev.y);ctx.lineTo(x,y);ctx.stroke();}prev={frame:p.frame,x,y};}ctx.restore();}}
    for (const tr of speedWorkspace?(t?[t]:[]):tracks) {
      const visible=speedWorkspace?tr.id===t?.id:tab==='events'?!hidden(tr)&&(!focusPair||!selectedEvent||[selectedEvent.cyclist_id,selectedEvent.other_id].includes(tr.id)):shown(tr);
      if(!visible||tr.geometry_loaded===false)continue;
      const {box:b,kind:positionKind}=displayBox(tr,frame);
      if(!b)continue;
      const col = COLORS[tr.cls]||'#95a5b0', off = hidden(tr), x = b[1] * sx, y = b[2] * sy;
      ctx.globalAlpha = off ? 0.4 : 1; ctx.setLineDash(off||!['manual','detection'].includes(positionKind) ? [5, 4] : []);
      ctx.strokeStyle = col; ctx.lineWidth = tr.id === sel ? 4 : 2;
      ctx.strokeRect(x, y, (b[3] - b[1]) * sx, (b[4] - b[2]) * sy);
      const label = `#${tr.id} ${tr.cls} (${positionKind})`;
      ctx.fillStyle = col; ctx.fillRect(x, y - 18, ctx.measureText(label).width + 8, 18);
      ctx.fillStyle = "#111"; ctx.fillText(label, x + 4, y - 15);
    }
    ctx.globalAlpha = 1; ctx.setLineDash([]);
    if(timingVisible){
      if(job.timing_gate&&tab==='objects'){
        for(const [index,pair] of [job.timing_gate,...additionalPairs].entries()){
          const active=pair===speedPair;
          if(speedWorkspace&&!active)continue;
          drawTimingLines(ctx,pair.lines,sx,sy,meta.width,meta.height,mode==='contact'&&active&&activeCapture?.correcting?contactPhase:null,index*2);
        }
      }else if(speedPair){
        drawTimingLines(ctx,speedPair.lines,sx,sy,meta.width,meta.height);
      }
      CONTACTS.forEach(([key],index)=>{
        if(speedWorkspace)return;
        const contact=crossingContacts[key];
        if(!contact||(!speedTabVisible&&contact.frame!==frame))return;
        const status=t.speed_contacts?.[key]?'corrected':contact.coarse?'gap estimate':'estimated';
        drawContact(ctx,contact.point,sx,sy,`L${index+1} · frame ${contact.frame} · ${status}`);
      });
      if(speedWorkspace){
        for(const crossing of mode==='contact'?manualOverlay:visibleSpeedDots){
          if(crossing.point)drawContact(ctx,crossing.point,sx,sy,`L${lineOffset+crossing.slot+1} · frame ${Number(crossing.frame.toFixed(2))}`);
        }
      }
      if(speedWorkspace&&mode==='view'){
        const recovery=speedResult?.data?.guided_recovery?.[selectedMethodId];
        for(const [source,proposal] of Object.entries(recovery||{})){
          for(const cue of proposal.crossings){
            if(cue.point&&Math.abs(frame-cue.frame)<=1)
              drawContact(ctx,cue.point,sx,sy,`L${lineOffset+cue.slot+1} · ${source==='assisted'?'manual-assisted':'recovered'}`,
                source==='assisted'?'#8551ad':'#f59e0b');
          }
        }
      }
      if(speedWorkspace&&selectedMethodId==='original_box'&&mode==='view'){
        for(const cue of speedResult?.data?.review_box_crossings||[]){
          if(Math.abs(frame-cue.frame)<=1)
            drawContact(ctx,cue.point,sx,sy,`L${lineOffset+cue.slot+1} · supplemental detection`,'#f59e0b');
        }
      }
      if(lastContact?.trackId===sel&&lastContact.frame===frame&&lastContact.status!=='saved'){
        drawContact(ctx,lastContact.point,sx,sy,`Line ${lastContact.line+1} ${lastContact.side} · ${lastContact.status}`);
      }
    }

  };

  const pick = (point, frame) => {
    if(mode==='contact'&&t){
      if(pendingCrossing.current){
        pendingCrossing.current.next??={point,frame};
        return;
      }
      if(saving)return;
      const correcting=!!activeCapture?.correcting;
      const savePoint=(point,frame,line,first)=> {
        const marker={trackId:t.id,line:lineOffset+line,side:'crossing',frame,point,status:'saving'};
        let assignment;
        setLastContact(marker);
        return run(api.speedContact(job.id,t.id,{line,side:'crossing',frame,point,
          pair_id:first?first.pair_id:pairId||null,identify_line:!correcting,
          confirm_line:correcting,other_than_line:first?.line}),result=>{
          assignment=result.contact_assignment;
          setPairSelection({video:job.id,rider:t.id,id:assignment.pair_id||''});
          setContactPhase(1-assignment.line);
          setLastContact({...marker,line:assignment.line_offset+assignment.line,status:'saved'});
          if(correcting||first){
            setCapture(null);setMode('view');
          }else if(activeCapture){
            setCapture({...activeCapture,first:assignment});
          }
        }).then(ok=>{
          if(!ok)setLastContact({...marker,status:'not saved'});
          return assignment;
        });
      };
      const first=activeCapture?.first;
      if(activeCapture&&!correcting&&!first){
        const pending={next:null};
        pendingCrossing.current=pending;
        savePoint(point,frame,contactPhase,first).then(assigned=>{
          pendingCrossing.current=null;
          if(assigned&&pending.next){
            savePoint(pending.next.point,pending.next.frame,1-assigned.line,assigned);
          }
        });
      }else{
        savePoint(point,frame,contactPhase,first);
      }
      return;
    }
    if(speedWorkspace||saving)return;

    const [x,y]=point;
    let best = null, area = Infinity;
    for (const tr of tracks) {
      const visible=tab==='events'?!hidden(tr)&&(!focusPair||!selectedEvent||[selectedEvent.cyclist_id,selectedEvent.other_id].includes(tr.id)):shown(tr);
      if(!visible||tr.geometry_loaded===false)continue;
      const {box:b}=displayBox(tr,frame);
      if (!b || x < b[1] || x > b[3] || y < b[2] || y > b[4]) continue;
      const a = (b[3] - b[1]) * (b[4] - b[2]);
      if (a < area) { area = a; best = tr.id; }
    }
    selectTrack(best);
    if (best != null) setTab("objects");
  };

  const onBox = (box, frame) => {
    if (saving) return;
    if (extend && t && ["manual","merged"].includes(t.source)) return run(api.addKeyframe(job.id, t.id, { frame, box, track_forward_seconds:autoTrack?trackSeconds:0 }));
    const previous=new Set(tracks.map(t=>t.id));setSaving(true);setErr('');
    api.addTrack(job.id,{cls:newCls,frame,box,track_forward_seconds:autoTrack?trackSeconds:0})
      .then(next=>{setJob(next);setSel(next.tracks.find(t=>!previous.has(t.id))?.id??null);setMode('view');})
      .catch(e=>setErr(e.message)).finally(()=>setSaving(false));
  };

  return (
    <div className={speedWorkspace?"speed-workspace":"split"}>
      <div>
        <div className="review-workspace-tabs" aria-label="Video workspace">
          <button className="btn" aria-pressed={!speedWorkspace} disabled={saving} onClick={()=>{setTab('objects');setObjectTool('review');setMode('view');}}>Object review</button>
          <button className="btn" aria-pressed={speedWorkspace} disabled={!hasTimingLines||saving} onClick={()=>{
            const rider=t?.cls==='cyclist'?t:
              riders.find(r=>r.speed_contacts?.['0_crossing']||r.speed_contacts?.['1_crossing'])||riders[0];
            if(!speedWorkspace){
              setTab('objects');setObjectTool('speed');setSpeedMethodId('manual');setMode('view');
            }
            if(rider!==t)setSel(rider?.id??null);
            if(rider?.boxes?.length)jump(rider.boxes[0][0]);
          }}>Speed</button>
        </div>
        {speedWorkspace&&additionalPairs.length>0&&<label>Timing pair<select value={pairId} disabled={saving} onChange={e=>{
          setPairSelection({video:job.id,rider:t?.id,id:e.target.value});
          setSpeedMethodId('manual');setCapture(null);setMode('view');setLastContact(null);
        }}>
          {[job.timing_gate,...additionalPairs].map((pair,index)=>{
            const id=index===0?'':pair.id;
            const count=savedPairCounts.get(id);
            return <option key={pair.id} value={id}>
              Lines {index*2+1} and {index*2+2}{pair.distance_feet!=null?` · ${pair.distance_feet} ft`:''}{count?` · ${count}/2 saved`:''}
            </option>;
          })}
        </select></label>}
        {speedWorkspace&&<SpeedMethodControls riders={riders} trackId={t?.id} busy={saving} methods={methods} unavailable={speedResult?.data?.unavailable_methods} liveStatus={speedResult?.data?.live_inference?.status} methodId={selectedMethodId}
          onRider={id=>{const rider=byId.get(id);setSel(id);setCapture(null);setSpeedMethodId('manual');setMode('view');setLastContact(null);if(rider?.boxes?.length)jump(rider.speed_contacts?.['0_crossing']?.frame??rider.boxes[0][0]);}}
          onMethod={id=>{
            setSpeedMethodId(id);setMode('view');setLastContact(null);
          }}/>}
        {!hasTimingLines && <div className="banner">To estimate crossing speeds, mark the two timing lines once for this camera. <button className="link" onClick={onCalibrate}>Set timing lines</button></div>}
        {!speedWorkspace&&<><CountComparison data={analysis.count_comparison} hideNotes/>
        <div className="video-review-status">
          <span>{job.invalid_mark_review_pending?'✕ Invalid mark removed, re-review needed':job.review_completion?'✓ Video review finished':'✕ Video review pending'}</span>
          <button className="btn" disabled={saving} onClick={()=>run(api.completeReview(job.id,!job.review_completion))}>{job.review_completion?'Reopen video review':'Finish video review'}</button>
          {job.invalid_mark_review_pending&&<button className="btn" disabled={saving} onClick={()=>run(api.completeReview(job.id,true,true))}>Resolve without replacement crossings</button>}
        </div>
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
        {mode === "draw" && ["manual","merged"].includes(t?.source) && <label className="check"><input type="checkbox" checked={extend} onChange={e => setExtend(e.target.checked)} /> Add keyframes to #{t.id} ({t.cls}) instead of a new object</label>}
        </>}
        {timingVisible&&job.timing_gate&&<div className="timing-legend" aria-label="Timing line legend"><strong style={{color:'#9b6400'}}>Line {lineOffset+1} — orange</strong><strong style={{color:'#087979'}}>Line {lineOffset+2} — cyan</strong><span>Solid = marked stripe; dashed = extension.</span>{mode==='contact'&&activeCapture?.correcting&&<strong>Marking: Line {lineOffset+contactPhase+1} · front-wheel crossing</strong>}</div>}
        {!speedWorkspace&&lastContact?.trackId===sel&&mode==='contact'&&<p role="status">Red dot: line {lastContact.line+1}, {lastContact.side}, frame {lastContact.frame} · X {lastContact.point[0].toFixed(1)}, Y {lastContact.point[1].toFixed(1)} · {lastContact.status}. The dot appears only on that frame.</p>}
        {speedWorkspace&&mode==='contact'&&activeCapture?.first&&<p className="hint" role="status">
          Line {activeCapture.first.line_offset+activeCapture.first.line+1} saved.
        </p>}
        {!speedWorkspace&&mode==='contact'&&t&&<div className="hint"><strong>Object #{t.id}: click where the front tire touches the ground.</strong><p>At each line, select the first frame where the front tire’s ground contact is on or just beyond the line. Click that contact point once. Either line can be marked first. Dashed lines are the extensions. Each click saves automatically.</p><label>Contact to mark<select aria-label="Speed contact step" value={contactPhase} disabled={saving} onChange={e=>reviewContact(Number(e.target.value))}>{CONTACTS.map(([key,label],i)=><option key={key} value={i}>{t.speed_contacts?.[key]?'✓ ':''}{label}{t.speed_contacts?.[key]?` · frame ${t.speed_contacts[key].frame}`:''}</option>)}</select></label><button className="btn" onClick={()=>setMode('view')}>Done marking contacts</button><button className="link" disabled={saving} onClick={()=>run(api.speedContact(job.id,t.id,{line:0,side:"crossing",frame:0,point:[0,0],clear:true})).then(ok=>{if(ok){setContactPhase(0);setLastContact(null);}})}>Clear two crossing clicks</button><p>{CONTACTS.filter(([key])=>t.speed_contacts?.[key]).length}/2 crossings saved. Speed updates after one crossing click for each line.</p></div>}
        {saving && <p role="status">{pendingCrossing.current?'Saving the first point. You can mark the other crossing now.':'Saving correction…'}</p>}
        {mode === "draw" && (
          <p className="hint">Pause on a frame and drag a box around the object.
            {extend && ["manual","merged"].includes(t?.source) ? ` Dragging now adds a keyframe to #${t.id}; the box is interpolated between keyframes.` : " Each drag creates a new object with the chosen class. With tracking enabled, it follows forward automatically; check for drift during playback."}</p>
        )}
        {err && <p className="error" role="alert">{err}</p>}
        {geometryLoading&&<p className="muted" role="status">{speedWorkspace?'Loading cyclist boxes…':'Loading additional object tracks…'}</p>}
        <Stage src={api.videoUrl(job.id)+'?review=true'} fps={meta.fps} render={render} mode={saving&&!pendingCrossing.current?"view":mode} onPoint={speedWorkspace&&mode!=='contact'?undefined:pick} onPointUnavailable={speedWorkspace&&mode==='contact'?()=>setErr('Wait for this frame to appear, then click the crossing again.'):undefined} onBox={onBox} onFrame={frame=>{currentFrame.current=frame;}} seekTo={seekTo} frameTimes={tab==='events'?interactionTimes:null} />
        {speedWorkspace&&t&&<>
          {!!t.speed_review_warnings?.length&&<p className="hint" role="status">{t.speed_review_warnings.map(issue=>issue.message).join(' ')}</p>}
          <SpeedMethodComparison result={speedResult} method={selectedMethod || (selectedMethodId==='manual'?{id:'manual'}:null)}
            contacts={pairContacts} lineOffset={lineOffset} busy={saving} canMark={Boolean(speedPair)} hasOneSavedPoint={savedSlots.length===1}
            markingPoints={mode==='contact'&&Boolean(activeCapture)&&!activeCapture.correcting}
            onRun={runSpeedMethods}
            jump={f=>{setCapture(null);setMode('view');jump(Math.round(f));}} markLine={reviewContact}
            addPoints={()=>{
              const first=savedSlots.length===1?{pair_id:pairId||null,line:savedSlots[0],line_offset:lineOffset}:null;
              setSpeedMethodId('manual');setCapture({video:job.id,rider:t.id,first});
              setContactPhase(first?1-first.line:0);setMode('contact');setLastContact(null);setErr('');
            }}
            clearLine={slot=>run(api.speedContact(job.id,t.id,{line:slot,side:'crossing',frame:0,point:[0,0],clear_line:true,pair_id:pairId||null}))}/>
        </>}
        {!speedWorkspace&&t&&(mode==='contact'||hasSavedContacts||(speedTabVisible&&hasCrossingContacts))&&<section className="saved-speed-contacts" aria-label="Speed crossings">
          <h3>Speed crossings · object #{t.id}</h3>
          <p>Select a crossing to jump to its red dot. To adjust it, choose the correct frame and click where the tire meets the ground. Your correction saves automatically.</p>
          <table><thead><tr><th>Click</th><th>Frame / time</th><th>Image X, Y</th><th/></tr></thead><tbody>{CONTACTS.map(([key,label],i)=>{
            const corrected=t.speed_contacts?.[key],saved=crossingContacts[key];return <tr key={key}><th scope="row">{label}{saved&&<small className="facility">{corrected?'Corrected':saved.coarse?'Estimated across gap':'Estimated'}</small>}</th><td>{saved?<>Frame {saved.frame}<small className="facility">{(saved.frame/meta.fps).toFixed(3)} s</small></>:'Not marked'}</td><td>{saved?`${saved.point[0].toFixed(1)}, ${saved.point[1].toFixed(1)} px`:'—'}</td><td><button className="btn" disabled={saving} onClick={()=>reviewContact(i)} aria-label={`${saved?'Review / correct':'Mark'} ${label}`}>{saved?'Review / correct':'Mark point'}</button>{corrected&&<button className="btn danger" disabled={saving} aria-label={`Delete Line ${i+1} crossing`} onClick={()=>run(api.speedContact(job.id,t.id,{line:i,side:'crossing',frame:0,point:[0,0],clear_line:true})).then(ok=>{if(ok){setLastContact(null);setContactPhase(i);}})}>Delete</button>}</td></tr>;
          })}</tbody></table>
        </section>}

      </div>

      {!speedWorkspace&&<aside className={`panel review-panel${tab==='objects'?' objects-panel':''}`}>
        <nav className="tabs" aria-label="Panels">
          {[["objects", `Objects (${tracks.filter((x) => !hidden(x)).length})`], ["events", `Interactions (${events.length})`], ["summary", "Summary"]].map(([k, label]) => (
            <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{label}</button>
          ))}
        </nav>

        {tab === "objects" && (
          <>
            <section className="bulk-controls" aria-label="Bulk object actions">
              <button className="btn" disabled={saving} aria-pressed={bulkMode} onClick={()=>{setBulkMode(!bulkMode);setBulkIds([]);setBulkMessage('');setMode('view');}}> {bulkMode?'Done selecting':'Select multiple objects'}</button>
              {bulkMode&&<>
                <p role="status">{selectedIds.length} {selectedIds.length===1?'object':'objects'} selected</p>
                <div className="btns"><button className="btn" disabled={saving||!selectable.length} onClick={()=>setBulkIds(selectable.map(x=>x.id))}>Select all shown ({selectable.length})</button><button className="btn" disabled={saving||!selectedIds.length} onClick={()=>setBulkIds([])}>Clear selection</button></div>
                <div className="bulk-class"><label>Change selected class to<select aria-label="Bulk object class" disabled={saving} value={bulkClass} onChange={e=>setBulkClass(e.target.value)}>{CLASSES.map(c=><option key={c} value={c}>{c==='person'?'Pedestrian (person)':c}</option>)}</select></label><button className="btn" disabled={saving||!selectedIds.length} onClick={()=>applyBulk('set_class')}>Apply class</button></div>
                {canMerge&&<button className="btn primary" disabled={saving} onClick={mergeSelection}>Merge into #{mergeKeep}</button>}
                <button className="btn danger" disabled={saving||!selectedIds.length} onClick={()=>applyBulk('delete')}>Delete selected ({selectedIds.length})</button>
              </>}
              {bulkMessage&&<p role="status">{bulkMessage}</p>}
            </section>
            {mergeNotice&&<p className="hint" role="status">Merged #{mergeNotice.source} into #{mergeNotice.target}. The combined object uses ID #{mergeNotice.target}; #{mergeNotice.source} is retained in merge history.</p>}
            {!bulkMode && !t && <section className="editor"><p className="muted">Select an object to review it.</p><div className="btns"><button className="btn danger" disabled>Delete object</button><button className="btn" disabled>Mark reviewed</button><button className="btn" disabled>Go to start</button></div></section>}
            {!bulkMode && t && (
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
                  {[["review","Class & tracking"],["identity","Merge IDs"]].map(([key,label])=><button key={key} id={`object-tool-${key}`} role="tab" aria-selected={objectTool===key} aria-controls="object-tool-content" onClick={()=>setObjectTool(key)}>{label}</button>)}
                </nav>
                <div id="object-tool-content" role="tabpanel" aria-labelledby={`object-tool-${objectTool}`} className={`object-tool-card tool-${objectTool}`}>
                  {objectTool==='review'&&<><h4>Classification & tracking</h4><ModelEvidence evidence={analysis.model_evidence?.[String(t.id)]} track={t}/>
                <label className="field">Class
                  <select disabled={saving} value={t.cls} onChange={(e) => run(api.patchTrack(job.id, t.id, { cls: e.target.value }))}>
                    {CLASSES.map((c) => <option key={c}>{c}</option>)}
                  </select>
                </label>
                {t.orig_cls && t.orig_cls !== t.cls && <p className="muted">Original pipeline label: {t.orig_cls}. Current class: {t.cls}.</p>}
                {t.suppressed && <p className="muted">Auto-hidden: this person is riding a bicycle.</p>}                  </>}
                  {objectTool==='speed'&&speedEligible(t)&&<><h4>Speed measurement</h4>
                <SpeedEditor markLine={reviewContact} measure={job.timing_gate?()=>reviewContact(Math.max(0,CONTACTS.findIndex(([key])=>!t.speed_contacts?.[key]))):null} jump={f=>{setShowTimingLines(true);jump(f);}} measurements={measurements} bind={id=>run(api.linkTiming(job.id,t.id,id))} key={t.id} track={t} analysis={analysis} preview={speedPreviews[t.id]} busy={saving} save={body=>run(api.setSpeed(job.id,t.id,body))}/>
                  </>}
                  {objectTool==='identity'&&<>
                <div className="identity-form"><h4>Merge duplicate tracks</h4><p>Keep one existing ID for the same road user. Both tracks must have the same class. Manual and detector tracks can be combined. Manual correction boxes take priority; otherwise the kept object wins on overlapping frames. Missing observations stay unfilled; optional display estimates can bridge short gaps.</p><label>Keep ID<input aria-label="Keep tracking ID" type="number" min="1" value={mergeTarget} onChange={e=>setMergeTarget(e.target.value)}/></label><button disabled={saving||!mergeTarget||Number(mergeTarget)===t.id} onClick={async()=>{const target=Number(mergeTarget);const sourceId=t.id;const kept=byId.get(target);if(await run(api.mergeTrack(job.id,sourceId,target))){setSel(target);setObjectTool('review');setMode('view');setBulkIds([]);setBulkMessage('');setClassFilter(values=>values.includes(t.cls)?values:[...values,t.cls]);setMergeNotice({source:sourceId,target});jump(Math.min(t.boxes[0][0],kept?.boxes?.[0]?.[0]??t.boxes[0][0]));}}}>Merge #{t.id} into #{mergeTarget||'…'}</button></div>
                {job.track_merge_history?.filter(r=>!r.undone).slice(-1).map(r=><button key={r.id} disabled={saving} onClick={()=>run(api.undoMerge(job.id,r.id))}>Undo merge #{r.source_id} → #{r.target_id}</button>)}
                  </>}
                </div>
              </section>
            )}
            <fieldset className="class-filters"><legend>Show object classes</legend><div className="filter-checks">{CLASSES.map(c=><label className="check" key={c}><input type="checkbox" aria-label={`Show ${c==='person'?'pedestrians':c}`} checked={classFilter.includes(c)} onChange={e=>{setClassFilter(values=>e.target.checked?[...values,c]:values.filter(v=>v!==c));setSel(null);setMode('view');}}/>{c==='person'?'Pedestrians':c.charAt(0).toUpperCase()+c.slice(1)}</label>)}</div><button className="link" onClick={()=>setClassFilter([...CLASSES])}>Select all classes</button></fieldset>
            <ul className="list">
              {tracks.filter(shown).map((x) => {
                const sp = speedEligible(x)?analysis.speeds[x.id]:null;
                const preview=speedPreviews[x.id];
                const hasPreview=preview?.mph!=null;
                const calculating=['running','available'].includes(preview?.status);
                const speedNote=hasPreview?preview.method:calculating?'Automatic methods are running or queued.':
                  analysis.speed_status?.[x.id]||'No eligible measurement yet. Select this object for measurement options.';
                return (
                  <li key={x.id} className={bulkMode?'bulk-object-row':''}>
                    {bulkMode&&<input type="checkbox" aria-label={`Select object ${x.id}`} disabled={saving||hidden(x)||Boolean(x.merged_into)} checked={selectedSet.has(x.id)} onChange={e=>setBulkIds(ids=>e.target.checked?[...ids,x.id]:ids.filter(id=>id!==x.id))}/>}
                    <button className={x.id === sel ? "row on" : "row"} disabled={saving} onClick={() => { if(bulkMode){if(!hidden(x)&&!x.merged_into)setBulkIds(ids=>ids.includes(x.id)?ids.filter(id=>id!==x.id):[...ids,x.id]);}else{selectTrack(x.id); jump(x.boxes[0][0]);} }}>
                      <i style={{ background: COLORS[x.cls] }} />
                      <span>#{x.id} {x.cls}<small className="facility">{analysis.facilities?.[x.id] || x.facility || "unassigned"}</small>{speedEligible(x)&&!sp&&<small className="speed-unavailable-reason">{speedNote}</small>}{sp?.coarse_timing&&sp.timing_bound_mph&&<small className="speed-unavailable-reason">Timing range {sp.timing_bound_mph[0].toFixed(1)}–{sp.timing_bound_mph[1].toFixed(1)} mph · gap {sp.maximum_crossing_gap_s.toFixed(2)} s</small>}{sp?.equivalent_rate&&<small className="speed-unavailable-reason">Outside marked corridor: assumed-distance rate; actual detour speed unknown.</small>}</span>
                      <span className="meta" title={sp?analysis.speed_status?.[x.id]:speedNote}>
                        {sp ? `${Number(sp.median_mph).toFixed(1)} mph${sp.source==='reviewed_override'?' · reviewed':sp.equivalent_rate?' equiv. · extended/detour':sp.coarse_timing?' · coarse estimate':sp.source==='reviewed_gate_contacts'?' · contact timing':sp.source==='manual_path_gate'?' · box estimate':sp.source==='mixed_gate_contacts'?' · one corrected crossing':sp.source==='automatic_gate'?' · line estimate':''}` : hasPreview?`${preview.mph.toFixed(2)} mph`: calculating?"Calculating speed…":speedEligible(x)?"Speed unavailable":""}{x.source === "manual" ? " manual" : ""}
                        {hidden(x) ? " hidden" : ""}{x.reviewed ? " ✓" : ""}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </>
        )}

        {tab === "events" && <section className="editor frozen-actions interaction-controls">
          <h3>Interactions</h3><div className="btns"><label className="check"><input type="checkbox" checked={focusPair} onChange={e=>setFocusPair(e.target.checked)}/>Only show selected pair</label><label className="check"><input type="checkbox" disabled={!selectedEvent} checked={showTrajectories} onChange={e=>setShowTrajectories(e.target.checked)}/>Show selected pair trajectories</label></div>{showTrajectories&&<p className="muted">Dots show observed positions; dashed trails show inferred paths when enabled. These are image paths, not measured road paths.</p>}<p>Watch each pair before deciding. A listed pair is not a confirmed near miss.</p>
          <p role="status">{!analysis.pixel_interactions?'Calibrated analysis':analysis.pixel_interactions.status==='not_performed'?'Analysis not performed: '+analysis.pixel_interactions.reason:analysis.pixel_interactions.status==='insufficient_evidence'?'Insufficient tracking evidence':`${analysis.pixel_interactions.pairs_evaluated||0} pairs checked · ${analysis.events.length} candidates${analysis.pixel_interactions.insufficient_evidence_pairs?` · ${analysis.pixel_interactions.insufficient_evidence_pairs} pairs have incomplete timing evidence`:''}`}</p>
          <div className="btns"><button className="btn" disabled={interactionLoading} onClick={refreshInteractions}>{interactionLoading?'Updating interactions…':'Refresh interactions'}</button></div>
          <details><summary>Flag a possible near miss manually</summary><p>Use the current video frame. This saves your observation without inventing TTC, PET or a risk percentage.</p><label>First object<select aria-label="Flag first object" value={flagSubject} onChange={e=>setFlagSubject(e.target.value)}><option value="">Choose object</option>{tracks.filter(x=>!hidden(x)).map(x=><option key={x.id} value={x.id}>#{x.id} {x.cls}</option>)}</select></label><label>Second object<select aria-label="Flag second object" value={flagOther} onChange={e=>setFlagOther(e.target.value)}><option value="">Choose object</option>{tracks.filter(x=>!hidden(x)).map(x=><option key={x.id} value={x.id}>#{x.id} {x.cls}</option>)}</select></label><label>Note<input value={flagNote} onChange={e=>setFlagNote(e.target.value)}/></label><button className="btn" disabled={saving||!flagSubject||!flagOther||flagSubject===flagOther} onClick={()=>run(api.flagEncounter(job.id,{subject_id:Number(flagSubject),other_id:Number(flagOther),frame:currentFrame.current,note:flagNote}))}>Save possible near miss</button></details>
          {job.manual_encounters?.map(e=><p key={e.id}>Manually flagged: #{e.subject_id} + #{e.other_id} · frame {e.frame}. {e.note} <button className="link" onClick={()=>jump(e.frame)}>Show moment</button> · No metric assigned.</p>)}
          <div className="interaction-bulk-controls" aria-label="Bulk interaction actions">
            <button className="btn" disabled={saving} aria-pressed={eventBulkMode} onClick={()=>{setEventBulkMode(!eventBulkMode);setEventBulkKeys([]);setEventBulkMessage('');}}>{eventBulkMode?'Done selecting interactions':'Select multiple interactions'}</button>
            {eventBulkMode&&<><p role="status">{selectedEventKeys.length} selected</p><div className="btns"><button className="btn" disabled={saving||!filteredEvents.length} onClick={()=>setEventBulkKeys(filteredEvents.map(e=>e.key))}>Select all shown ({filteredEvents.length})</button><button className="btn" disabled={saving||!selectedEventKeys.length} onClick={()=>setEventBulkKeys([])}>Clear interaction selection</button></div><div className="btns"><button className="btn" disabled={saving||!selectedEventKeys.length} onClick={()=>applyEventBulk('confirmed')}>Keep selected</button><button className="btn" disabled={saving||!selectedEventKeys.length} onClick={()=>applyEventBulk('rejected')}>Dismiss selected</button><button className="link" disabled={saving||!selectedEventKeys.length} onClick={()=>applyEventBulk('auto')}>Mark selected unreviewed</button></div></>}
            {eventBulkMessage&&<p role="status">{eventBulkMessage}</p>}
          </div>
          {!eventBulkMode&&selectedEvent&&<><label className="field">Selected pair<select aria-label="Selected interaction" value={selectedEvent.key} onChange={e=>setEventKey(e.target.value)}>{filteredEvents.map(e=><option key={e.key} value={e.key}>#{e.cyclist_id} + #{e.other_id} · {clock(e.review_time_s??e.estimated_time_s??e.time_s)}</option>)}</select></label>
          <p className="muted">{interactionTimes?.length?`Exact review uses recorded frame timestamps.`:interactionTimes===null?'Loading recorded frame timestamps…':'Recorded timestamps unavailable; nominal-FPS playback only. Exact evidence navigation is disabled.'}</p><div className="btns"><button className="btn primary" disabled={!interactionTimes?.length} onClick={()=>jump(selectedEvent.review_frame??selectedEvent.estimated_frame??selectedEvent.frame)}>Show moment</button><button className="btn" disabled={saving} onClick={()=>run(api.reviewMoment(job.id,selectedEvent.key,currentFrame.current))}>Use current frame as moment</button><button className="btn" disabled={saving} onClick={()=>run(api.setEvent(job.id,selectedEvent.key,selectedEvent.status==='confirmed'?'auto':'confirmed'))}>{selectedEvent.status==='confirmed'?'Kept for review ✓':'Keep: close interaction'}</button><button className="btn" disabled={saving} onClick={()=>run(api.setEvent(job.id,selectedEvent.key,selectedEvent.status==='rejected'?'auto':'rejected'))}>{selectedEvent.status==='rejected'?'Dismissed ✓':'Dismiss: unrelated'}</button></div></>}
          <details className="interaction-legend"><summary>What do these results and buttons mean?</summary><dl>
            <dt>Show moment</dt><dd>Jump to the saved review frame. Use current frame as moment corrects this bookmark without changing the calculations.</dd>
            <dt>Keep: close interaction</dt><dd>The two road users appear physically close or one avoids the other. Save for further review; this does not prove a near miss. Click again to undo.</dd>
            <dt>Dismiss: unrelated</dt><dd>They stay far apart, follow separate paths, or the pairing is a tracking error. Click again to undo.</dd>
            <dt>TTC</dt><dd>Time until estimated areas overlap if current movement continues. Looks up to five seconds ahead.</dd>
            <dt>PET</dt><dd>Time between one road user leaving a shared area and the other entering. Smaller gaps deserve attention.</dd>
            <dt>Image overlap</dt><dd>Both appear in the same image area at once. Perspective or occlusion can cause this; it is not a sequential PET or proof of collision.</dd>
            <dt>Near-miss confidence</dt><dd>Not available: no validated risk classifier or independently labelled near-miss test set supports a percentage. Detector confidence is a different score.</dd><dt>Not enough observations</dt><dd>Tracking is missing reliable frames. This does not mean safe or dangerous.</dd>
          </dl><p>{analysis.pixel_interactions?'These estimates use image positions and real video timestamps, not measured road geometry. A review outline or timing-line distance does not establish lateral distances.':'These results use the existing ground-plane calibration and assumed footprints.'} No automatic near-miss classification is applied.</p></details>
          <label className="field">Show comparisons<select aria-label="Interaction comparison filter" value={interactionView} onChange={e=>setInteractionView(e.target.value)}><option value="all">All candidates</option><option value="approach">Predicted approach</option><option value="sequential">Sequential passage</option><option value="overlap">Image overlap</option><option value="kept">Kept for review</option><option value="dismissed">Dismissed</option><option value="unreviewed">Not reviewed</option></select></label>
          {analysis.pixel_interactions&&<details><summary>Advanced settings</summary><label className="check"><input type="checkbox" checked={showInteractionArea} onChange={e=>setShowInteractionArea(e.target.checked)}/>Show review area</label><InteractionScope key={job.id} job={job} busy={saving} save={body=>run(api.setInteractionSettings(job.id,body))}/></details>}
        </section>}
        {tab === "summary" && <section className="editor frozen-actions"><h3>Summary exports</h3><div className="btns"><a className="btn" href={api.exportUrl(job.id,"csv")}>Download CSV</a><a className="btn" href={api.exportUrl(job.id,"json")}>Download JSON</a></div></section>}
        {tab === "events" && <ul className="list interaction-list">
          {analysis.events.length===0&&<li className="muted pad">{!analysis.pixel_interactions?'No interactions found by the calibrated analysis.':analysis.pixel_interactions.status==='not_performed'?'Analysis not performed: '+analysis.pixel_interactions.reason:analysis.pixel_interactions.status==='insufficient_evidence'||analysis.pixel_interactions.insufficient_evidence_pairs>0?'Insufficient tracking evidence. No supported candidate could be established; this does not mean no near miss occurred.':'Analysis completed: no supported interactions found in the review area.'}</li>}
          {!!analysis.events.length&&!filteredEvents.length&&<li className="muted pad">No pairs match this filter.</li>}
          {filteredEvents.map(e=><li key={e.key} className={`event ${e.status}`}>
            {eventBulkMode&&<label className="interaction-select"><input type="checkbox" aria-label={`Select interaction ${e.key}`} disabled={saving} checked={selectedEventSet.has(e.key)} onChange={ev=>setEventBulkKeys(keys=>ev.target.checked?[...keys,e.key]:keys.filter(k=>k!==e.key))}/>Select pair #{e.cyclist_id} + #{e.other_id}</label>}
            <button disabled={saving} className={selectedEvent?.key===e.key?'row on':'row'} onClick={()=>{setEventKey(e.key);jump(e.review_frame??e.estimated_frame??e.frame);}}><span>{e.subject_cls==='person'?'Pedestrian':e.subject_cls||'cyclist'} #{e.cyclist_id} + {e.other_cls==='person'?'pedestrian':e.other_cls} #{e.other_id}<small className="facility">{e.mode==='pixel_approximate'?interactionReason(e):'Calibrated comparison'} · {clock(e.review_time_s??e.estimated_time_s??e.time_s)} playback</small></span><span className="meta">{e.status==='confirmed'?'Kept ✓':e.status==='rejected'?'Dismissed':'Not reviewed'}</span></button>
            {e.mode==='pixel_approximate'?<InteractionMetrics event={e} onJump={interactionTimes?.length?frame=>{setEventKey(e.key);jump(frame);}:undefined}/>:<p className="muted pad">{e.min_dist_m} m closest · TTC {e.min_ttc_s!=null?`${e.min_ttc_s.toFixed(2)} s`:'unavailable'} · PET {e.metrics?.sampled_occupancy_pet_s!=null?`${e.metrics.sampled_occupancy_pet_s.toFixed(2)} s`:'unavailable'}</p>}
          </li>)}
          {!!analysis.pixel_interactions&&<li className="pad"><details><summary>Calculation details & full results</summary><p>The footprint is the box width × bottom 15% of its height. Shared-area cells are {analysis.pixel_interactions.cell_size_px?.toFixed(1)||'unknown'} px wide. TTC needs continuous observed samples spanning at least 0.10 s; missing frames are not filled. PET searches up to 10 s apart. Grid size is a spatial approximation, not a danger-distance threshold.</p><p>Perspective, occlusion, assumed footprints and constant-motion prediction can produce false candidates. Same-direction passing needs reliable lateral geometry to assess physical clearance.</p><a className="btn" href={api.exportUrl(job.id,'json')}>Download full results</a></details></li>}
        </ul>}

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
            <p>{events.length} candidates retained ({analysis.events.filter((e) => e.status === "confirmed").length} kept for review)</p>

          </div>
        )}
      </aside>}
    </div>
  );
}
