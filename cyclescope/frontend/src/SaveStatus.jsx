import {useEffect,useState} from 'react';

const prefix='cyclescope-unsent-v1:';
const requests=new Map();
let active=0, online=true, last='Connected';
const notify=()=>window.dispatchEvent(new Event('cyclescope-save'));
function stash(key,item){
  requests.set(key,item);
  try{sessionStorage.setItem(key,JSON.stringify(item))}catch{/* Retain the in-memory copy. */}
}
function remove(key){
  requests.delete(key);
  try{sessionStorage.removeItem(key)}catch{}
  notify();
}
export function watchSaves(){
  const original=window.fetch.bind(window);
  try{
    for(const key of Object.keys(sessionStorage)){
      if(key.startsWith(prefix))requests.set(key,JSON.parse(sessionStorage.getItem(key)));
    }
  }catch{}
  window.fetch=async(input,init={})=>{
    if(typeof input!=='string'||!input.startsWith('/api/')||!['PUT','PATCH','POST'].includes(init.method)
       ||typeof init.body!=='string'||/speed-methods\/(run|open)|\/api\/help/.test(input))return original(input,init);
    const key=prefix+crypto.randomUUID();
    const item={url:input,method:init.method,body:init.body,headers:Object.fromEntries(new Headers(init.headers)),time:new Date().toISOString()};
    active++;
    stash(key,{...item,pending:true});
    notify();
    try{
      const r=await original(input,init);
      online=r.status!==503;
      if(r.ok){remove(key);last='Saved'}
      else stash(key,{...item,status:r.status});
      return r;
    }catch(e){online=false;stash(key,item);throw e}
    finally{active--;notify()}
  };
  for(const [key,item] of requests)if(item.pending)stash(key,{...item,pending:false});
  window.addEventListener('beforeunload',e=>{
    if(active||requests.size){e.preventDefault();e.returnValue=true}
  });
}
export default function SaveStatus(){
  const [,refresh]=useState(0);
  const [show,toggle]=useState(false);
  useEffect(()=>{
    const update=()=>refresh(n=>n+1);
    window.addEventListener('cyclescope-save',update);
    async function check(){
      try{online=(await fetch('/api/config',{cache:'no-store',signal:AbortSignal.timeout(10000)})).ok}
      catch{online=false}
      update();
    }
    check();
    const timer=setInterval(check,30000);
    return ()=>{clearInterval(timer);window.removeEventListener('cyclescope-save',update)};
  },[]);
  const failed=[...requests].filter(([,v])=>!v.pending);
  const status=!online?'Disconnected':active?'Saving…':failed.some(([,v])=>v.status===409)?'Conflict':failed.length?'Unsaved':last;
  return <aside className={'save-state '+(!online||failed.length?'warning':'')}>
    <button aria-live="polite" onClick={()=>toggle(!show)}>{status}{failed.length?' · '+failed.length+' to check':''}</button>
    {show&&<div><p>{failed.length?'Reconnect and reload the recording. Check whether each change was saved before reapplying it. No automatic retries.':
      !online?'CycleScope can’t reach the server or shared storage. Keep this tab open while you reconnect.':
      active?'CycleScope is saving your changes. Wait for Saved before leaving.':
      last==='Saved'?'Your last submitted edit was saved. Save any unfinished drawings before leaving.':
      'CycleScope can reach the website server and, in shared mode, the Orange library. To check your HiPerGator SSH connection, open Analyze and select Check connection.'}</p>
    {failed.map(([key,v])=><div key={key}><small>{v.method} {v.url} · {v.time}</small>
      <details><summary>View attempted edit</summary><pre>{v.body}</pre></details>
      <a download="cyclescope-edit.json" href={'data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(v))}>Download copy</a>
      <button onClick={()=>{if(confirm('Remove this recovery copy?'))remove(key)}}>Dismiss</button></div>)}</div>}
  </aside>;
}
