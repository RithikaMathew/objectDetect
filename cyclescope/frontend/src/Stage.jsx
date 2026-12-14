import { frameAtTime, timeAtFrame } from "./frameTiming";
import { useEffect, useRef, useState } from "react";

const playbackRates = [0.5, 1, 1.5, 2, 3, 4, 6, 8];

/**
 * Video + canvas overlay + frame-accurate controls.
 *  render(ctx, frame, sx, sy)  called every animation frame; sx/sy convert video px -> canvas px
 *  mode "draw": drag to create a box -> onBox([x1,y1,x2,y2], frame)   (video px)
 *  any mode:    click -> onPoint([x,y], frame)                         (video px)
 *  seekTo: {frame, n} object; change it to jump to a frame
 */
export default function Stage({ src, fps, render, mode = "view", onPoint, onPointUnavailable, onBox, seekTo, frameTimes, onFrame }) {
  const [videoState,setVideoState]=useState('loading');
  const [playbackRate,setPlaybackRate]=useState(1);
  const pendingSeek=useRef(null), scrubbing=useRef(false), seeking=useRef(null);
  const [preview,setPreview]=useState(null);
  const [seekFrame,setSeekFrame]=useState(null);
  const video = useRef(null), canvas = useRef(null), drag = useRef(null), renderRef = useRef(render);
  renderRef.current = render;
  const [frame, setFrame] = useState(0), [playing, setPlaying] = useState(false), [dur, setDur] = useState(0);
  const changePlaybackRate = rate => {
    const player = video.current;
    if (!player) return;
    try {
      player.playbackRate = rate;
      setPlaybackRate(player.playbackRate);
    } catch (error) {
      if (error.name !== 'NotSupportedError') throw error;
      setPlaybackRate(player.playbackRate);
    }
  };
  const frameCallback=useRef(onFrame);
  frameCallback.current=onFrame;

  useEffect(() => {
    let raf,lastPaint=null,lastPublished=-1,lastUpdate=0;
    const tick = now => {
      const v = video.current, c = canvas.current;
      if (v && c && v.videoWidth && !v.seeking && v.readyState>=2) {
        const w = v.clientWidth, h = v.clientHeight;
        if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
        const f = frameAtTime(v.currentTime, fps, frameTimes);
        if(f!==lastPublished&&(v.paused||now-lastUpdate>=80)){
          lastPublished=f;lastUpdate=now;setFrame(f);
        }
        if(lastPaint?.frame!==f)frameCallback.current?.(f);
        const dNow=drag.current;const dragKey=dNow?`${dNow.x0},${dNow.y0},${dNow.x1},${dNow.y1}`:'';
        const dirty=!lastPaint||lastPaint.frame!==f||lastPaint.render!==renderRef.current||lastPaint.width!==w||lastPaint.height!==h||lastPaint.dragKey!==dragKey;
        if(dirty){
        lastPaint={frame:f,render:renderRef.current,width:w,height:h,dragKey};
        const ctx = c.getContext("2d");
        ctx.clearRect(0, 0, w, h);
        renderRef.current?.(ctx, f, w / v.videoWidth, h / v.videoHeight);
        const d = drag.current;
        if (d) {
          ctx.strokeStyle = "#fff"; ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
          ctx.strokeRect(d.x0, d.y0, d.x1 - d.x0, d.y1 - d.y0); ctx.setLineDash([]);
        }
        }
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [fps,frameTimes]);

  const applySeek = () => {
    const v=video.current;
    if(pendingSeek.current==null||!v?.readyState||!Number.isFinite(v.duration))return;
    const target=timeAtFrame(pendingSeek.current,fps,frameTimes);
    pendingSeek.current=null;
    v.currentTime=Math.min(target,Math.max(0,v.duration-.001));
    if(!v.seeking)setSeekFrame(null);
  };
  const seek = f => {
    const v=video.current;
    const count=frameTimes?.length||Math.round(v.duration*fps);
    pendingSeek.current=Math.max(0,count?Math.min(count-1,Math.round(f)):Math.round(f));
    setSeekFrame(pendingSeek.current);
    v.pause();
    applySeek();
  };
  useEffect(() => { if (seekTo && video.current) seek(seekTo.frame); }, [seekTo,frameTimes]);

  const step=offset=>seek((pendingSeek.current??seekFrame??frameAtTime(video.current.currentTime,fps,frameTimes))+offset);
  const toggle=()=>{
    const v=video.current;
    if(!v.paused){v.pause();return;}
    applySeek();
    v.play().catch(error=>{if(error.name!=='AbortError')setVideoState('error');});
  };
  const finishScrub=()=>{
    if(!scrubbing.current)return;
    scrubbing.current=false;
    if(seeking.current!=null)seek(seeking.current);
    seeking.current=null;
    setPreview(null);
  };

  const pos = (e) => { const r = canvas.current.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const toVideo = ([x, y]) => { const v = video.current; return [x * v.videoWidth / v.clientWidth, y * v.videoHeight / v.clientHeight]; };
  const round = (a) => a.map((n) => Math.round(n * 10) / 10);

  const down = (e) => { if(video.current.seeking||video.current.readyState<2)return; video.current.pause(); const [x, y] = pos(e); drag.current = { x0: x, y0: y, x1: x, y1: y }; canvas.current.setPointerCapture(e.pointerId); };
  const move = (e) => { if (drag.current) [drag.current.x1, drag.current.y1] = pos(e); };
  const up = () => {
    const d = drag.current; drag.current = null;
    if (!d || video.current.seeking || video.current.readyState<2 || Math.hypot(d.x1 - d.x0, d.y1 - d.y0) < 8) return;
    const [ax, ay] = toVideo([Math.min(d.x0, d.x1), Math.min(d.y0, d.y1)]);
    const [bx, by] = toVideo([Math.max(d.x0, d.x1), Math.max(d.y0, d.y1)]);
    onBox?.(round([ax, ay, bx, by]), frameAtTime(video.current.currentTime,fps,frameTimes));
  };
  const total = Math.max(1, frameTimes?.length || Math.round(dur * fps));
  const key = (e) => {
    if (e.target.tagName === "SELECT" || e.target.tagName === "INPUT" && e.target.type !== "range") return;
    if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
    if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
    if (e.key === " ") { e.preventDefault(); toggle(); }
  };

  return (
    <div className="stage" tabIndex={0} onKeyDown={key}>
      {videoState==='loading'&&<p className="muted" role="status">Preparing video… The first open may download it from HiPerGator.</p>}
      {videoState==='error'&&<p role="alert">Video could not load. Reconnect HiPerGator if needed, then <button onClick={()=>{setVideoState('loading');video.current.load()}}>Retry video</button>.</p>}
      <div className="stage-view">
        <div className="wrap">
          <video ref={video} src={src} muted playsInline preload="metadata"
                 onLoadedMetadata={(e) => {setDur(e.target.duration);changePlaybackRate(playbackRate);applySeek();}}
                 onLoadStart={()=>setVideoState('loading')}
                 onError={()=>{setSeekFrame(null);setVideoState('error');}}
                 onSeeked={()=>setSeekFrame(null)}
                 onLoadedData={() => setVideoState('ready')}
                 onEnded={() => setPlaying(false)}
                 onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} />
          <canvas ref={canvas} className={mode === "draw" ? "draw" : ""} aria-label="Video overlay"
                  onClick={e=>{
                    if(mode==='draw'||!onPoint)return;
                    const player=video.current;
                    if(!player?.videoWidth||player.seeking||player.readyState<2){
                      onPointUnavailable?.();
                      return;
                    }
                    player.pause();
                    onPoint(toVideo(pos(e)),frameAtTime(player.currentTime,fps,frameTimes));
                  }}
                  onPointerDown={mode === "draw" ? down : undefined}
                  onPointerMove={mode === "draw" ? move : undefined}
                  onPointerCancel={() => { drag.current = null; }}
                  onPointerUp={mode === "draw" ? up : undefined} />
        </div>
      </div>
      <div className="controls">
        <button onClick={() => step(-1)} aria-label="Previous frame">◀</button>
        <button onClick={() => (toggle())}>{playing ? "Pause" : "Play"}</button>
        <button onClick={() => step(1)} aria-label="Next frame">▶</button>
        <select aria-label="Playback speed" title="Playback speed" value={playbackRate}
                onChange={event=>changePlaybackRate(Number(event.target.value))}>
          {playbackRates.map(rate=><option key={rate} value={rate}>{rate}×</option>)}
        </select>
        <input type="range" min="0" max={total - 1} value={Math.min(preview??seekFrame??frame, total - 1)}
               onPointerDown={e=>{scrubbing.current=true;e.currentTarget.setPointerCapture(e.pointerId);}}
               onPointerUp={finishScrub} onLostPointerCapture={finishScrub}
               onPointerCancel={()=>{scrubbing.current=false;seeking.current=null;setPreview(null);}}
               onChange={e=>{
                 const target=Number(e.target.value);
                 if(scrubbing.current){seeking.current=target;setPreview(target);}
                 else seek(target);
               }} aria-label="Timeline" />
        <span className="time" role={seekFrame!=null?'status':undefined}>{seekFrame!=null&&preview==null?'Loading ':''}frame {preview??seekFrame??frame} · {(frameTimes?.[preview??seekFrame??frame] ?? (preview??seekFrame??frame) / fps).toFixed(2)} s</span>
      </div>
    </div>
  );
}
