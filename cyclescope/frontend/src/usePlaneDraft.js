import {useEffect,useState} from 'react';

export default function usePlaneDraft(video,key,notify){
  const url='/api/jobs/'+video+'/homography-draft?key='+encodeURIComponent(key);
  const [record,set]=useState(null);
  useEffect(()=>{
    let active=true;
    fetch(url,{cache:'no-store'}).then(r=>r.ok?r.json():Promise.reject())
      .then(v=>{if(active)set({...v,url})})
      .catch(()=>{if(active)notify('Draft unavailable. Reconnect and reload.')});
    return ()=>{active=false};
  },[url]);
  const current=record?.url===url?record:null;
  async function save(draft){
    if(!current)return notify('Load the saved draft before editing.');
    try{
      const r=await fetch(url,{method:'PUT',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({draft,revision:current.revision})});
      const v=await r.json();
      if(!r.ok)throw Error(v.detail);
      set({...v,url});
      notify('Draft saved. Approved calibration unchanged.');
    }catch(e){notify(e.message||'Could not save draft.')}
  }
  return {loaded:!!current,draft:current?.draft,save};
}
