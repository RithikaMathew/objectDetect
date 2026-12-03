import {useEffect,useState} from 'react';

const number=value=>value==null?'—':Number(value).toFixed(2);
const percent=value=>value==null?'—':`${(value*100).toFixed(1)}%`;
const difference=value=>value==null?'—':`${value>0?'+':''}${value}`;

export default function LocationResults({location}){
  const [data,setData]=useState(null),[busy,setBusy]=useState(true),[error,setError]=useState('');
  const [timeOfDay,setTimeOfDay]=useState('all'),[segment,setSegment]=useState(''),[revision,setRevision]=useState(0);
  useEffect(()=>{
    const controller=new AbortController();
    const load=async()=>{
      setBusy(true);setError('');
      try{
        const params=new URLSearchParams({location,time_of_day:timeOfDay});
        if(segment)params.set('segment',segment);
        const response=await fetch(`/api/location-review-results?${params}`,{cache:'no-store',signal:controller.signal});
        if(!response.ok)throw new Error('Could not load results. Please retry.');
        const result=await response.json();
        if(controller.signal.aborted)return;
        if(segment&&!result.segments?.some(item=>item.name===segment&&item.cyclists>0)){
          setSegment('');
          return;
        }
        setData(result);
      }catch(e){
        if(!controller.signal.aborted)setError(e.message);
      }finally{
        if(!controller.signal.aborted)setBusy(false);
      }
    };
    load();
    return()=>controller.abort();
  },[location,timeOfDay,segment,revision]);

  const a=data?.aggregate, agreement=data?.cyclist_agreement;
  const segments=data?.segments||[], occupied=segments.filter(item=>item.cyclists>0);
  const references=data?.speed_references||[];
  const workbookFacilities=[...new Set(references.flatMap(ref=>ref.facilities||[]))].sort();
  const scoped=Boolean(data?.selected_segment);
  return <section className="results-page">
    <a className="btn quiet" href="#/library">← Video library</a>
    <div className="results-heading"><div><p className="eyebrow">REVIEWED RESULTS</p><h1>{location}</h1></div>
      <button className="btn" onClick={()=>setRevision(value=>value+1)} disabled={busy}>{busy?'Updating…':'Refresh'}</button></div>
    {error&&<p role="alert">{error}</p>}{busy&&!data&&<p role="status">Loading saved reviews…</p>}
    {data&&<>
      <p className="results-summary">
        <strong>{data.reviewed}{data.reviewed!==data.ready&&<> of {data.ready}</>} videos reviewed</strong>
        <span>{data.filtered_reviewed!==data.reviewed&&<>Showing {data.filtered_reviewed} · </>}{a.videos!==data.reviewed&&<>{a.videos} comparable intervals · </>}{number(a.hours)} hours</span>
      </p>
      {data.gis_sites?.length>0&&<div className="results-gis" aria-label="GIS study coordinates">
        <strong>GIS study coordinates</strong>
        {data.gis_sites.map(site=><div key={site.id}>{site.name} · Latitude {site.latitude.toFixed(6)} · Longitude {site.longitude.toFixed(6)}</div>)}
      </div>}
      <div className="results-filters" aria-label="Filter reviewed results">
        <label>Time of day<select aria-label="Time of day" value={timeOfDay} onChange={e=>{setTimeOfDay(e.target.value);setSegment('');}}>
          <option value="all">All times</option><option value="day">Day · 08:00–17:59</option><option value="night">Night · 18:00–07:59</option>
        </select></label>
        <label>Cyclist segment<select aria-label="Cyclist segment" value={segment} onChange={e=>setSegment(e.target.value)}>
          <option value="">All segments</option>{occupied.map(item=><option key={item.name} value={item.name}>{item.name}</option>)}
        </select></label>
      </div>
      <p><strong>Workbook facilities</strong> · {workbookFacilities.join(', ')||'None linked'}</p>
      <p><strong>Saved segments</strong> · {segments.length?segments.map(item=>`${item.name} (${item.cyclists})`).join(', '):'None saved'}</p>
      {!data.reviewed?<p>Finish a video review to see results here.</p>:<>
        <section className="results-block"><h2>Summary</h2><div className="results-table-wrap"><table>
          <thead><tr><th>Measure</th><th>Reviewed videos</th><th>Excel reference</th><th>Difference</th></tr></thead>
          <tbody>
            <tr><th>Cyclists</th><td>{a.cyclists??'—'}</td><td>{a.excel_cyclists??'—'}</td><td>{difference(a.count_difference)}</td></tr>
            {references.length?references.map(ref=><tr key={ref.location}>
              <th>Speed · mph <small>{ref.location} · {(ref.facilities||[]).join(', ')||'Facility unknown'}</small></th>
              <td>{number(a.mean_mph)} · n={a.speed_sample}</td><td>{number(ref.mean_mph)} · n={ref.sample}</td>
              <td>{a.mean_mph!=null?`${difference(number(a.mean_mph-ref.mean_mph))} mph`:'—'}</td>
            </tr>):<tr><th>Speed · mph</th><td>{number(a.mean_mph)} · n={a.speed_sample}</td><td>—</td><td>—</td></tr>}
            <tr><th colSpan={4}>Cyclist model agreement{agreement&&` · ${agreement.videos} scored videos`}{scoped?' · all segments':''}</th></tr>
            <tr><th>Precision</th><td colSpan={3}>{agreement?`${agreement.tp} ÷ (${agreement.tp} + ${agreement.fp}) = ${percent(agreement.precision)}`:'—'}</td></tr>
            <tr><th>Recall</th><td colSpan={3}>{agreement?`${agreement.tp} ÷ (${agreement.tp} + ${agreement.fn}) = ${percent(agreement.recall)}`:'—'}</td></tr>
            <tr><th>F1</th><td colSpan={3}>{agreement?`(2 × ${agreement.tp}) ÷ (2 × ${agreement.tp} + ${agreement.fp} + ${agreement.fn}) = ${percent(agreement.f1)}`:'—'}</td></tr>
            <tr><th>Manual changes</th><td colSpan={3}>{agreement?`Added ${agreement.manually_added_active} · removed ${agreement.removed} · merged away ${agreement.merged_away} · relabeled as cyclist ${agreement.reclassified_to} · relabeled from cyclist ${agreement.reclassified_from}`:'—'}</td></tr>
          </tbody></table></div>
          {scoped&&<p className="results-note">Differences compare the selected segment with the full Excel reference.</p>}
          <div className="results-table-wrap"><table>
            <caption>Cyclist confusion matrix</caption>
            <thead><tr><th scope="col">Model output</th><th scope="col">Cyclist in review</th><th scope="col">No cyclist in review</th></tr></thead>
            <tbody>
              <tr>
                <th scope="row">Cyclist detected</th>
                <td><strong>True positive (TP) = {agreement?.tp??'—'}</strong><small>A cyclist appears, and the model detects them.</small></td>
                <td><strong>False positive (FP) = {agreement?.fp??'—'}</strong><small>No cyclist is present, but the model incorrectly detects one.</small></td>
              </tr>
              <tr>
                <th scope="row">Cyclist not detected</th>
                <td><strong>False negative (FN) = {agreement?.fn??'—'}</strong><small>A cyclist appears, but the model misses them.</small></td>
                <td><strong>True negative (TN) = Unavailable</strong><small>No cyclist is present, and the model correctly detects none.</small></td>
              </tr>
            </tbody>
          </table></div>
          <p className="results-note">The matrix compares original cyclist tracks with saved reviews. Extra model tracks for the same cyclist also count as false positives. Track review does not count true negatives.</p>
        </section>
        <section className="results-block"><h2>Reviewed videos</h2><div className="results-table-wrap">
          <table className="results-video-table"><thead><tr><th>Video</th><th>Interval</th><th>Cyclists</th><th>Excel</th><th>Difference</th><th>Mean speed · mph</th></tr></thead>
            <tbody>{data.videos.map(v=><tr key={v.id}><td><a href={`#/job/${v.id}`}>{v.name}</a></td>
              <td>{v.interval_start?.replace('T',' ')||'Unknown'}</td><td>{v.counts.cyclist||0}</td>
              <td>{v.excel.expected_cyclists??'—'}</td><td>{v.excel.comparable?difference(scoped?(v.counts.cyclist||0)-v.excel.expected_cyclists:v.excel.difference):'—'}</td>
              <td>{number(v.speeds.mean_mph)}<small>n={v.speeds.speed_sample}</small></td>
            </tr>)}</tbody>
          </table></div>{!data.filtered_reviewed&&<p className="muted">No reviewed videos match these filters.</p>}
        </section>
      </>}
    </>}
  </section>;
}
