import {useEffect, useState} from 'react';
import registry from '../../config/speed_methodologies.json';

const options = [
  ['n','Speed coverage'], ['mae','Speed MAE (mph)'], ['bias','Signed bias (mph)'],
  ['frames','Crossing MAE (frames)'], ['lines','Crossing coverage'],
  ['projected','Speeds using projection'], ['better','Matched riders improved'], ['worse','Matched riders worse']
];

function value(row,metric,matched){
  if(!row) return '—';
  if(metric==='n') return (matched?row.matched:row.n)+' / '+row.total;
  if(metric==='lines') return (matched?row.matched_lines:row.lines)+' / '+2*row.total;
  if(['projected','better','worse'].includes(metric)) return row[metric];
  const x=row[(matched?'matched_':'')+metric];
  return x==null?'—':(metric==='bias' && x>0?'+':'')+x.toFixed(3);
}

export default function AssistedWidths({location}){
  const [history,setHistory]=useState(false);
  const [rows,setRows]=useState([]);
  const [site,setSite]=useState(location);
  const [base,setBase]=useState('recovery');
  const [metric,setMetric]=useState('mae');
  const [paired,setPaired]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    setRows([]);
    fetch(history?'/api/assisted-widths':'/api/frame-width',{signal:controller.signal})
      .then(r=>r.ok?r.json():Promise.reject()).then(setRows)
      .catch(()=>{if(!controller.signal.aborted)setRows(null)});
    return ()=>controller.abort();
  },[history]);
  if(!rows) return <p>Homography width comparison unavailable.</p>;
  if(!rows.length) return null;
  const data=rows.filter(r=>r.site===site && r.baseline===base);
  const matched=metric==='better'||metric==='worse'||(metric!=='projected' && paired);
  const timing=['lines','frames'].includes(metric);
  return <section className="speed-chart" aria-label="Homography width comparison">
    <h3>Does a wider homography improve speed estimates?</h3>
    <p>Across all four locations, Direction Shift alone had the lowest error of its four settings. Track-Based improved as the area widened. Only independent homography gained speed coverage.</p>
    <div style={{display:'flex',gap:14,flexWrap:'wrap',alignItems:'center'}}>
      <label>Coverage study <select value={history?'history':'edge'} onChange={e=>setHistory(e.target.value==='history')}>
        <option value="edge">Frame edges</option><option value="history">Historical percentage extensions</option>
      </select></label>
      <label>Study sample <select value={site} onChange={e=>setSite(e.target.value)}>
        {[...new Set(rows.map(r=>r.site))].map(s=><option key={s}>{s}</option>)}
      </select></label>
      <label>No H <select value={base} onChange={e=>setBase(e.target.value)}>
        <option value="recovery">Recovery only</option><option value="original">Original research</option>
      </select></label>
      <label>Measure <select value={metric} onChange={e=>setMetric(e.target.value)}>
        {options.map(([k,name])=><option value={k} key={k}>{name}</option>)}
      </select></label>
      <label><input type="checkbox" checked={matched} disabled={['better','worse','projected'].includes(metric)}
        onChange={e=>setPaired(e.target.checked)}/> Matched cyclists</label>
    </div>
    <div className="results-table-wrap"><table>
      <caption>{site} · {options.find(([k])=>k===metric)[1]} · {data[0]?.total} cyclists</caption>
      <thead><tr><th>Method</th><th>No H</th><th>Original H</th>{history?<><th>+25% each side</th><th>+50% each side</th></>:<th>Frame edges</th>}</tr></thead>
      <tbody>{[...new Set(data.map(r=>r.method))].map(k=>{
        const group=data.filter(r=>r.method===k);
        return <tr key={k}><th>{registry[k]?.name||'Independent H'}</th>
          {[base,'h0',...(history?['h25','h50']:['hedge'])].map(c=>{
            const row=group.find(r=>r.config===c);
            return <td key={c}>{value(row,metric,matched)}
              {row && !['lines','n','projected'].includes(metric) && <small style={{display:'block'}}>n = {timing?(matched?row.matched_lines:row.lines):(matched?row.matched:row.n)}</small>}
            </td>;
          })}</tr>;
      })}</tbody>
    </table></div>
    <p className="speed-chart-legend">All H columns assist recovery-only predictions, keeping direct crossings. Switching to original research changes the reference and matched sample. Bias is predicted minus manual. Matched results use the same riders within each row and the same available lines for timing. Improved and worse compare absolute speed error against the first applicable column.</p>
    {!history&&<p>Across sites, Track-Based and Original Bounding Box improved at all four. Line-Strip improved at three and tied at one. Pose gains were concentrated at Baxter. Keep Direction Shift unchanged. Ridge, Logistic and ResNet18 showed small pooled gains.</p>}
    <details><summary>How to interpret this study</summary>
      <p>These saved results include all study riders at the selected sites regardless of live filters. Combined pools development and Baxter diagnostic riders. The reserved test set is excluded.</p>
      <p>Only lateral limits change. Projection beyond the measured area assumes the same flat surface. Independent H fits speed directly. Its line times are diagnostic intersections within 0.30 seconds of the fit interval. This replay uses the frozen study trajectories, which can differ from the Evidence Audit.</p>
    </details>
  </section>;
}
