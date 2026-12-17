import {useEffect,useState} from 'react';
import {api} from './api';
import registry from '../../config/speed_methodologies.json';

const frameText = frame => Number(frame.toFixed(2));
const signed = (n,digits) => `${n>=0?'+':''}${n.toFixed(digits)}`;
const liveMethods=new Set(['direction_shift','ridge','logistic','resnet18','line_strip','pose']);
const needsLive=data=>data.methods.some(method=>liveMethods.has(method.id)&&(method.crossings.length<2||method.recovered||method.cached_images));
const confidenceLabel=value=>value ? value[0].toUpperCase()+value.slice(1)+' confidence' : 'Confidence unavailable';
const assistLabel=value=>value==='human-assisted'?'Human-assisted':'Fully automatic';
function Evidence({point}){
  if(!point?.origin)return null;
  const label={observed:'Observed',interpolated:'Interpolated',extrapolated:'Extrapolated',unverified:'Support unverified'}[point.origin];
  const direction=point.basis?.endsWith('reverse')?' · reverse time':point.basis?.endsWith('forward')?' · forward':'';
  return <>
    <div className="crossing-evidence"><strong>{label}{direction}</strong>
      <span data-confidence={point.confidence}>{confidenceLabel(point.confidence)}</span></div>
    <small>{assistLabel(point.assistance)}{point.recovery?' · recovered crossing':''}</small>
    {point.basis?.startsWith('own opposite')&&<small>Projected from this method’s other crossing</small>}
    {point.recovery&&point.stagnant_boxes>0&&<small>Motion fit excluded {point.stagnant_boxes} stationary edge positions.</small>}
  </>;
}
const livePollMs=1000;

export function useSpeedMethods(job,trackId,enabled,pairId){
  const [result,setResult]=useState(null);
  const [poll,setPoll]=useState(0);
  const key=`${job.id}:${trackId}:${job.review_revision||''}:${job.edit_version||0}:${pairId}`;
  useEffect(()=>{
    if(!enabled||trackId==null)return;
    const controller=new AbortController();
    let active=true,timer,started=false;
    const load=async()=>{
      try{
        const data=await api.speedMethods(job.id,trackId,false,pairId,controller.signal);
        if(!active)return;
        setResult({key,data});
        if(data.live_inference?.status==='available'&&needsLive(data)&&!started){
          started=true;
          try{
            const status=await api.runSpeedMethods(job.id,trackId,pairId);
            if(!active)return;
            setResult({key,data:{...data,live_inference:status}});
            timer=setTimeout(load,status.status==='ready'?0:livePollMs);
          }catch(err){
            if(active)setResult({key,data,runError:err.message});
          }
        }else if(data.live_inference?.status==='running'){
          timer=setTimeout(load,livePollMs);
        }
      }catch(err){
        if(active)setResult(current=>current?.key===key&&current.data?{...current,runError:err.message}:{key,error:err.message});
      }
    };
    load();
    return ()=>{active=false;controller.abort();clearTimeout(timer);};
  },[enabled,key,job.id,trackId,poll,pairId]);
  const run=()=>{
    api.runSpeedMethods(job.id,trackId,pairId).then(()=>setPoll(n=>n+1)).catch(err=>
      setResult(current=>current?.key===key?{...current,runError:err.message}:current));
  };
  return [result?.key===key?result:null,run];
}

