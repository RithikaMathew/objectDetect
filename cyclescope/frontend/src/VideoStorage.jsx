import {useState,useEffect} from 'react';

export default function VideoStorage({id}) {
  const [state,setState]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
  useEffect(()=>{let active=true;fetch(`/api/jobs/${id}/video-storage`).then(r=>r.ok?r.json():null).then(s=>{if(active)setState(s)}).catch(()=>{});return()=>{active=false}},[id]);
  async function update(){
    setBusy(true);setError('');
    try {
      const r=await fetch(`/api/jobs/${id}/video-storage?pinned=${!state?.pinned}`,{method:'PUT'});
      const data=await r.json();if(!r.ok)throw Error(data.detail||'Download failed');setState(data);
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  return <span><button className="btn quiet" disabled={busy} onClick={update}>{busy?'Downloading…':state?.pinned?'✓ Kept offline · release':'Keep offline'}</button>{error&&<small role="alert">{error}</small>}</span>;
}
