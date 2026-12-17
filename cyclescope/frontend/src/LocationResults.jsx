import {lazy,Suspense} from 'react';
const HomographyReview=lazy(()=>import('./HomographyReview'));
import {useEffect,useRef,useState} from 'react';
import LocationSpeedMethods from './LocationSpeedMethods';
import FrozenSpeedHoldout from './FrozenSpeedHoldout';
import {SpeedReviewQueue} from './LocationSpeedSummary';
import registry from '../../config/speed_methodologies.json';

const number=value=>value==null?'—':Number(value).toFixed(2);
const percent=value=>value==null?'—':`${(value*100).toFixed(1)}%`;
const difference=value=>value==null?'—':`${value>0?'+':''}${value}`;

const segmentColors=['#005ab5','#f28e00','#007a52','#a82b82','#6741d9','#bf382a'];

function SegmentPie({segments,selected,onSelect}){
  const occupied=segments.filter(item=>item.cyclists>0);
  const total=occupied.reduce((sum,item)=>sum+item.cyclists,0);
  let boundary=0;
  const slices=occupied.map((item,index)=>{
    const start=boundary;
    boundary+=100*item.cyclists/total;
    const color=segmentColors[index%segmentColors.length];
    const separator=occupied.length>1?Math.min(.55,(boundary-start)*.12):0;
    const range=separator
      ?`white ${start}% ${start+separator}%, ${color} ${start+separator}% ${boundary}%`
      :`${color} ${start}% ${boundary}%`;
    return {...item,color,range};
  });
  return <div>
    <strong>Saved cyclist segments</strong>
    {slices.length>0?<><div className="segment-breakdown">
      <div className="segment-pie" aria-hidden="true" style={{background:`conic-gradient(${slices.map(item=>item.range).join(',')})`}}/>
      <ul>{slices.map(item=><li key={item.name}>
        <button type="button" aria-pressed={selected===item.name} onClick={()=>onSelect(selected===item.name?'':item.name)}>
          <i aria-hidden="true" style={{background:item.color}}/>{item.name}
          <span>{item.cyclists} · {percent(item.cyclists/total)}</span>
        </button>
      </li>)}</ul>
    </div><small>Share of saved segment memberships. A cyclist can appear in more than one segment.</small></>:<span>None saved</span>}
  </div>;
}

