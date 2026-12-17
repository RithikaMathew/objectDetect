import {useState} from 'react';
import {distribution} from './reviewStats.mjs';

export default function ManualDistribution({rows}){
  const [filter,setFilter]=useState('all');
  const data=distribution(rows);
  if(!data)return <p>No complete manual speeds in this selection. Mark both timing lines to populate the distribution.</p>;
  const {items,bins,median,width,low,high,screen}=data;
  const flags=items.filter(i=>i.flag);
  const peak=Math.max(...bins.map(b=>b.items.length));
  const visible=filter==='flags'?flags:bins[filter]?.items??items;
  return <section className="speed-chart manual-dist" aria-label="Manual speed distribution">
    <h3>Manual speed distribution</h3>
    <p>{items.length} cyclists · Minimum <b>{items[0].speed.toFixed(2)}</b> · Median <b>{median.toFixed(2)}</b> · Maximum <b>{items.at(-1).speed.toFixed(2)} mph</b></p>
    <p className="speed-chart-legend">{screen?
      <>Flagged for review · {flags.length} speeds below {low.toFixed(2)} or above {high.toFixed(2)} mph (1.5 × IQR beyond the quartiles). Flags do not exclude measurements.</>:
      'Automatic flags require at least four speeds and a nonzero interquartile range. Inspect the lowest and highest speeds below.'}</p>
    <div className="manual-hist">{bins.map(({from,items:group},i)=>
      <button type="button" key={from} disabled={!group.length} aria-pressed={filter===i}
        onClick={()=>setFilter(filter===i?'all':i)} title={from+' to under '+(from+width)+' mph'}>
        <b>{group.length}</b><span style={{height:100*group.length/peak+'px'}} className={group.some(x=>x.flag)?'flagged':''}/>
        <small>{from}–&lt;{from+width}</small>
      </button>)}</div>
    <p className="speed-chart-legend">Manual speed (mph) · Select a bar to see cyclists. Orange bins contain flagged speeds.</p>
    <div className="results-filters">
      <button className="btn" onClick={()=>setFilter('all')}>All speeds ({items.length})</button>
      <button className="btn" disabled={!flags.length} onClick={()=>setFilter('flags')}>Review flags ({flags.length})</button>
    </div>
    <div className="manual-list" aria-live="polite">{visible.map(({r,speed,flag})=>
      <a key={r.video_id+':'+r.track_id} href={'#/job/'+r.video_id+'?rider='+r.track_id}>
        <strong>{speed.toFixed(2)} mph {flag&&<em>{flag}</em>}</strong>
        <span>#{r.track_id} · {r.video_name||r.video_id}</span>
      </a>)}</div>
  </section>;
}
