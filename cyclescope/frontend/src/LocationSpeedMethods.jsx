import ProjectiveStudy from './ProjectiveStudy';
import ManualDistribution from './ManualDistribution';
import {reviewStats} from './reviewStats.mjs';
import {useEffect,useState} from 'react';
import registry from '../../config/speed_methodologies.json';

const fmt=(v,digits=2)=>v==null?'N/A':v.toFixed(digits);
const percent=v=>v==null?'N/A':v===0?'0%':`${(v*100).toFixed(1)}%`;
const signed=v=>v==null?'N/A':`${v>0?'+':''}${fmt(v)}`;
const core=Object.keys(registry).filter(id=>!['current','excel','manual'].includes(id));
const names=Object.fromEntries(Object.entries(registry).map(([id,item])=>[id,item.name]));
const colors=Object.fromEntries(Object.entries(registry).map(([id,item])=>[id,item.color]));
const benchmarkSnapshots=new Map();
const interval=(metric,format=fmt)=>{
  if(metric?.ci&&format(metric.ci[0])!==format(metric.ci[1])){
    return `95% video-bootstrap CI ${format(metric.ci[0])} to ${format(metric.ci[1])}`;
  }
  if(metric?.exact_ci){
    return `95% exact binomial CI ${format(metric.exact_ci[0])} to ${format(metric.exact_ci[1])}`;
  }
  return metric?.ci?'95% CI unavailable (no variation across resamples)':null;
};

function SpeedBars({title,description,metric,format,unit='',max,methods=core}){
  const ceiling=max??Math.max(1,...methods.map(id=>metric(id)?.value??0));
  return <section className="speed-chart">
    <h3>{title}</h3><p className="speed-chart-legend">{description}</p>
    {methods.map(id=>{
      const value=metric(id);
      return <div className="speed-chart-method" key={id}>
        <span title={registry[id].description}>{names[id]}</span>
        <div className="speed-chart-row">
          <span className="speed-chart-track" aria-hidden="true"><span style={{width:`${100*(value?.value??0)/ceiling}%`,background:colors[id]}}/></span>
          <span>{value?.value==null?'N/A':`${format(value.value)}${unit}`}</span>
        </div>
        {value?.count&&<small>{value.count}{interval(value,format)&&` · ${interval(value,format)}`}</small>}
      </div>;
    })}
  </section>;
}

function SpeedScatter({result,videos}){
  const available=core.filter(id=>result.scatter?.[id]?.length);
  const [method,setMethod]=useState('');
  const [selected,setSelected]=useState(null);
  const active=available.includes(method)?method:available[0];
  const dots=result.scatter?.[active]||[];
  const all=available.flatMap(id=>result.scatter[id]);
  const limit=Math.max(5,Math.ceil(Math.max(0,...all.flatMap(d=>[d.manual,d.predicted]))/5)*5);
  const band=200/limit;
  const point=dots.find(d=>selected===`${d.video}:${d.track}`);
  return <section className="speed-chart">
    <h3>Predicted vs. manual speed</h3>
    {!active?<p>No paired speeds for this selection.</p>:<>
      <label>Plot method <select value={active} onChange={e=>{setMethod(e.target.value);setSelected(null);}}>
        {available.map(id=><option key={id} value={id}>{names[id]}</option>)}
      </select></label>
      <p className="speed-chart-legend">Each dot is one cyclist. The dashed line marks equal speeds. The shaded band is within ±2 mph. Select a dot to see the rider.</p>
      <div className="speed-scatter-layout">
        <span className="speed-scatter-y">Predicted speed (mph)</span>
        <div className="speed-scatter-scale"><span>{limit}</span><span>{limit/2}</span><span>0</span></div>
        <div className="speed-scatter" role="group" aria-label="Select a cyclist by their manual and predicted speed">
          <span className="speed-tolerance-band" aria-hidden="true" style={{clipPath:
            `polygon(0 ${100-band}%, ${100-band}% 0, 100% 0, 100% ${band}%, ${band}% 100%, 0 100%)`}}/>
          {dots.map(dot=>{
            const key=`${dot.video}:${dot.track}`;
            const description=`Cyclist #${dot.track}, manual ${fmt(dot.manual)} mph, predicted ${fmt(dot.predicted)} mph`;
            return <button key={key} type="button" aria-label={description} title={description} aria-pressed={selected===key}
              style={{left:`${100*dot.manual/limit}%`,bottom:`${100*dot.predicted/limit}%`,background:colors[active]}}
              onClick={()=>setSelected(key)}/>;
          })}
        </div>
        <div className="speed-scatter-axis"><span>0</span><span>{limit/2}</span><span>{limit}</span></div>
        <span className="speed-scatter-x">Manual speed (mph)</span>
      </div>
      {point&&<p aria-live="polite" className="speed-scatter-selection">
        <a href={`#/job/${point.video}?rider=${point.track}`}>Cyclist #{point.track} · {videos.find(v=>v.id===point.video)?.name||point.video}</a>
        <br/>Manual {fmt(point.manual)} mph · predicted {fmt(point.predicted)} mph · difference {signed(point.predicted-point.manual)} mph
      </p>}
    </>}
  </section>;
}