export default function LocationResults({location}){
  const [section,setSection]=useState('overview');
  const [queueIssue,setQueueIssue]=useState('all');
  const [data,setData]=useState(null),[busy,setBusy]=useState(true),[error,setError]=useState('');
  const [timeOfDay,setTimeOfDay]=useState('all'),[segment,setSegment]=useState(''),[revision,setRevision]=useState(0);
  const onHoldout=section==='holdout';
  const hasHoldout=['Pleasant Hill Path','Rinehart Path','West Orange Path'].includes(location);
  const includeSpeedInventory=section==='speed'||section==='queue';
  const includeQuality=!includeSpeedInventory;
  const snapshots=useRef(new Map());
  const scopeKey=JSON.stringify([location,timeOfDay,segment]);
  const snapshotKey=JSON.stringify([scopeKey,includeSpeedInventory]);
  useEffect(()=>{
    if(onHoldout||includeSpeedInventory||snapshots.current.has(JSON.stringify([scopeKey,true])))return;
    const controller=new AbortController();
    const params=new URLSearchParams({location,time_of_day:timeOfDay,include_quality:'false',
      include_speed_inventory:'true',allow_stale:'true',cache_only:'true'});
    if(segment)params.set('segment',segment);
    fetch(`/api/location-review-results?${params}`,{signal:controller.signal}).then(response=>
      response.ok?response.json():null).then(result=>{
      if(result&&!controller.signal.aborted){
        snapshots.current.set(JSON.stringify([scopeKey,true]),result);
      }
    }).catch(()=>{});
    return()=>controller.abort();
  },[scopeKey,location,timeOfDay,segment,includeSpeedInventory,onHoldout]);
  useEffect(()=>{
    if(onHoldout){setBusy(false);setError('');return;}
    const controller=new AbortController();
    const load=async()=>{
      setBusy(true);setError('');
      const previous=snapshots.current.get(snapshotKey);
      if(previous)setData(previous);
      try{
        const params=new URLSearchParams({location,time_of_day:timeOfDay});
        if(segment)params.set('segment',segment);
        params.set('include_quality',String(includeQuality));
        params.set('include_speed_inventory',String(includeSpeedInventory));
        const request=async()=>{
          const response=await fetch(`/api/location-review-results?${params}`,{cache:'no-store',signal:controller.signal});
          if(!response.ok)throw new Error('Could not load results. Please retry.');
          return response.json();
        };
        params.set('allow_stale','true');
        let result=await request();
        if(result.cached_snapshot?.refreshing&&!controller.signal.aborted){
          snapshots.current.set(snapshotKey,result);
          setData(result);
          params.delete('allow_stale');
          result=await request();
        }
        if(controller.signal.aborted)return;
        if(segment&&!result.segments?.some(item=>item.name===segment&&item.cyclists>0)){
          setSegment('');
          return;
        }
        snapshots.current.set(snapshotKey,result);
        setData(result);
      }catch(e){
        if(!controller.signal.aborted)setError(e.message);
      }finally{
        if(!controller.signal.aborted)setBusy(false);
      }
    };
    load();
    return()=>controller.abort();
  },[location,timeOfDay,segment,revision,includeQuality,includeSpeedInventory,snapshotKey,onHoldout]);

  const a=data?.aggregate, agreement=data?.cyclist_agreement;
  const segments=data?.segments||[], occupied=segments.filter(item=>item.cyclists>0);
  const references=data?.speed_references||[];
  const workbookFacilities=[...new Set(references.flatMap(ref=>ref.facilities||[]))].sort();
  const scoped=Boolean(data?.selected_segment);
  const openQueue=issue=>{setQueueIssue(issue);setSection('queue');};
  const manualMean=a?.manual_mean_mph;
  return <section className="results-page">
    <a className="btn quiet" href="#/library">← Video library</a>
    <div className="results-heading"><div><p className="eyebrow">REVIEWED RESULTS</p><h1>{location}</h1></div>
      <button className="btn" onClick={()=>{setRevision(value=>value+1);}} disabled={busy}>{busy?'Updating…':'Refresh'}</button></div>
    {data?.cached_snapshot?.refreshing&&<p className="results-note" role="status">
      Showing saved results from {data.cached_snapshot.as_of}. {busy?'Updating from current reviews…':'Select Refresh to retry the update.'}
    </p>}
    {error&&<p role="alert">{error}</p>}{busy&&!data&&<p role="status">Loading saved reviews…</p>}
      <nav className="results-section-tabs" aria-label="Reviewed Results sections">
        {[['overview','Overview'],['detection','Detection'],['speed','Speed Analysis'],['homography','Homography Review'],['holdout','Frozen Holdout'],['queue','Review Queue']].filter(([id])=>id==='homography'?hasHoldout||location==='Baxter':id!=='holdout'||hasHoldout).map(([id,label])=>
          <button key={id} type="button" className="btn" aria-current={section===id?'page':undefined} onClick={()=>setSection(id)}>{label}</button>)}
      </nav>
    {section==='holdout'&&<FrozenSpeedHoldout key={location} location={location}/>}
    {section==='homography'&&<Suspense fallback={<p>Loading study cases…</p>}><HomographyReview key={location} location={location}/></Suspense>}
    {data&&section!=='homography'&&section!=='holdout'&&<>
      <p className="results-summary">
        <strong>{data.reviewed}{data.reviewed!==data.ready&&<> of {data.ready}</>} videos reviewed</strong>
        <span>{data.filtered_reviewed!==data.reviewed&&<>Showing {data.filtered_reviewed} · </>}{a.videos!==data.reviewed&&<>{a.videos} comparable intervals · </>}{number(a.hours)} hours</span>
      </p>
      <div className="results-filters" aria-label="Filter reviewed results">
        <label>Time of day<select aria-label="Time of day" value={timeOfDay} onChange={e=>{setTimeOfDay(e.target.value);setSegment('');}}>
          <option value="all">All times</option><option value="day">Day · 08:00–17:59</option><option value="night">Night · 18:00–07:59</option>
        </select></label>
        <label>Cyclist segment<select aria-label="Cyclist segment" value={segment} onChange={e=>{setSegment(e.target.value);}}>
          <option value="">All segments</option>{occupied.map(item=><option key={item.name} value={item.name}>{item.name}</option>)}
        </select></label>
      </div>
      <div className="results-print-section" hidden={section!=='overview'}>
        <div className="results-cards">
          {[
            ['Reviewed cyclists',a.cyclists??'—'],
            ['Excel cyclist count',a.excel_cyclists??'—'],
            ['Reviewed hours',number(a.hours)],
            [registry.excel.name,references.length?references.map(ref=>`${number(ref.mean_mph)} mph · ${ref.location} (n=${ref.sample})`).join(' / '):'—'],
            [registry.manual.name,manualMean==null?'—': `${number(manualMean)} mph`],
            ['Manual minus Excel',manualMean==null||!references.length?'—':references.map(ref=>
              `${difference(Number((manualMean-ref.mean_mph).toFixed(2)))} mph · ${ref.location}`).join(' / ')],
            [`${registry.current.name} coverage`,`${a.speed_sample??0} / ${a.cyclists??0}`],
            ['Manual Speed coverage',`${a.manual_sample??0} / ${a.cyclists??0}`],
          ].map(([label,value])=><div key={label}><span>{label}</span><strong>{value}</strong></div>)}
        </div>
        {(a.cyclists??0)>(a.speed_sample??0)&&<p className="results-note">
          {a.cyclists-a.speed_sample} reviewed cyclists have no usable Current Speed.{' '}
          <button type="button" className="link" onClick={()=>openQueue('current')}>See missing Current Speeds</button>
        </p>}
        <button type="button" className="link results-queue-link" onClick={()=>openQueue('manual')}>Find cyclists missing manual crossing marks</button>
      <section className="results-block results-site">
        <h2>Site Details</h2>
        <div className="results-site-fields">
          <div><strong>Workbook facilities</strong><span>{workbookFacilities.join(', ')||'None linked'}</span></div>
          <SegmentPie segments={segments} selected={segment} onSelect={setSegment}/>
          <div><strong>GIS study coordinates</strong>
            {!data.gis_sites?.length&&<span>No linked GIS study point</span>}
            {data.gis_sites?.map(site=><span key={site.id}>{site.name} · Latitude {site.latitude.toFixed(6)} · Longitude {site.longitude.toFixed(6)}</span>)}
          </div>
        </div>
      </section>
      </div>
      {!data.reviewed?<p>Finish a video review to see results here.</p>:<>
        <section className="results-block results-print-section" hidden={section!=='detection'} aria-labelledby="results-count-heading">
          <h2 id="results-count-heading">Cyclist counts and detector agreement</h2>
          <p className="results-note">Cyclist counts compare the total after manual video review with the Excel study count. Detector agreement compares the saved pre-edit pipeline tracks against the final reviewed cyclist identities. The pipeline uses RT-DETR for frame detections, ByteTrack for linking detections, and X-CLIP to classify eligible people tracks as bicyclists or pedestrians, with the pipeline’s filtering rules applied.</p>
          {!agreement&&<p role="status">{busy?'Loading detector agreement…':'No verified pre-edit pipeline snapshots are available for this selection.'}</p>}
          <div className="results-cards results-metric-cards">
            {[
              ['Precision',agreement?.precision,agreement&&`${agreement.tp} ÷ (${agreement.tp} + ${agreement.fp})`],
              ['Recall',agreement?.recall,agreement&&`${agreement.tp} ÷ (${agreement.tp} + ${agreement.fn})`],
              ['F1',agreement?.f1,agreement&&`(2 × ${agreement.tp}) ÷ (2 × ${agreement.tp} + ${agreement.fp} + ${agreement.fn})`],
            ].map(([label,value,formula])=><div key={label}><span>{label}</span><strong>{percent(value)}</strong>{formula&&<small>{formula} · {agreement.videos} scored videos</small>}</div>)}
          </div>
          <div className="results-count-grid">
          <div className="results-table-wrap"><table>
          <thead><tr><th>Measure</th><th>After manual review</th><th>Excel study count</th><th>Difference</th></tr></thead>
          <tbody>
            <tr><th>Cyclists</th><td>{a.cyclists??'—'}</td><td>{a.excel_cyclists??'—'}</td><td>{difference(a.count_difference)}</td></tr>
            <tr><th colSpan={4}>Original model vs. manual review{agreement&&` · ${agreement.videos} scored videos`}{scoped?' · all segments':''}</th></tr>
            <tr><th>Manual changes</th><td colSpan={3}>{agreement?`Added ${agreement.manually_added_active} · removed ${agreement.removed} · merged away ${agreement.merged_away} · relabeled as cyclist ${agreement.reclassified_to} · relabeled from cyclist ${agreement.reclassified_from}`:'—'}</td></tr>
          </tbody></table></div>
          <div className="results-table-wrap"><table>
            <caption>Cyclist confusion matrix</caption>
            <thead><tr><th scope="col">Model output</th><th scope="col">Cyclist in review</th><th scope="col">No cyclist in review</th></tr></thead>
            <tbody>
              <tr>
                <th scope="row">Cyclist detected</th>
                <td><strong>True positive (TP) = {agreement?.tp??'—'}</strong><small>A cyclist appears, and the model detects them.</small></td>
                <td><strong>False positive (FP) = {agreement?.fp??'—'}</strong><small>The pipeline assigns an incorrect cyclist label or produces an extra track for a cyclist already matched.</small></td>
              </tr>
              <tr>
                <th scope="row">Cyclist not detected</th>
                <td><strong>False negative (FN) = {agreement?.fn??'—'}</strong><small>A cyclist appears, but the model misses them.</small></td>
                <td><strong>True negative (TN) = Unavailable</strong><small>No cyclist is present, and the model correctly detects none.</small></td>
              </tr>
            </tbody>
          </table></div>
          </div>
          {scoped&&<p className="results-note">Differences compare the selected segment with the full Excel reference.</p>}
          <p className="results-note">One correctly classified original track earns credit per reviewed cyclist. Extra duplicate tracks count as false positives. Review-added or reclassified cyclists without a matching original cyclist track count as false negatives. True negatives are unavailable because review counts tracks and cyclist identities rather than empty frames.</p>
        </section>
        {section==='speed'&&<div className="results-print-section"><LocationSpeedMethods location={location} timeOfDay={timeOfDay} segment={segment} videos={data.videos} revision={revision} inventory={data.speed_inventory} references={references}/></div>}
        {section==='speed'&&!data.speed_inventory&&busy&&<p role="status">Loading speed-method inventory…</p>}
        {section==='queue'&&data.speed_inventory&&!data.cached_snapshot?.refreshing&&<SpeedReviewQueue key={queueIssue} initialFilter={queueIssue} inventory={data.speed_inventory}/>}
        {section==='queue'&&(!data.speed_inventory||data.cached_snapshot?.refreshing)&&busy&&<p role="status">Loading review queue…</p>}
        <details className="results-block results-video-details" hidden={section!=='overview'}><summary><strong>Reviewed videos</strong> · {data.filtered_reviewed}</summary><div className="results-table-wrap">
          <table className="results-video-table"><thead><tr><th>Video</th><th>Interval</th><th>Cyclists</th><th>Excel</th><th>Difference</th><th>Current mean speed · mph</th></tr></thead>
            <tbody>{data.videos.map(v=><tr key={v.id}><td><a href={`#/job/${v.id}`}>{v.name}</a></td>
              <td>{v.interval_start?.replace('T',' ')||'Unknown'}</td><td>{v.counts.cyclist||0}</td>
              <td>{v.excel.expected_cyclists??'—'}</td><td>{v.excel.comparable?difference(scoped?(v.counts.cyclist||0)-v.excel.expected_cyclists:v.excel.difference):'—'}</td>
              <td>{number(v.speeds.mean_mph)}<small>n={v.speeds.speed_sample}</small></td>
            </tr>)}</tbody>
          </table></div>{!data.filtered_reviewed&&<p className="muted">No reviewed videos match these filters.</p>}
        </details>
      </>}
    </>}
  </section>;
}