export function SpeedMethodControls({riders,trackId,onRider,methods,unavailable=[],methodId,onMethod,busy,liveStatus}){
  const pending=['available','running'].includes(liveStatus);
  return <div className="speed-workspace-controls">
    <label>Rider <select value={trackId??''} disabled={busy||!riders.length} onChange={e=>onRider(Number(e.target.value))}>
      {trackId==null&&<option value="">{riders.length?'Choose a cyclist':'No cyclists'}</option>}
      {riders.map(r=>{
        const reviewed=[r.speed_contacts,...Object.values(r.timing_pair_contacts||{})]
          .some(marks=>marks?.['0_crossing']&&marks?.['1_crossing']);
        return <option key={r.id} value={r.id}>{reviewed?'✓ ':''}Cyclist #{r.id}{reviewed?' · two saved marks':''}</option>;
      })}
    </select></label>
    <label>Speed method <select value={methodId} onChange={e=>onMethod(e.target.value)} disabled={!methods.length}>
      {(methods.length?methods:[{id:'manual',name:registry.manual.name}]).map(item=><option key={item.id} value={item.id}>{item.mph!=null?'✓':pending&&item.id!=='manual'?'…':'✕'} {item.name}</option>)}
      {unavailable.map(item=><option key={item.id} value={item.id} disabled>✕ {item.name} · {item.reason}</option>)}
    </select></label>
  </div>;
}