function SpeedCharts({result,videos,rows,stats,reference,available}){
  const methods=['current','manual',...core];
  const metric=(id,key)=>result?.primary[id]?.metrics[key];
  return <>
    <div className="speed-charts">
      <SpeedBars title="Mean available speed" description="Mean of available speeds in this selection, alongside the Excel facility mean."
        methods={reference?[...methods,'excel']:methods} format={fmt} unit=" mph"
        metric={id=>{
          if(id==='excel')return {value:reference.mean_mph,count:`n=${reference.sample} workbook observations`};
          const s=stats(id);
          return {value:s.mean,count:`${s.n} cyclists with speed`};
        }}/>
      <SpeedBars title="Coverage across reviewed cyclists" description="Cyclists with a speed from this method ÷ all reviewed cyclists in this selection."
        methods={methods} max={1} format={percent}
        metric={id=>{const s=stats(id);return {value:rows.length?s.n/rows.length:null,count:`${s.n} of ${rows.length} cyclists`};}}/>
      {!result.reference_riders&&!available?<p>No complete manual speeds in this sample. Speed MAE requires paired predictions and manual speeds.</p>:available?
        <SpeedBars methods={methods} title="Average speed error vs. Excel" description="Absolute difference between each method’s mean and the Excel facility mean. Excel observations are grouped by facility."
          metric={id=>{
            const s=stats(id);
            return {value:reference&&s.mean!=null?Math.abs(s.mean-reference.mean_mph):null,
              count:`${s.n} cyclists · ${reference?.sample??0} workbook observations`};
          }} format={fmt} unit=" mph"/>:
        <SpeedBars title="Average speed error (Speed MAE)" description="Mean absolute error against the same cyclist’s manual speed."
          metric={id=>({...metric(id,'mae'),count:result?`${result.primary[id].predicted} paired cyclists`:null})} format={fmt} unit=" mph"/>}
      {!result.reference_crossings?<p>No marked crossings in this sample for timing MAE.</p>:<SpeedBars title="Average crossing timing error (Crossing MAE)" description="Mean absolute frame difference from the manual mark on the same timing line."
        metric={id=>{
          const m=metric(id,'frame_mae');
          return {...m,count:result?`${m?.predicted??0} of ${m?.eligible??0} marked crossings paired`:null};
        }} format={fmt} unit=" frames"/>}
      {result.reference_riders>0&&<section className="speed-chart">
        <h3>Accuracy across all eligible references</h3>
        <p className="speed-chart-legend">Green · within ±2 mph &nbsp; Orange · outside ±2 mph &nbsp; Gray · missing</p>
        {core.map(id=>{
          const s=result?.primary[id];
          if(!s)return null;
          const counts=[s.within_tolerance,s.predicted-s.within_tolerance,s.without_speed];
          return <div key={id} className="speed-chart-method">
            <span title={registry[id].description}>{names[id]}</span>
            <div className="speed-stacked" role="img" aria-label={`${counts[0]} correct, ${counts[1]} incorrect, ${counts[2]} missing`}>
              {counts.map((count,i)=><span key={i} style={{width:`${s.eligible?100*count/s.eligible:0}%`,background:['#158064','#ad5615','#b7c4cd'][i]}}/>)}
            </div>
            <small>{counts[0]} within ±2 · {counts[1]} outside · {counts[2]} missing
              {` · ${counts[0]} / ${s.eligible} eligible · ${percent(s.metrics.within_2_all.value)} overall`}
              {interval(s.metrics.within_2_all,percent)&&` · ${interval(s.metrics.within_2_all,percent)}`}</small>
          </div>;
        })}
      </section>}
    </div>
    {result&&<details className="speed-result-notes">
      <summary>Detailed analysis · Predicted vs. Manual Speed</summary>
      <SpeedScatter result={result} videos={videos}/>
    </details>}
  </>;
}

