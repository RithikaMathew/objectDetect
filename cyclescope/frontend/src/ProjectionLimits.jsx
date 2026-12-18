import usePlaneDraft from './usePlaneDraft';
import {folderArea,extents,surfaces} from './HomographySetup';
import {useEffect,useState} from 'react';
import registry from '../../config/speed_methodologies.json';

const modes={...extents,across25:'Sides +25%',across50:'Sides +50%',along25:'Ends +25%',both25:'All edges +25%',both50:'All edges +50%',pose_inside:'Pose contact · inside',pose_across50:'Pose contact · sides +50%',pose_both25:'Pose contact · all edges +25%'};
const names={...modes,edge_fill:"Fill gaps · sides then frame edges",homography:'Frozen independent H',audit:'Evidence audit',recover25:'Fill gaps · all edges 25%',recover50:'Fill gaps · all edges 25 then 50%',lateral_recovery:'Fill gaps · sides 25 then 50%'};
const fmt=n=>Number.isFinite(n)?n.toFixed(3):'—';
const ring=q=>[0,1,3,2].map(i=>q[i].join(',')).join(' ');
const order=[0,1,3,2];
const blank=()=>({corners:[null,null,null,null],width:'',length:''});
function read(key){
 try{return JSON.parse(localStorage.getItem(key))||blank()}catch{return blank()}
}
function Results({rows,row,site}){
 const [all,setAll]=useState(false);
 const sample=all?'Development':site;
 return <details>
  <summary>Compare coverage and errors with all eight methods</summary>
  {site!=='Baxter'&&<label><input type="checkbox" checked={all} onChange={e=>setAll(e.target.checked)}/> Pool development locations</label>}
  <p>{sample} · Full saved sample. MAE is mean absolute error in mph. The last two columns compare each row with Sides +50% on the same riders. Manual speeds enter scoring only.</p>
  <div className="results-table-wrap"><table><thead><tr>{['Method','This rider (mph)','Coverage','MAE','Signed bias','Matched riders','Matched MAE','Sides +50% MAE'].map(t=><th key={t}>{t}</th>)}</tr></thead>
  <tbody>{rows.filter(r=>r.site===sample).map(r=><tr key={r.method}><th>{names[r.method]||registry[r.method]?.name||r.method}</th><td>{fmt(row[r.method])}</td><td>{r.n}/{r.total}</td><td>{fmt(r.mae)}</td><td>{fmt(r.bias)}</td><td>{r.paired}</td><td>{fmt(r.pairedMAE)}</td><td>{fmt(r.pairedH)}</td></tr>)}</tbody></table></div>
  <p>Fill gaps retains the frozen estimate, then the audit estimate, then tries the indicated margins. Each other margin refits the longest continuous span. Additional noisy points can cause rejection.</p>
 </details>
}
export default function ProjectionLimits({data,path,url}){
 const [mode,setMode]=useState('across50');
 const [plane,setPlane]=useState('Road');
 const storage=label=>'cyclescope-experimental-plane-v1:'+data.video+':'+label;
 const [draft,setDraft]=useState(()=>read(storage('Road')));
 const [corner,setCorner]=useState(0),[applied,apply]=useState(null);
 const [status,message]=useState('');
 const teamDraft=usePlaneDraft(data.video,'projection/'+data.pair+'/'+plane,message);
 const [reply,setReply]=useState(null);
 const custom=mode==='custom',baxter=data.site==='Baxter';
 const ready=!custom||!!applied;
 const coverage=custom?draft.extent||'inside':mode;
 const [central,setCentral]=useState(null);
 useEffect(()=>{
   const c=new AbortController();
   fetch('/api/jobs/'+data.video+'/ground-planes',{signal:c.signal}).then(r=>r.ok?r.json():null)
     .then(result=>{if(!c.signal.aborted)setCentral({video:data.video,areas:result?.areas})}).catch(()=>{});
   return ()=>c.abort();
 },[data.video]);
 const shared=central?.video===data.video&&central.areas?.[data.pair+'/'+plane];
 const savedArea=shared||folderArea(data.site,720,480,plane);
 const edges=coverage==='edge_strip'||coverage==='full_frame';
 const query='/api/projection-limits/'+path+'?'+new URLSearchParams(custom?{mode:coverage,rectangle:JSON.stringify(applied)}:{mode});
 useEffect(()=>{
   if(!ready)return;
   const c=new AbortController();
   fetch(query,{signal:c.signal}).then(r=>r.json()).then(result=>{if(!c.signal.aborted)setReply({query,result})}).catch(()=>{if(!c.signal.aborted)setReply({query,result:{detail:'Experiment unavailable.'}})});
   return ()=>c.abort();
 },[query,ready]);
 const result=ready&&reply?.query===query?reply.result:null;
 const fit=result?.fit,points=fit?.points||[];
 const q=custom?draft.corners:data.src;
 const width=custom?Number(draft.width):null;
 const length=custom?Number(draft.length):data.distance;
 function edit(next){setDraft(next);apply(null);message('')}
 function place(e){
   if(!custom||!url)return;
   const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(e.currentTarget.getScreenCTM().inverse());
   const corners=[...q];
   corners[corner]=[Math.min(719,Math.max(0,Math.round(p.x))),Math.min(479,Math.max(0,Math.round(p.y)))];
   edit({...draft,corners});
   setCorner(order[(order.indexOf(corner)+1)%4]);
 }
 function save(){
   try{localStorage.setItem(storage(plane),JSON.stringify(draft));message('Saved in this browser for this recording and surface.')}catch{message('Could not save in browser storage.')}
 }
 const ax=['along25','both25','pose_both25'].includes(mode) ? 0.25 : mode==='both50' ? 0.5 : 0;
 const ay=mode.includes('50') ? 0.5 : mode!=='along25'&&mode.includes('25') ? 0.25 : 0;
 const rx=Math.max(390,...points.map(p=>Math.abs(p.u-.5)*720-330));
 const ry=Math.max(180,...points.map(p=>Math.abs(p.v-.5)*300-120));
 const [open,setOpen]=useState(false);
 return <details className="projection-limits" onToggle={e=>setOpen(e.currentTarget.open)}>
  <summary>Spatial extrapolation and independent calibration</summary>
  <p>These experiments use unclipped, moving detector, corrected and tracker boxes. Display interpolation and predicted continuations are excluded. Margins extend the spatial mapping on each side. No future frames are generated.</p>
  <label>Experiment <select aria-label="Experiment" value={mode} onChange={e=>setMode(e.target.value)}>
    {Object.entries(modes).filter(([m])=>!baxter||!m.startsWith('pose')).map(([m,n])=><option key={m} value={m}>{n}</option>)}
    <option value="custom">Independent four-point area</option>
  </select></label>
  <p><a href={'#/location-setup/homography/'+encodeURIComponent(data.site)}>Open folder calibration</a></p>
  {custom&&<fieldset>
    <legend>Experimental ground plane · {data.video}</legend>
    <p>Choose four corners of a measured rectangle on one flat surface. Click A → B across the near end, then D → C across the far end. AC follows the travel direction. Select any letter to reposition it.</p>
    <label>Surface <select value={plane} onChange={e=>{setPlane(e.target.value);edit(read(storage(e.target.value)));setCorner(0)}}>{surfaces.map(s=><option key={s}>{s}</option>)}</select></label>
    {shared?.mode==='automatic'?<p>Approved normalized calibration · reference {shared.reference}. Use Extend lines to frame edges for the frozen timing pair.</p>:savedArea&&<button className="btn" onClick={()=>{edit(savedArea);setCorner(0)}}>Load folder calibration</button>}
    <label>Projection coverage<select value={coverage} onChange={e=>edit({...draft,extent:e.target.value})}>{Object.entries(extents).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
    {draft.reference&&draft.reference!==data.video&&<p>Check camera alignment against reference {draft.reference} before evaluating.</p>}
    {['length','width'].map(k=><label key={k}> {k==='length'?'Length AC':'Width AB'} (ft) <input aria-label={k==='length'?'Length AC (ft)':'Width AB (ft)'} type="number"  min="0.1" step="any" style={{width:92}} value={draft[k]} onChange={e=>edit({...draft,[k]:e.target.value})}/></label>)}
    <div className="btns">{order.map(i=><button key={i} className={corner===i?'btn primary':'btn'} aria-pressed={corner===i} onClick={()=>setCorner(i)}>{'ABCD'[i]} {q[i]?.join(', ')}</button>)}
    <button className="btn" onClick={()=>{edit(blank());setCorner(0)}}>Clear draft</button>
    <button className="btn primary" disabled={!q.every(Boolean)||!(length>0&&width>0)} onClick={()=>apply(draft)}>Evaluate area</button>
    {fit&&<button className="btn" onClick={save}>Save local area</button>}
    {teamDraft.loaded&&<button className="btn" onClick={()=>teamDraft.save(draft)}>Save server draft</button>}
    {teamDraft.draft&&<button className="btn" onClick={()=>edit(teamDraft.draft)}>Load server draft</button>}</div>
    <p role="status">{status}</p>
    <small>Draft edits are local. Approve shared calibrations in Draw Yellow Lines &amp; Homography. Verify camera alignment before reuse. Surface labels identify presets. Choose the correct surface for this rider. The yellow lines and production settings stay unchanged.</small>
  </fieldset>}
  {baxter&&<p>Baxter has no full Pose trajectory available. {data.media==='reference'?'The background is a reference still from another time. Check camera alignment.':''}</p>}
  {result?.detail&&<p role="alert">{String(result.detail)}</p>}
  {ready&&!result&&<p>Loading experiment…</p>}
  {fit&&<p><strong>{fit.reason||fmt(fit.mph)+' mph · '+(fit.outside?'spatially extrapolated':'inside area')}</strong> · {fit.n} screened positions ({fit.outside} outside) · {fit.feet.toFixed(2)} ft longitudinally in {fit.seconds.toFixed(3)} s · manual reference {fmt(result.row.reference)} mph</p>}
  <div style={{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(min(100%,340px),1fr))',gap:12}}>
   <svg aria-label="Independent area editor" viewBox="0 0 720 480" style={{background:'#152332',cursor:custom?'crosshair':'default',width:'100%'}} onClick={place}>
    {open&&url&&<svg width="720" height="480" overflow="hidden"><image href={url} width="720" height="740"/></svg>}
    {result?.road?.length>0&&<polygon points={result.road.map(p=>p.join(',')).join(' ')} fill="none" stroke="#fff" strokeDasharray="6 4" strokeWidth="3"/>}
    {[0,2].map(i=><line key={i} x1={data.src[i][0]} y1={data.src[i][1]} x2={data.src[i+1][0]} y2={data.src[i+1][1]} stroke="#ffdf00" strokeWidth="4"/>)}
    {coverage==='edge_strip'&&q.every(Boolean)&&[0,2].map(i=>{
     const [x,y]=q[i],dx=q[i+1][0]-x,dy=q[i+1][1]-y;
     return <line key={i} x1={x-dx*100} y1={y-dy*100} x2={x+dx*100} y2={y+dy*100} stroke="orange" strokeWidth="3" strokeDasharray="9 5"/>;
    })}
    {coverage==='full_frame'&&<rect x="2" y="2" width="716" height="476" fill="none" stroke="orange" strokeWidth="4"/>}
    {q.every(Boolean)&&<polygon points={ring(q)} stroke="#79eaff" strokeWidth="2" fill="#20ddea18"/>}
    {points.map(p=><circle key={p.f} cx={p.x} cy={p.y} r="3" fill={p.used?p.outside?'orange':'cyan':'#aaa'}/>)}
    {q.map((pt,i)=>pt&&<g key={i}><circle cx={pt[0]} cy={pt[1]} r="6" fill="cyan"/><text x={pt[0]} y={Math.max(22,pt[1]-9)} fontSize="20" fill="white" stroke="black" strokeWidth="4" paintOrder="stroke">{'ABCD'[i]}</text></g>)}
   </svg>
   <svg aria-label="Projected experimental positions" viewBox={[-rx,-ry,720+2*rx,300+2*ry].join(" ")} style={{width:'100%',background:'#152332'}}>
    {coverage==='edge_strip'&&[0,720].map(x=><line key={x} x1={x} x2={x} y1={-ry} y2={300+ry} stroke="orange" strokeWidth="4" strokeDasharray="12 6"/>)}
    {!edges&&<rect x={-720*ax} y={-300*ay} width={720*(1+2*ax)} height={300*(1+2*ay)} fill="none" stroke="orange" strokeWidth="3" strokeDasharray="12 6"/>}
    <rect width="720" height="300" fill="#20ddea18" stroke="cyan" strokeWidth="3"/>
    {points.map(p=><circle key={p.f} cx={720*p.u} cy={300*p.v} r="6" fill={p.used?p.outside?'orange':'cyan':'#aaa'}><title>Frame {p.f} · {p.source} · {(length*p.u).toFixed(2)} ft along · {width?(width*p.v).toFixed(2)+' ft across':(100*p.v).toFixed(1)+'% across'}</title></circle>)}
   </svg>
  </div>
  <p>Cyan marks the rectangle and screened interior samples. Orange marks the allowed margin and screened exterior samples. Gray samples are excluded. The right view normalizes width and may crop distant points. Hover for coordinates. Speed uses longitudinal motion only.</p>
  {result?.counts&&<p>White dashes show the saved Baxter road outline. {result.counts.outsideOnRoad} of {result.counts.outside} positions excluded as outside in the audit fall inside that outline.</p>}
  {result?.summary&&<Results rows={result.summary} row={result.row} site={data.site}/>}
 </details>
}
