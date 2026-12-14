import {useEffect,useState} from 'react';

const fmt=(value,digits=2)=>value==null?'N/A':value.toFixed(digits);
const pct=value=>value==null?'N/A':fmt(value*100,1)+'%';
const signed=value=>value==null?'N/A':(value>0?'+':'')+fmt(value);
const eligible=(n,d)=>d? n+'/'+d+' ('+pct(n/d)+')':'N/A';

function Metric({row,field,format=fmt}){
  const low=row[field+'_ci_low'],high=row[field+'_ci_high'];
  return <>{format(row[field])}{low!=null&&high!=null&&<small>95% CI {format(low)} to {format(high)}</small>}</>;
}

export default function FrozenSpeedHoldout({location}){
  const [report,setReport]=useState(null);
  const [error,setError]=useState(false);
  const [site,setSite]=useState(location);
  const [scope,setScope]=useState('all');
  useEffect(()=>{
    const controller=new AbortController();
    fetch('/api/speed-holdout',{signal:controller.signal}).then(response=>{
      if(!response.ok)throw Error('Holdout report unavailable');
      return response.json();
    }).then(setReport).catch(()=>{if(!controller.signal.aborted)setError(true);});
    return ()=>controller.abort();
  },[]);
  if(error)return <p role="alert">The frozen holdout report could not be loaded.</p>;
  if(!report)return <p role="status">Loading frozen holdout…</p>;
  const sites=Object.keys(report.site_audit);
  const selected=sites.includes(site)?site:'Overall';
  const select=rows=>rows.filter(row=>row.site===selected&&row.scope===scope);
  const crossings=select(report.crossings),speeds=select(report.speeds);
  const siteAudit=report.site_audit[selected];
  return <section className="results-block" aria-label="Frozen holdout results">
    <h2>Frozen eight-method holdout</h2>
    <p>31 videos · 70 manual crossings · 34 speed-eligible cyclists. Excel workbook MPH is the facility-level speed reference. Manual marks are the crossing-frame reference.</p>
    <div className="results-filters">
      <label>Holdout location<select value={selected} onChange={event=>setSite(event.target.value)}>
        {['Overall',...sites].map(name=><option key={name}>{name}</option>)}
      </select></label>
      <label>Comparison sample<select value={scope} onChange={event=>setScope(event.target.value)}>
        <option value="all">All eligible references</option>
        <option value="common_eight">Common predictions across eight methods</option>
      </select></label>
    </div>
    <p className="results-note">{scope==='all'?'Matched coverage uses only references with a matched detector cyclist. End-to-end coverage includes missed and unclassified cyclists.':'The shared set has 12 crossings and one speed across all locations.'} Baxter is evaluated separately.</p>
    <div className="results-table-wrap"><table>
      <caption>Crossing accuracy against manual marks</caption>
      <thead><tr><th>Method</th><th>Coverage</th><th>Matched coverage</th><th>MAE (frames)</th><th>RMSE (frames)</th><th>Bias (frames)</th><th>Within ±2 frames</th></tr></thead>
      <tbody>{crossings.map(row=><tr key={row.method}><th scope="row">{row.method}</th>
        <td>{eligible(row.returned,row.eligible)}{row.coverage_ci_low!=null&&<small>95% CI {pct(row.coverage_ci_low)} to {pct(row.coverage_ci_high)}</small>}</td>
        <td>{eligible(row.returned,row.matched)}</td>
        <td><Metric row={row} field="mae"/></td><td><Metric row={row} field="rmse"/></td>
        <td><Metric row={row} field="bias" format={signed}/></td><td><Metric row={row} field="within_2" format={pct}/></td>
      </tr>)}</tbody>
    </table></div>
    <div className="results-table-wrap"><table>
      <caption>Speed and facility-level Excel agreement</caption>
      <thead><tr><th>Method</th><th>Coverage</th><th>Matched coverage</th><th>Predicted mean (mph)</th>
        {selected!=='Overall'&&<><th>Excel mean (mph)</th><th>Signed gap (mph)</th><th>Absolute gap (mph)</th><th>Absolute % error</th></>}
      </tr></thead>
      <tbody>{speeds.map(row=><tr key={row.method}><th scope="row">{row.method}</th>
        <td>{eligible(row.returned,row.eligible)}{row.coverage_ci_low!=null&&<small>95% CI {pct(row.coverage_ci_low)} to {pct(row.coverage_ci_high)}</small>}</td>
        <td>{eligible(row.returned,row.matched)}</td>
        <td><Metric row={row} field="mean_predicted"/></td>
        {selected!=='Overall'&&<><td><Metric row={row} field="excel_mean"/><small>n={row.excel_n}</small></td>
          <td><Metric row={row} field="signed_difference" format={signed}/></td><td><Metric row={row} field="absolute_difference"/></td>
          <td><Metric row={row} field="absolute_percent_error" format={value=>value==null?'N/A':fmt(value,1)+'%'}/></td></>}
      </tr>)}</tbody>
    </table></div>
    {selected==='Overall'&&<p className="results-note">Excel gaps are compared by facility. The overall predicted mean uses the speeds each method returned.</p>}
    {siteAudit&&<p className="results-note">{siteAudit.videos} videos · {siteAudit.distance} ft workbook gate · {siteAudit.matched_speeds} matched speed references. Largest playback-to-source clock difference {fmt(siteAudit.worst_source_clock_difference_s*1000,3)} ms.</p>}
    <details><summary>Inference time</summary>
      <div className="results-table-wrap"><table>
        <thead><tr><th>Stage</th><th>Calls</th><th>Median (s)</th><th>Interquartile range (s)</th></tr></thead>
        <tbody>{report.timing.filter(row=>row.site===selected).map(row=><tr key={row.stage}><th>{row.stage.replaceAll('_',' ')}</th>
          <td>{row.n}</td><td>{fmt(row.median_s,4)}</td><td>{fmt(row.q1_s,4)}–{fmt(row.q3_s,4)}</td></tr>)}</tbody>
      </table></div>
    </details>
    <details><summary>Speed-eligible cyclists without a matched detector cyclist</summary>
      <ul>{report.unmatched.filter(row=>selected==='Overall'||row.site===selected).map(row=><li key={row.video+':'+row.track}>
        {row.site} · <a href={'#/job/'+row.video+'?rider='+row.track}>cyclist #{row.track} · {row.video}</a> · {row.original_class?('original track #'+row.original_id+' was '+row.original_class):row.category==='merged'?'merged during review, no supported original match':'added during review, no supported original match'}
      </li>)}</ul>
    </details>
  </section>;
}
