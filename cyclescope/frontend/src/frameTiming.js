// Optional PTS timeline for interaction review. Speed editing retains legacy FPS timing.
export function frameAtTime(time, fps, times) {
  if (!times?.length) return Math.max(0, Math.floor(time * fps + 1e-3));
  let lo=0,hi=times.length;
  while(lo<hi){const mid=(lo+hi)>>1;if(times[mid]<=time+1e-7)lo=mid+1;else hi=mid;}
  return Math.max(0,lo-1);
}
export function timeAtFrame(frame,fps,times){
  const f=Math.max(0,Math.min(times?.length?times.length-1:Infinity,frame));
  if(!times?.length)return (f+.5)/fps;
  return times[f]+Math.min(.001,(times[f+1]!=null?times[f+1]-times[f]:1/fps)/2);
}