export default function SpeedMethodComparison({result,method,lineOffset=0,jump,markLine,addPoints,clearLine,contacts,busy,canMark,hasOneSavedPoint,markingPoints,onRun}){
  const comparison=result?.data;
  const manual=method?.id==='manual';
  const live=comparison?.live_inference;
  const current=comparison?.current;
  const comparable=comparison?.methods.filter(item=>item.difference_mph!=null)??[];
  const closest=Math.min(...comparable.map(item=>Math.abs(item.difference_mph)));
  const leaders=comparable.filter(item=>Math.abs(Math.abs(item.difference_mph)-closest)<1e-9);
  const pending=live?.status==='available'||live?.status==='running';
  const source={reviewed_gate_contacts:registry.manual.name,reviewed_override:'Reviewed override',
    mixed_gate_contacts:'Manual mark + automatic crossing',automatic_gate:'Automatic gate timing',
    automatic_gate_coarse:'Automatic gate timing · interpolated',manual_path_gate:'Automatic gate timing · manual boxes'};

  return <section className="speed-crossing-results" aria-label="Selected method crossings">
    {result?.error&&<p role="alert">{result.error}</p>}
    {result?.runError&&<p role="alert">{result.runError}</p>}
    {live?.status==='running'&&<p role="status">Running live crossing methods for this rider…</p>}
    {live?.status==='failed'&&<p role="alert">{live.reason}</p>}
    {live?.status==='unavailable'&&live.reason&&<p className="speed-crossing-note">{live.reason}</p>}
    {(live?.status==='failed'||(live?.status==='available'&&result?.runError))&&needsLive(comparison)&&
      <button className="btn" onClick={onRun}>{live.status==='failed'?'Retry live methods':'Run live methods'}</button>}
    {!result&&<p role="status">Loading speed and timing details…</p>}
    {current?.mph!=null&&<p className="speed-crossing-note"><strong>{registry.current.name}</strong> · {current.mph.toFixed(2)} mph · {source[current.source]||current.source?.replaceAll('_',' ')||'Source unavailable'}</p>}
    {leaders.length>0&&<p className="speed-crossing-note">
      Closest to manual for this pair: {leaders.map(item=>item.name).join(', ')} · {closest.toFixed(2)} mph difference
      {!comparison.manual_reference_independent&&' · Review comparison'}
    </p>}
    {method?.name&&<div className="speed-result-heading">
      <div><strong>{method.mph==null?(pending&&!manual?'Calculating speed…':'Speed unavailable'):`${method.mph.toFixed(2)} mph`}</strong>
        {method.difference_mph!=null&&<span>{signed(method.difference_mph,2)} mph vs manual</span>}
        {!manual&&<small className="speed-reliability">{method.accepted?'Accepted automatically':'Needs review'}</small>}</div>
      {comparison?.distance_feet!=null&&<small>{comparison.distance_feet} ft gate{method.elapsed_s!=null&&` · ${method.elapsed_s.toFixed(3)} s · ${method.clock}`}</small>}
    </div>}
    {!manual&&method?.crossings?.length>0&&<div className="speed-source">
      <strong>{assistLabel(method.assistance)}</strong>
      {method.confidence&&<span data-confidence={method.confidence}>{confidenceLabel(method.confidence)}</span>}
      {method.recovered&&<span>Missing crossings recovered</span>}
    </div>}
    {method?.cached_images&&<p className="speed-crossing-note">Using matching cached image predictions until video inference is available.</p>}
    {method?.historical&&<details className="speed-workspace-details">
      <summary>Historical research prediction{method.historical.mph!=null&&` · ${method.historical.mph.toFixed(2)} mph`}</summary>
      Saved separately from this live prediction. {Object.entries(method.historical.frames).map(([line,f])=><span key={line}>Physical line {line} · frame {frameText(f)} </span>)}
    </details>}
    {method?.reason&&<p className="speed-crossing-note">{method.reason}</p>}
    {canMark&&<button className="btn primary" disabled={busy||markingPoints} onClick={addPoints}>
      {markingPoints?'Click a crossing on the video':hasOneSavedPoint?'Add missing point':'Add two points'}
    </button>}
    <div className="speed-crossing-cards">
      {[0,1].map(slot=>{
        const point=method?.crossings?.find(mark=>mark.slot===slot);
        const saved=contacts?.[`${slot}_crossing`];
        const frame=point?.frame??(manual?saved?.frame:null);
        const reason=method?.line_notes?.[slot];
        return <div className="speed-crossing-card" key={slot}>
          <strong>Line {lineOffset+slot+1}</strong>
          {frame!=null?<button className="link" onClick={()=>jump(frame)}>Frame {frameText(frame)}</button>:<span>{manual?'No saved mark':'No crossing estimate'}</span>}
          {manual&&frame!=null?<small>Manual tire-contact mark</small>:<Evidence point={point}/>}
          {point?.difference_frames!=null&&<small>{signed(point.difference_frames,2)} frames vs manual</small>}
          {reason&&<small>{reason}</small>}
        </div>;
      })}
    </div>
    {!manual&&method?.confidence&&<small className="speed-crossing-note">Confidence reflects trajectory support. Check estimates against the video before accepting them.</small>}
    {manual&&canMark&&<details className="speed-workspace-details">
      <summary>Correct or clear a point</summary>
      {[0,1].map(slot=><div className="btns" key={slot}>
        <button className="btn" disabled={busy} onClick={()=>markLine(slot)}>Set Line {lineOffset+slot+1} explicitly</button>
        {contacts?.[`${slot}_crossing`]&&<button className="btn quiet danger" disabled={busy} onClick={()=>clearLine(slot)}>Clear Line {lineOffset+slot+1}</button>}
      </div>)}
    </details>}
    {Object.entries(comparison?.guided_recovery?.[method?.id]||{}).map(([source,proposal])=>
      <details className="speed-workspace-details" key={source}>
        <summary>{source==='assisted'?'Manual-assisted recovery':'Automatic recovery'} · review
          {proposal.mph!=null&&` · ${proposal.mph.toFixed(2)} mph`}</summary>
        <p>Each point was estimated by this method in a window guided by an existing crossing.</p>
        {proposal.crossings.map(point=><div key={point.slot}>
          <button className="link" onClick={()=>jump(point.frame)}>Inspect Line {lineOffset+point.slot+1} · frame {frameText(point.frame)}</button>
          {point.review_reason&&<small> · {point.review_reason}</small>}
        </div>)}
      </details>)}
    {method?.id==='original_box'&&comparison?.review_box_crossings?.length>0&&
      <details className="speed-workspace-details">
        <summary>Supplemental detector crossings for review</summary>
        <p>RT-DETR recovered a bracket from adjacent boxes. These experimental points are separate from Original Bounding Box scores.</p>
        {comparison.review_box_crossings.map(point=><button className="link" key={point.slot} onClick={()=>jump(point.frame)}>
          Inspect Line {lineOffset+point.slot+1} · frame {frameText(point.frame)}
        </button>)}
      </details>}
  </section>;
}