export default function LocationSpeedMethods({location,timeOfDay,segment,videos,revision,inventory,references}){
  const [independent,setIndependent]=useState(false);
  const [chartSample,setChartSample]=useState('review');
  const [video,setVideo]=useState('');
  const [reference,setReference]=useState('');
  const [sort,setSort]=useState({key:'name',ascending:true});
  const [result,setResult]=useState(null);
  const [error,setError]=useState('');
  useEffect(()=>setVideo(''),[location,timeOfDay,segment]);
  const query=new URLSearchParams({location,time_of_day:timeOfDay});
  if(segment)query.set('segment',segment);
  if(video)query.set('video',video);
  const url=`/api/location-speed-methods?${query}`;
  useEffect(()=>{
    const controller=new AbortController();
    setResult(benchmarkSnapshots.get(url)??null);setError('');
    fetch(url,{signal:controller.signal,cache:'no-store'}).then(r=>{
      if(!r.ok)throw Error('Could not load the independent comparison.');
      return r.json();
    }).then(data=>{
      if(controller.signal.aborted)return;
      benchmarkSnapshots.set(url,data);
      setResult(data);
    })
      .catch(e=>{if(!controller.signal.aborted)setError(e.message);});
    return ()=>controller.abort();
  },[url,revision]);
  if(!inventory)return null;
  const rows=inventory.riders.filter(r=>!video||r.video_id===video);
  const review=reviewStats(rows,core);
  const operational=chartSample!=='independent';
  const charts=operational?review:result;
  const ref=references.find(r=>r.location===reference)??references[0];
  
  const stats=id=>{const speeds=rows.map(r=>r.speeds[id]).filter(Number.isFinite);
    return {n:speeds.length,mean:speeds.length?speeds.reduce((a,b)=>a+b,0)/speeds.length:null,
      recovered:rows.filter(r=>r.recovered_methods?.includes(id)).length,
      assisted:rows.filter(r=>r.assisted_methods?.includes(id)).length};};
  const matched=result?.reference_riders??0;
  const development=rows.filter(r=>r.split==='development');
  const holdoutCount=rows.filter(r=>r.split==='test').length;
  const candidates=core.map(id=>({id,...stats(id)})).filter(item=>item.n>0);
  const closest=ref&&candidates.length?Math.min(...candidates.map(m=>Math.abs(m.mean-ref.mean_mph))):null;
  const winners=closest==null?[]:candidates.filter(m=>Math.abs(Math.abs(m.mean-ref.mean_mph)-closest)<1e-9);
  const currentPairs=reviewStats(rows.filter(r=>r.split!=='test'),core);
  const columns=[
    ['name','Method'],['mean','Mean mph'],['excel','Δ Excel (mph)'],
    ['coverage','Overall coverage'],['paired',independent?'Benchmark coverage':'Paired coverage'],['mae','Speed MAE (mph)'],
    ['bias','Bias (mph)'],['frame','Crossing MAE (frames)'],['overall','Within ±2 mph'],
  ];
  const report=core.map(id=>{
    const observed=stats(id), benchmark=independent?result?.primary[id]:currentPairs.primary[id];
    const s=(!independent||benchmark?.benchmark_available)?benchmark:null;
    const error=s?.metrics;
    return {id,name:names[id],mean:observed.mean,excel:ref&&observed.mean!=null?observed.mean-ref.mean_mph:null,
      coverage:rows.length?observed.n/rows.length:null,observed,paired:benchmark?.metrics.coverage.value,
      mae:error?.mae.value,bias:error?.bias.value,frame:error?.frame_mae.value,
      overall:error?.within_2_all.value,s,benchmark};
  });
  const sortRows=(a,b)=>{
    const x=a[sort.key],y=b[sort.key];
    if(x==null||y==null)return x==null?(y==null?0:1):-1;
    const cmp=typeof x==='string'?x.localeCompare(y):x-y;
    return sort.ascending?cmp:-cmp;
  };
  const cell=(m,key)=>{
    const pct=['coverage','paired','overall'].includes(key);
    const format=pct?percent:['excel','bias'].includes(key)?signed:fmt;
    const summary=m.s;
    const ciKey={paired:'coverage',mae:'mae',bias:'bias',frame:'frame_mae',overall:'within_2_all'}[key];
    const ci=ciKey?interval(summary?.metrics[ciKey],pct?percent:fmt):null;
    const count=key==='mean'?`n=${m.observed.n}`:key==='coverage'?`${m.observed.n} / ${rows.length}`:
      key==='paired'&&m.benchmark?`${m.benchmark.predicted} / ${m.benchmark.eligible}`:
      key==='overall'&&summary?`${summary.within_tolerance} / ${summary.eligible}`:
      key==='frame'&&summary?`${summary.metrics.frame_mae.predicted} / ${summary.metrics.frame_mae.eligible} crossings`:
      ['mae','bias'].includes(key)&&summary?`${summary.predicted} paired cyclists`:null;
    return <td key={key}>{format(m[key])}{count&&<small>{count}</small>}
      {key==='coverage'&&holdoutCount>0&&development.length>0&&
        <small>{development.filter(r=>Number.isFinite(r.speeds[m.id])).length} / {development.length} development</small>}
      {key==='coverage'&&m.observed.recovered>0&&<small>{m.observed.recovered} recovered automatically</small>}
      {key==='coverage'&&m.observed.assisted>0&&<small>{m.observed.assisted} additional manual-assisted</small>}
      {ci&&<small>{ci}</small>}</td>;
  };
  return <section className="results-block speed-results">
    <h2>Speed results</h2>
    <div className="results-filters">
      <label>Video<select value={video} onChange={e=>setVideo(e.target.value)}>
        <option value="">All reviewed videos</option>
        {videos.map(v=><option key={v.id} value={v.id}>{v.name}</option>)}
      </select></label>
      {references.length>1&&<label>Excel reference<select value={ref?.location??''} onChange={e=>setReference(e.target.value)}>
        {references.map(r=><option key={r.location} value={r.location}>{r.location}</option>)}
      </select></label>}
      {(matched>0||result?.reference_crossings>0)&&<a className="btn" href={url+'&format=csv'} download>Download independent metrics</a>}
    </div>
    <p className="speed-brief"><strong>{rows.length} reviewed cyclists</strong> · {development.length} development · {holdoutCount} reserved holdout · {matched} independent {names.manual} references
      {ref&&<> · {names.excel} {fmt(ref.mean_mph)} mph (n={ref.sample})</>}</p>
    <section aria-label="Review and reference speeds">
      <h3>Review and reference speeds</h3>
      <div className="results-cards">
        {['current','manual'].map(id=>{
          const {mean,n}=stats(id);
          return <div key={id}>
            <span title={registry[id].description}>{names[id]}</span>
            <strong>{mean==null?'—':`${fmt(mean)} mph`}</strong>
            <small>{n} of {rows.length} cyclists with a speed
              {mean!=null&&ref&&` · ${signed(mean-ref.mean_mph)} mph vs. ${names.excel}`}
            </small>
          </div>;
        })}
      </div>
    </section>
    <ProjectiveStudy location={location} rows={[...rows,...(inventory.review_only||[]).filter(r=>!video||r.video_id===video)]} full={!video&&!segment&&timeOfDay==='all'}/>
    <ManualDistribution rows={rows} key={JSON.stringify([location,timeOfDay,segment,video,revision])}/>
    {winners.length>0&&<div className="excel-speed-winner">
      <strong>Closest to the Excel facility mean</strong>
      {winners.map(winner=><span key={winner.id}>{names[winner.id]} · {fmt(winner.mean)} mph · {winner.n} of {rows.length} cyclists · {fmt(closest)} mph absolute difference</span>)}
      <small>Operational means include labeled automatic recoveries for review. Independent error metrics use the frozen benchmark. Manual-assisted candidates are listed separately.</small>
    </div>}
    <label>Method table errors <select value={independent?'benchmark':'current'} onChange={e=>setIndependent(e.target.value==='benchmark')}>
      <option value="current">Current predictions vs. manual speeds</option>
      <option value="benchmark">Independent development benchmark</option>
    </select></label>
    {independent&&!matched?<p>{result?'No independent development references for this selection. Select current predictions to compare reviewed riders.':error||'Loading independent references…'}</p>:<>
    <p>{independent?'Independent development references only.':currentPairs.reference_riders+' current manual speeds outside the holdout. Predictions may include human assistance. Missing pairs have no error score.'} Overall means and coverage include all reviewed riders. Excel differences require a facility reference.</p>
    <div className="results-table-wrap"><table className="atomic-speed-table">
      <caption>Speed by methodology · {independent?'independent benchmark':'current paired errors'}</caption>
      <thead><tr>{columns.map(([key,label])=><th key={key} scope="col" aria-sort={sort.key===key?(sort.ascending?'ascending':'descending'):undefined}>
        <button type="button" className="link" onClick={()=>setSort({key,ascending:sort.key!==key||!sort.ascending})}>{label}{sort.key===key?(sort.ascending?' ↑':' ↓'):''}</button>
      </th>)}</tr></thead>
      <tbody>{report.sort(sortRows).map(m=><tr key={m.id}>
        <th scope="row" title={registry[m.id].description}>{m.name}
          {m.s?.rank&&<small>Development rank {m.s.rank}</small>}
          {independent&&m.benchmark&&!m.benchmark.benchmark_available&&<small>Independent comparison unavailable</small>}
        </th>{columns.slice(1).map(([key])=>cell(m,key))}
      </tr>)}</tbody>
    </table></div>
    </>}
    {independent&&matched>0&&<p className="results-note">Development rank uses the number within ±2 mph across all eligible Manual Speed references. Lower paired MAE breaks ties. Exact binomial intervals assume independent cyclists. Video-bootstrap intervals resample whole videos.</p>}
    {result?.common_riders>0&&<details className="speed-result-notes">
      <summary>Shared independent riders · n={result.common_riders}</summary>
      <ul>{core.map(id=><li key={id}>{names[id]} · {fmt(result.common[id].metrics.mae.value)} mph MAE</li>)}</ul>
    </details>}
    {!video&&inventory.common_automatic?.n>0&&<details className="speed-result-notes">
      <summary>Supplementary comparison on shared cyclists · n={inventory.common_automatic.n}</summary>
      <ul>{inventory.common_automatic.methods.map(method=><li key={method.id}>{names[method.id]} · {fmt(method.mean_mph)} mph</li>)}</ul>
    </details>}
    <section className="speed-results-charts" aria-label="Speed comparison charts">
      <h3>Speed comparison charts</h3>
      <div className="results-filters"><label>Chart sample<select value={chartSample} onChange={e=>setChartSample(e.target.value)}>
        <option value="review">Current predictions vs. manual speeds</option>
        <option value="independent">Independent manual comparisons</option>
        <option value="available">Excel mean comparison + current review</option>
      </select></label></div>
      {operational?<p className="speed-brief">{review.reference_riders} manual speeds · {review.reference_crossings} marked crossings. Current predictions may include human-assisted trajectories and recovered crossings. Use the independent sample for validation.</p>:
        error?<p role="alert">{error}</p>:!result?<p role="status">Loading manual comparisons…</p>:
        <p className="speed-brief">{matched} independent manual speeds · {result.reference_crossings} marked crossings. Only frozen development references qualify. Select current predictions to include reviewed riders.</p>}
      {charts&&<SpeedCharts result={charts} videos={videos} rows={rows} stats={stats} reference={ref} available={chartSample==='available'}/>}
    </section>
    <details className="speed-result-notes">
      <summary>Speed methods and reference definitions</summary>
      <dl>
        {Object.entries(registry).map(([id,method])=><div className="method-definition" key={id}><dt>{method.name}</dt><dd>{method.description}</dd></div>)}
        <div className="method-definition"><dt>Independent annotations</dt><dd>A reviewer marks front-tire contact on each timing line without seeing the estimates. These marks support individual accuracy comparisons. All available speeds includes riders without manual marks.</dd></div>
        <div className="method-definition"><dt>Historical strategies</dt><dd>Hybrid, Routed and Ensemble remain in research exports. The original frozen Direction Shift configuration and results are preserved.</dd></div>
      </dl>
      <p>Independent comparisons use saved development validation predictions. Current charts pair each prediction with the same rider’s manual speed. The mean and coverage charts use all speeds currently available from saved or live runs. The Excel reference is a facility-level speed sample.</p>
    </details>
  </section>;
}
