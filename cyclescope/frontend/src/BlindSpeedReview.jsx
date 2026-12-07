import {useEffect,useState} from 'react';
import Stage from './Stage';
import {drawTimingLines,drawContact} from './timingOverlay';
import {api} from './api';

export default function BlindSpeedReview({id,riderId}){
  const [clip,setClip]=useState(null),[seek,setSeek]=useState(null);
  const [slot,setSlot]=useState(0),[marks,setMarks]=useState([null,null]);
  const [reviewer,setReviewer]=useState(''),[unexposed,setUnexposed]=useState(false);
  const [error,setError]=useState(''),[busy,setBusy]=useState(false),[saved,setSaved]=useState(false);
  const url=`/api/jobs/${id}/tracks/${riderId}/blind-speed`;
  useEffect(()=>{
    const controller=new AbortController();
    fetch(url,{signal:controller.signal}).then(async response=>{
      const data=await response.json();
      if(!response.ok)throw Error(data.detail||'The video could not be loaded.');
      if(!controller.signal.aborted){setClip(data);setSeek({frame:data.first_frame,n:0});}
    }).catch(err=>{if(!controller.signal.aborted)setError(err.message);});
    return ()=>controller.abort();
  },[url]);
  const save=async()=>{
    setBusy(true);setError('');
    try{
      const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({reviewer,unexposed,contacts:marks})});
      const data=await response.json();
      if(!response.ok)throw Error(data.detail||'The pair could not be saved.');
      setSaved(true);
    }catch(err){setError(err.message);}
    finally{setBusy(false);}
  };
  return <section className="speed-workspace">
    <h1>Blind speed review · Cyclist #{riderId}</h1>
    {error&&<p role="alert">{error}</p>}
    {clip&&<>
      <p>{clip.video_name}. The rider track spans approximately frames {clip.first_frame}–{clip.last_frame}. For each line, select the first frame where the front tire touches or passes the line and click its ground contact point.</p>
      {saved?<p role="status">Independent pair saved for a future evaluation. Your review marks are preserved separately.</p>:<>
        <label>Marking <select value={slot} onChange={e=>setSlot(Number(e.target.value))}>
          <option value={0}>Line 1 · orange</option><option value={1}>Line 2 · cyan</option>
        </select></label>
        <Stage src={api.videoUrl(id)} fps={clip.fps} frameTimes={clip.times} seekTo={seek}
          render={(ctx,frame,sx,sy)=>{
            drawTimingLines(ctx,clip.lines,sx,sy,ctx.canvas.width/sx,ctx.canvas.height/sy,slot);
            marks.forEach((mark,i)=>{if(mark?.frame===frame)drawContact(ctx,mark.point,sx,sy,`Line ${i+1}`);});
          }} onPoint={(point,frame)=>{
            setMarks(previous=>previous.map((mark,i)=>i===slot?{point,frame}:mark));
            if(slot===0&&!marks[1])setSlot(1);
          }}/>
        <div className="speed-crossing-cards">{marks.map((mark,i)=><div className="speed-crossing-card" key={i}>
          <strong>Line {i+1}</strong>{mark?
            <button className="link" onClick={()=>{setSlot(i);setSeek({frame:mark.frame,n:Math.random()});}}>Frame {mark.frame}</button>
            :<span>No mark yet</span>}
        </div>)}</div>
        <p><label>Reviewer <input value={reviewer} maxLength={100} onChange={e=>setReviewer(e.target.value)}/></label></p>
        <p><label><input type="checkbox" checked={unexposed} onChange={e=>setUnexposed(e.target.checked)}/> I have not seen automatic estimates or prior contact marks for this rider.</label></p>
        <button className="btn primary" disabled={busy||!marks.every(Boolean)||!reviewer.trim()||!unexposed} onClick={save}>Save independent pair</button>
      </>}
    </>}
  </section>;
}
