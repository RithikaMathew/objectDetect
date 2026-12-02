// Restore UI rows without rounding, resampling, or modifying saved observations.
export function unpackRows(value){
 if(!value?._columns)return value;
 return value._rows.map(row=>Object.fromEntries(value._columns.map((key,i)=>[key,row[i]])));
}
export function unpackReview(job){
 if(job?.review_payload_version!==1)return job;
 const path=p=>p?{...p,points:unpackRows(p.points)}:p;
 return {...job,tracks:job.tracks.map(t=>({...t,...(t.observations?{observations:unpackRows(t.observations)}:{}),...(t.assisted_path?{assisted_path:path(t.assisted_path)}:{})})),analysis:{...job.analysis,assisted_paths:Object.fromEntries(Object.entries(job.analysis.assisted_paths||{}).map(([id,p])=>[id,path(p)]))}};
}
