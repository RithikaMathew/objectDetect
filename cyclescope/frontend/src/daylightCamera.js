export function cameraHour(job){const clock=job.recording_clock||job.name||'';const m=clock.match(/\d{4}-\d{2}-\d{2}[T ](\d{2}):(\d{2})/);return m?Number(m[1])+Number(m[2])/60:null;}
export function daylightRank(job){const h=cameraHour(job);return h==null?100:h>=8&&h<18?Math.abs(h-13):200+Math.abs(h-13);}
export function daylightCameras(jobs){return [...jobs].sort((a,b)=>daylightRank(a)-daylightRank(b)||(a.name||'').localeCompare(b.name||''));}
