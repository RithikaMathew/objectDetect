import AssistedWidths from './AssistedWidths';
import {Trace,Locations,Change} from './ProjectionView';
import {useEffect,useState} from 'react';
import registry from '../../config/speed_methodologies.json';

const methods=['track_based','direction_shift','pose','original_box','ridge','logistic','resnet18','line_strip'];
const fmt=x=>Number.isFinite(x)?x.toFixed(3):'—';
const pct=x=>Number.isFinite(x)?(100*x).toFixed(1)+'%':'—';
const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
function quantile(a,p){
  const i=(a.length-1)*p;
  return a.length?a[Math.floor(i)]+(i%1)*(a[Math.ceil(i)]-a[Math.floor(i)]):null;
}
function metrics(rows,k){
  const e=rows.filter(r=>r.predictions[k]!=null).map(r=>r.predictions[k]-r.reference);
  const a=e.map(Math.abs).sort((x,y)=>x-y);
  const frames=rows.flatMap(r=>r.crossing_errors[k]||[]);
  const n=a.length;
  return [n+'/'+rows.length+' · '+pct(n/rows.length),fmt(mean(a)),fmt(mean(e)),fmt(quantile(a,.5)),fmt(quantile(a,.95)),
    ...[1,2,3].map(v=>pct(a.filter(x=>x<=v).length/n)),pct(a.filter(x=>x<=2).length/rows.length),fmt(mean(frames))];
}
export default function ProjectiveStudy({location,rows,full}){
  const [data,setData]=useState([]),[subset,setSubset]=useState(false),[id,setId]=useState('');
  useEffect(()=>{
    const ctrl=new AbortController();
    fetch('/api/projective-study?'+new URLSearchParams({location}),{signal:ctrl.signal})
      .then(r=>r.ok?r.json():Promise.reject()).then(setData).catch(()=>{if(!ctrl.signal.aborted)setData(null)});
    return ()=>ctrl.abort();
  },[location]);
  if(!data)return <p>Experimental comparison unavailable. Reload to retry.</p>;
  const key=r=>r.video+':'+r.track;
  const selected=new Map(rows.filter(r=>r.split!=='test').map(r=>[r.video_id+':'+r.track_id,r.video_name]));
  const available=data.filter(r=>full||selected.has(key(r)));
  if(!available.length)return null;
  const sample=available.filter(r=>!subset||r.predictions.homography!=null);
  const rider=sample.find(r=>key(r)===id)||sample[0];
  const fit=rider?.configs.standard;
  const reasons={};
  for(const r of available){
    const reason=r.configs.standard.reason||'Accepted';
    reasons[reason]=(reasons[reason]||0)+1;
  }
  return <><AssistedWidths key={location} location={location}/><Locations methods={methods}/> <section className="speed-chart projective" aria-label="Experimental homography comparison">
    <h3>Experimental · Homography comparison</h3>
    <p>Frozen recovery-only predictions → projection-assisted predictions · {available.length} riders with saved manual references. Current Speed stays separate. Later edits do not update this snapshot.</p>
    <p className="speed-chart-legend">Assumes rectangular stripes on a flat path. Scale has no independent survey check. {location==='Baxter'?'Baxter is diagnostic and uses cached image predictions.':'Development sample.'} Independent H measures longitudinal speed over the visible interval.</p>
    <label className="check"><input type="checkbox" checked={subset} onChange={e=>setSubset(e.target.checked)}/> Only riders accepted by independent H</label>
    <p>{Object.entries(reasons).map(([k,v])=>k+' · '+v).join('  /  ')}</p>
    {!sample.length?<p>No qualifying trajectories in this selection.</p>:<>
    <div className="results-table-wrap"><table>
      <caption>{location} · Before → after · {sample.length} riders · errors in mph except timing</caption>
      <thead><tr>{['Method','Projected','Coverage','MAE','Signed bias','Median AE','95th AE','±1','±2','±3','±2 all','Timing MAE (frames)'].map(x=><th key={x}>{x}</th>)}</tr></thead>
      <tbody>{[...methods,'homography'].map(k=>{
        const solo=k==='homography',a=metrics(sample,k),b=solo?null:metrics(sample,k+'_H');
        return <tr key={k}><th>{solo?'Independent H':registry[k].name}</th>
          <td>{solo?'—':sample.filter(r=>r.status[k]==='projected').length}</td>
          {a.map((x,i)=><td key={i}>{i===1&&b?<Change a={x} b={b[i]}/>:<>{x}{b&&x!==b[i]&&<strong> → {b[i]}</strong>}</>}</td>)}</tr>;
      })}</tbody>
    </table></div>
    <p className="speed-chart-legend">MAE is mean absolute speed error in mph, before → with projection. Lower is better. Other unchanged values appear once. A dash means no applicable estimate. Bias is predicted minus manual. Accuracy uses returned speeds, except ±2 all includes missing speeds. Timing uses paired lines. Projected counts show where H was applied.</p>
    <label>Compare cyclist <select value={key(rider)} onChange={e=>setId(e.target.value)}>{sample.map(r=>
      <option key={key(r)} value={key(r)}>#{r.track} · {selected.get(key(r))||'Historical track'} · {r.video}</option>)}</select></label>
    <p>{selected.has(key(rider))?<a href={'#/job/'+rider.video+'?rider='+rider.track}>Open cyclist #{rider.track}</a>:'Historical track · no active review link'} · Manual {fmt(rider.reference)} mph · {rider.distance} ft · {rider.clock}</p>
    <div className="results-table-wrap"><table>
      <thead><tr><th>Method</th><th>Before (mph)</th><th>With H (mph)</th><th>Evidence or fallback reason</th></tr></thead>
      <tbody>{methods.map(k=><tr key={k}><th>{registry[k].name}</th><td>{fmt(rider.predictions[k])}</td><td>{fmt(rider.predictions[k+'_H'])}</td>
        <td>{rider.status[k]} {Object.entries(rider.frames[k]).map(([line,f])=>' · Line '+(Number(line)+2*rider.pair)+' frame '+f.toFixed(2))}</td></tr>)}
        <tr><th>Independent H</th><td>—</td><td>{fmt(rider.predictions.homography)}</td><td>{fit.reason||fit.n+' positions · '+fit.feet.toFixed(1)+' ft · '+fit.seconds.toFixed(2)+' s'+(rider.measured<2?' · tracker-dependent, fewer than two measured positions':'')}</td></tr>
      </tbody>
    </table></div></>}
  </section>
  {rider&&<Trace key={key(rider)} path={rider.video+'/'+rider.track}/>}</>;
}
