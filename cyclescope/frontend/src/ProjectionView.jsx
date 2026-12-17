import ProjectionLimits from './ProjectionLimits';
import {useState,useEffect} from 'react';
import registry from '../../config/speed_methodologies.json';

function useData(url){
  const [data,set]=useState();
  useEffect(()=>{
    const ctrl=new AbortController();
    fetch(url,{signal:ctrl.signal}).then(r=>r.ok?r.json():Promise.reject()).then(set)
      .catch(()=>{if(!ctrl.signal.aborted)set(null)});
    return ()=>ctrl.abort();
  },[url]);
  return data;
}
export function Change({a,b}){
  const delta=Number(b)-Number(a);
  return <>{a} → {b}<small style={{display:'block'}}>{!Number.isFinite(delta)?'No pair':delta===0?'Unchanged':(delta<0?'Improved by ':'Worsened by ')+Math.abs(delta).toFixed(3)+' mph'}</small></>;
}
export function Locations({methods}){
  const data=useData('/api/projective-locations');
  const [method,set]=useState('homography');
  if(!data)return data===null?<p>Location comparison unavailable.</p>:null;
  const solo=method==='homography';
  const fmt=x=>x===''?'—':Number(x).toFixed(3);
  const coverage=r=>r.n+'/'+r.total+' ('+(100*r.coverage).toFixed(1)+'%)';
  return <section className="speed-chart">
    <h3>Homography by location</h3>
    <label>Compare method <select value={method} onChange={e=>set(e.target.value)}>
      <option value="homography">Independent H</option>
      {methods.map(k=><option key={k} value={k}>{registry[k].name}</option>)}
    </select></label>
    <p>Full study sites, regardless of filters · {solo?'Frozen independent H → keep all original estimates and add provisional tracker recoveries.':'Frozen recovery-only → with projection assistance.'} Baxter is diagnostic. Lower mean absolute error (MAE) is better. Positive bias means overestimation.</p>
    <div className="results-table-wrap"><table><thead><tr><th>Location</th><th>Coverage</th><th>MAE (mph)</th><th>Signed bias (mph)</th></tr></thead>
    <tbody>{data.filter(r=>r.method===method).map(a=>{
      const b=data.find(r=>r.location===a.location&&r.method===(solo?'recovery_addendum':method+'_H'));
      return <tr key={a.location}><th>{a.location}</th><td>{coverage(a)} → {coverage(b)}</td><td><Change a={fmt(a.mae)} b={fmt(b.mae)}/></td><td>{fmt(a.bias)} → {fmt(b.bias)}</td></tr>
    })}</tbody></table></div>
  </section>
}
const colors={manual:'#ff7cc7',detector:'#00efff',tracker:'#ff982b',unsupported:'#d0d4df'};
const color=p=>colors[p.source]||'#b594ff';
const tally=(points,k)=>Object.entries(points.reduce((a,p)=>{a[p[k]]=(a[p[k]]||0)+1;return a},{})).map(([key,n])=>key+' '+n).join(' · ');
export function Trace({path}){
  const data=useData('/api/projective-trace/'+path);
  const [expanded,set]=useState(true);
  if(!data)return <p>{data===null?'Trajectory unavailable.':'Loading trajectory…'}</p>;
  const points=expanded?data.points:data.points.filter(p=>p.originalXY).map(p=>{
    const [x,y,u,v,source]=p.originalXY;
    return {...p,x,y,u,v,source,status:p.original};
  });
  return <section className="speed-chart" aria-label="Projection viewer">
    <h3>Projection viewer · #{data.track} · {data.video}</h3>
    <label>Trajectory <select value={expanded?'expanded':'original'} onChange={e=>set(e.target.value==='expanded')}>
      <option value="expanded">Evidence audit</option><option value="original">Frozen study</option>
    </select></label>
    <p>Frozen study reproduces the original screening. Evidence audit restores matching tracker boxes even when a display estimate shares the frame, checks short interpolations against supporting motion and flags stalled boxes. Neither view changes saved speeds.</p>
    {points.length?<Viewer key={String(expanded)} {...{path,data,points}} fit={expanded?data.expanded:data.original}/>:<p>No positions in this trajectory.</p>}
  </section>
}
function Viewer({path,data,points,fit}){
  const chosen=points.filter(p=>p.status==='selected');
  const focus=chosen.length?chosen:points;
  const [index,set]=useState(points.indexOf(focus[Math.floor(focus.length/2)]));
  const [all,show]=useState(true),[archive,compare]=useState(false);
  const p=points[index],real=data.media==='video';
  const frame=real?p.f:data.points[0].f;
  const url='/api/projective-frame/'+path+'/'+frame+'?kind='+data.media;
  const [image,load]=useState({});
  useEffect(()=>{
    const img=new Image();
    img.onload=()=>load({url,ok:true});
    img.onerror=()=>load({url,ok:false});
    const timer=setTimeout(()=>{img.src=url},90);
    return ()=>{clearTimeout(timer);img.onload=img.onerror=null};
  },[url]);
  const first=1+2*data.pair;
  const size=data.distance;
  return <>
    <p><strong>{fit.reason?'Rejected · '+fit.reason:fit.mph.toFixed(2)+' mph'+(data.frozen==null?' · provisional tracker recovery':'')}</strong> · Screened span {fit.feet.toFixed(2)} ft along path in {fit.seconds.toFixed(3)} s · {chosen.length} selected, {points.length-chosen.length} excluded.</p>
    <p>{real?'Original video':data.media==='reference'?'Camera reference from '+data.referenceVideo+' at another time. The rider’s actual video is unavailable. Only the trajectory cursor moves.':'Video unavailable. Geometry only.'} {image.url!==url?'Loading…':!image.ok?'Frame unavailable. Geometry only.':''}</p>
    <div style={{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(min(100%,390px),1fr))',gap:12}}>
    {[false,true].map(bird=>{
      const corners=bird?[[0,0],[0,259],[719,0],[719,259]]:data.src;
      const xy=q=>bird?[719*q.u,259*q.v]:[q.x,q.y];
      const [x,y]=xy(p);
      return <div key={String(bird)}><strong>{bird?'Bird’s-eye view · normalized width':'Camera view · box bottom centers'}</strong>
        <svg role="img" aria-label={bird?'Projected timing zone':'Timing lines and trajectory'} viewBox={bird?'-32 -110 784 480':'-32 0 784 480'} style={{width:'100%',background:'#101c2b',display:'block'}}>
          {image.url===url&&image.ok&&<svg width="720" height={bird?260:480} overflow="hidden"><image href={url} y={bird?-480:0} width="720" height="740"/></svg>}
          <polygon points={[0,1,3,2].map(i=>corners[i].join(',')).join(' ')} stroke="white" strokeWidth="2" strokeDasharray="7 4" fill="#28b9ff22"/>
          {[0,2].map(i=><line key={i} x1={corners[i][0]} y1={corners[i][1]} x2={corners[i+1][0]} y2={corners[i+1][1]} stroke="#ffdf00" strokeWidth="5"/>)}
          {corners.map(([cx,cy],i)=><g key={i}><circle cx={cx} cy={cy} r="6" fill="#ffdf00" stroke="#111"/>
            <text x={cx} y={Math.min(474,Math.max(bird?-85:20,cy+(i%2?25:-12)))} textAnchor="middle" fontSize="19" stroke="#101c2b" strokeWidth="4" paintOrder="stroke" fill="white">{'ABCD'[i]}</text></g>)}
          {archive&&data.archive.map(q=><circle key={q.f} cx={xy(q)[0]} cy={xy(q)[1]} r="3" fill="white"/>)}
          {points.map((q,i)=>{
            const keep=q.status==='selected',[cx,cy]=xy(q);
            return (all||keep)&&<circle key={q.f} cx={cx} cy={cy} r="4" strokeWidth="2" stroke={keep?'#101c2b':color(q)} fill={keep?color(q):'#101c2b88'} style={{cursor:'pointer'}} onClick={()=>set(i)}><title>Frame {q.f} · {q.source} · {q.status}</title></circle>
          })}
          <circle cx={x} cy={y} r="10" fill="none" stroke="white" strokeWidth="3" pointerEvents="none"/>
        </svg></div>
    })}</div>
    <div style={{display:'flex',alignItems:'center',gap:12}}>
      <button disabled={!index} onClick={()=>set(index-1)}>Previous</button>
      <input aria-label="Trajectory position" type="range" min="0" max={points.length-1} value={index} onChange={e=>set(+e.target.value)} style={{flex:1,minWidth:0}}/>
      <button disabled={index===points.length-1} onClick={()=>set(index+1)}>Next</button>
    </div>
    <p>Frame {p.f} (zero-based) · {p.t.toFixed(3)} s · {p.source} · {p.status} · ({p.x.toFixed(1)}, {p.y.toFixed(1)}) px → {(p.u*size).toFixed(2)} ft from AB, {(100*p.v).toFixed(1)}% across. Outside points may fall beyond the view.</p>
    <p>Cyan detector · pink manual · orange inferred tracker · purple display inference · gray unverified. Filled points enter screening. Hollow points are excluded. White ring marks the cursor.</p>
    <label><input type="checkbox" checked={all} onChange={e=>show(e.target.checked)}/> Show excluded positions</label>
    {!!data.archive.length&&<label><input type="checkbox" checked={archive} onChange={e=>compare(e.target.checked)}/> Overlay archived detector track in white (comparison only)</label>}
    <p>{tally(points,'source')}<br/>{tally(points,'status')}</p>
    <p>AB and CD are the two saved yellow lines (pair {first} and {first+1}), ordered left to right. Their endpoints map directly to a rectangle {size} ft long and one unit wide. Width is unknown. Only longitudinal movement contributes to speed, using a robust slope over time. The drawing exaggerates or compresses width.</p>
    <ProjectionLimits data={data} path={path} url={image.url===url&&image.ok?url:null}/>
    <p>Assumes a flat, rectangular zone. Skewed stripes, lens distortion and box motion can bias speed. Screening requires 12 positions, 0.60 s and 12 ft, with gaps at most 0.25 s and fit stability checks. Tracker positions are correlated. Display continuation cannot independently establish speed.</p>
  </>
}
