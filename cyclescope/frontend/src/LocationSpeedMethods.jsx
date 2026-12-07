import {useEffect,useState} from 'react';
import registry from '../../config/speed_methodologies.json';

const fmt=(v,digits=2)=>v==null?'—':v.toFixed(digits);
const percent=v=>v==null?'—':`${(v*100).toFixed(1)}%`;
const signed=v=>v==null?'—':`${v>0?'+':''}${fmt(v)}`;
const core=Object.keys(registry).filter(id=>!['current','excel','manual'].includes(id));
const names=Object.fromEntries(Object.entries(registry).map(([id,item])=>[id,item.name]));
const colors=Object.fromEntries(Object.entries(registry).map(([id,item])=>[id,item.color]));
const interval=(ci,format=fmt)=>ci?`95% CI ${format(ci[0])} to ${format(ci[1])}`:null;

function SpeedBars({title,description,metric,format,unit='',max,methods=core,reference}){
  const ceiling=max??Math.max(1,reference??0,...methods.map(id=>metric(id)?.value??0));
  return <section className="speed-chart">
    <h3>{title}</h3><p className="speed-chart-legend">{description}</p>
    {methods.map(id=>{
      const value=metric(id);
      return <div className="speed-chart-method" key={id}>
        <span title={registry[id].description}>{names[id]}</span>
        <div className="speed-chart-row">
          <span className="speed-chart-track" aria-hidden="true"><span style={{width:`${100*(value?.value??0)/ceiling}%`,background:colors[id]}}/></span>
          <span>{value?.value==null?'—':`${format(value.value)}${unit}`}</span>
        </div>
        {value?.count&&<small>{value.count}{value.ci&&` · ${interval(value.ci,format)}`}</small>}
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

function SpeedCharts({result,videos}){
  const measured=core;
  const metric=(id,key)=>result.primary[id].benchmark_available?result.primary[id].metrics[key]:null;
  return <div className="speed-charts">
    <SpeedBars methods={measured} title="Average speed error" description="Average absolute error against the same cyclist’s Manual Speed."
      metric={id=>({...metric(id,'mae'),count:`${result.primary[id].predicted} paired cyclists`})} format={fmt} unit=" mph"/>
    <SpeedBars methods={measured} title="Average crossing timing error" description="Average absolute frame difference from the manual mark."
      metric={id=>{const m=metric(id,'frame_mae');return {...m,count:`${m?.predicted??0} crossing pairs`};}} format={fmt} unit=" frames"/>
    <SpeedBars methods={measured} title="Manual reference coverage" description="Riders with estimates out of all riders with independent Manual Speed."
      metric={id=>{const s=result.primary[id];return {...metric(id,'coverage'),count:`${s.predicted} of ${s.eligible} cyclists`};}} max={1} format={percent}/>
    <SpeedBars methods={measured} title="Accuracy among estimates" description="Share within ±2 mph of Manual Speed, among cyclists with both speeds."
      metric={id=>{const s=result.primary[id];return {...metric(id,'within_2'),count:`${s.within_tolerance} of ${s.predicted} estimates`};}} max={1} format={percent}/>
    <section className="speed-chart">
      <h3>Accuracy across all eligible references</h3>
      <p className="speed-chart-legend">Green · within ±2 mph &nbsp; Orange · outside ±2 mph &nbsp; Gray · missing</p>
      {measured.map(id=>{
        const s=result.primary[id];
        const counts=[s.within_tolerance,s.predicted-s.within_tolerance,s.without_speed];
        return <div key={id} className="speed-chart-method">
          <span title={registry[id].description}>{names[id]}</span>
          <div className="speed-stacked" role="img" aria-label={`${counts[0]} correct, ${counts[1]} incorrect, ${counts[2]} missing`}>
            {counts.map((count,i)=><span key={i} style={{width:`${s.eligible?100*count/s.eligible:0}%`,background:['#158064','#ad5615','#b7c4cd'][i]}}/>)}
          </div>
          <small>{counts[0]} within ±2 · {counts[1]} outside · {counts[2]} missing
            {s.eligible>0&&` · ${percent(counts[0]/s.eligible)} overall`}
            {s.metrics.within_2_all.ci&&` · ${interval(s.metrics.within_2_all.ci,percent)}`}</small>
        </div>;
      })}
    </section>
    <SpeedScatter result={result} videos={videos}/>
  </div>;
}

function AvailableSpeedCharts({rows,stats,reference}){
  const methods=['current','manual',...core];
  return <div className="speed-charts">
    <SpeedBars title="Mean available speed" description={reference
      ?`Each bar averages that method’s available speeds. The Excel facility mean is ${fmt(reference.mean_mph)} mph (n=${reference.sample}).`
      :'Each bar averages that method’s available speeds.'}
      methods={methods} format={fmt} unit=" mph" reference={reference?.mean_mph}
      metric={id=>{const s=stats(id);return {value:s.mean,count:`${s.n} cyclists with speed`};}}/>
    <SpeedBars title="Coverage across reviewed cyclists" description="Cyclists with a speed from this method ÷ all reviewed cyclists in this selection."
      methods={methods} max={1} format={percent}
      metric={id=>{const s=stats(id);return {value:rows.length?s.n/rows.length:null,count:`${s.n} of ${rows.length} cyclists`};}}/>
  </div>;
}

export default function LocationSpeedMethods({location,timeOfDay,segment,videos,revision,inventory,references}){
  const [chartSample,setChartSample]=useState('independent');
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
    setResult(null);setError('');
    fetch(url,{signal:controller.signal,cache:'no-store'}).then(r=>{
      if(!r.ok)throw Error('Could not load the independent comparison.');
      return r.json();
    }).then(data=>{if(!controller.signal.aborted)setResult(data);})
      .catch(e=>{if(!controller.signal.aborted)setError(e.message);});
    return ()=>controller.abort();
  },[url,revision]);
  if(!inventory)return null;
  const rows=inventory.riders.filter(r=>!video||r.video_id===video);
  const ref=references.find(r=>r.location===reference)??references[0];
  
  const stats=id=>{const speeds=rows.map(r=>r.speeds[id]).filter(Number.isFinite);
    return {n:speeds.length,mean:speeds.length?speeds.reduce((a,b)=>a+b,0)/speeds.length:null};};
  const matched=result?.reference_riders??0;
  const candidates=core.map(id=>({id,...stats(id)})).filter(item=>item.n>0);
  const closest=ref&&candidates.length?Math.min(...candidates.map(m=>Math.abs(m.mean-ref.mean_mph))):null;
  const winners=closest==null?[]:candidates.filter(m=>Math.abs(Math.abs(m.mean-ref.mean_mph)-closest)<1e-9);
  const columns=[
    ['name','Method'],['mean','Mean mph'],['excel',`Δ from ${names.excel} · mph`],
    ['coverage','All reviewed coverage'],['paired','Manual reference coverage'],['mae','Speed MAE · mph'],
    ['bias','Signed bias · mph'],['frame','Crossing MAE · frames'],['frameWithin','Within ±2 frames'],['accuracy','Within ±2 mph · estimates'],
    ['overall','Within ±2 mph · all references'],['missing','Benchmark abstentions'],
  ];
  const report=core.map(id=>{
    const observed=stats(id), benchmark=core.includes(id)?result?.primary[id]:null;
    const s=benchmark?.benchmark_available?benchmark:null;
    const error=s?.metrics;
    return {id,name:names[id],mean:observed.mean,excel:ref&&observed.mean!=null?observed.mean-ref.mean_mph:null,
      coverage:rows.length?observed.n/rows.length:null,observed,paired:error?.coverage.value,
      mae:error?.mae.value,bias:error?.bias.value,frame:error?.frame_mae.value,frameWithin:error?.frame_mae.within_2,accuracy:error?.within_2.value,
      overall:error?.within_2_all.value,missing:s?.without_speed,s,benchmark};
  });
  const sortRows=(a,b)=>{
    const x=a[sort.key],y=b[sort.key];
    if(x==null||y==null)return x==null?(y==null?0:1):-1;
    const cmp=typeof x==='string'?x.localeCompare(y):x-y;
    return sort.ascending?cmp:-cmp;
  };
  const cell=(m,key)=>{
    const pct=['coverage','paired','accuracy','overall','frameWithin'].includes(key);
    const format=pct?percent:['excel','bias'].includes(key)?signed:key==='missing'?String:fmt;
    const summary=m.s;
    const ciKey={paired:'coverage',mae:'mae',bias:'bias',frame:'frame_mae',accuracy:'within_2',overall:'within_2_all'}[key];
    const ci=key==='frameWithin'?interval(summary?.metrics.frame_mae.within_2_ci,percent):summary&&ciKey?interval(summary.metrics[ciKey].ci,pct?percent:fmt):null;
    const count=key==='mean'?`n=${m.observed.n}`:key==='coverage'?`${m.observed.n} / ${rows.length}`:
      ['paired','overall','missing'].includes(key)&&summary?`${key==='paired'?summary.predicted:key==='overall'?summary.within_tolerance:summary.without_speed} / ${summary.eligible}`:
      ['frame','frameWithin'].includes(key)&&summary?`${summary.metrics.frame_mae.predicted} / ${summary.metrics.frame_mae.eligible} crossings`:
      ['mae','bias','accuracy'].includes(key)&&summary?`${summary.predicted} paired cyclists`:null;
    return <td key={key}>{m[key]==null?'—':format(m[key])}{count&&<small>{count}</small>}{ci&&<small>{ci}</small>}</td>;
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
      {(matched>0||result?.reference_crossings>0)&&<a className="btn" href={url+'&format=csv'} download>Download metrics</a>}
    </div>
    <p className="speed-brief"><strong>{rows.length} reviewed cyclists</strong> · {matched} independent {names.manual} references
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
    {winners.length>0&&<div className="excel-speed-winner">
      <strong>Closest to the Excel facility mean</strong>
      {winners.map(winner=><span key={winner.id}>{names[winner.id]} · {fmt(winner.mean)} mph · {winner.n} of {rows.length} cyclists · {fmt(closest)} mph absolute difference</span>)}
      <small>Methods can cover different cyclists. Use the independent Manual Speed columns for individual accuracy.</small>
    </div>}
    <div className="results-table-wrap"><table className="atomic-speed-table">
      <caption>Speed by methodology · confidence intervals are 95% video bootstrap</caption>
      <thead><tr>{columns.map(([key,label])=><th key={key} scope="col" aria-sort={sort.key===key?(sort.ascending?'ascending':'descending'):undefined}>
        <button type="button" className="link" onClick={()=>setSort({key,ascending:sort.key!==key||!sort.ascending})}>{label}{sort.key===key?(sort.ascending?' ↑':' ↓'):''}</button>
      </th>)}</tr></thead>
      <tbody>{report.sort(sortRows).map(m=><tr key={m.id}>
        <th scope="row" title={registry[m.id].description}>{m.name}
          {m.s?.rank&&<small>Development rank {m.s.rank}</small>}
          {m.benchmark&&!m.benchmark.benchmark_available&&<small>Independent comparison unavailable</small>}
        </th>{columns.slice(1).map(([key])=>cell(m,key))}
      </tr>)}</tbody>
    </table></div>
    <p className="results-note">Development rank uses the number within ±2 mph across all eligible Manual Speed references. Lower paired MAE breaks ties.</p>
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
        <option value="independent">Independent manual comparisons</option>
        <option value="available">All available speeds</option>
      </select></label></div>
      {chartSample==='available'?<AvailableSpeedCharts rows={rows} stats={stats} reference={ref}/>:
        error?<p role="alert">{error}</p>:!result?<p role="status">Loading charts…</p>:
        matched>0||result.reference_crossings>0?<>{<p className="speed-brief">
          Based on {matched} independent manual speeds and {result.reference_crossings} marked crossings.
        </p>}<SpeedCharts result={result} videos={videos}/></>:
        <p>No independent manual comparisons for this selection. Choose All available speeds to see estimates.</p>}
    </section>
    <details className="speed-result-notes">
      <summary>Speed methods and reference definitions</summary>
      <dl>
        {Object.entries(registry).map(([id,method])=><div className="method-definition" key={id}><dt>{method.name}</dt><dd>{method.description}</dd></div>)}
        <div className="method-definition"><dt>Independent annotations</dt><dd>A reviewer marks front-tire contact on each timing line without seeing the estimates. These marks support individual accuracy comparisons. All available speeds includes riders without manual marks.</dd></div>
        <div className="method-definition"><dt>Historical strategies</dt><dd>Hybrid, Routed and Ensemble remain in research exports. The original frozen Direction Shift configuration and results are preserved.</dd></div>
      </dl>
      <p>Independent charts use saved development validation predictions. All available speeds summarizes the results currently available from saved or live runs. The Excel reference is a facility-level speed sample.</p>
    </details>
  </section>;
}
