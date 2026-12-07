// Apply compact edits while retaining untouched trajectory-array references.
export function applyJobEdit(job,result){
 if(!result?.compact_edit)return result;
 if(result.id!==job.id)return job;
 const version=result.edit_version||0,older=version<(job.edit_version||0);
 const patches=result.track_patches||(result.track_patch?[result.track_patch]:[]);
 const previous=id=>job._track_edit_versions?.[id]??(job._track_edit_versions?0:job.edit_version||0);
 const accepted=new Map(patches.filter(p=>version>=previous(p.id)).map(p=>[p.id,p]));
 const analysis={...job.analysis,...(older?{}:result.analysis_patch)};
 for(const [field,patch] of Object.entries(result.analysis_map_patch||{})){
  const values={...analysis[field]};
  for(const [id,value] of Object.entries(patch))if(version>=previous(id)){if(value==null)delete values[id];else values[id]=value;}
  analysis[field]=values;
 }
 const versions={...job._track_edit_versions};for(const p of patches)versions[p.id]=Math.max(previous(p.id),version);
 const history=new Map((job.track_merge_history||[]).map(r=>[r.id,r]));
 for(const r of result.merge_history_patch||[])if(accepted.has(r.source_id)&&accepted.has(r.target_id))history.set(r.id,{...history.get(r.id),...r});
 return {...job,review_revision:older?job.review_revision:result.review_revision,edit_version:Math.max(job.edit_version||0,version),review_completion:older?job.review_completion:result.review_completion,analysis,
  invalid_mark_review_pending:older?job.invalid_mark_review_pending:(result.invalid_mark_review_pending??job.invalid_mark_review_pending),
  ...(result.merge_history_patch?{track_merge_history:[...history.values()].sort((a,b)=>String(a.saved).localeCompare(String(b.saved)))}:{}),
  _track_edit_versions:versions,
  tracks:job.tracks.map(t=>{const p=accepted.get(t.id);return p?(p.replace?p.changes:{...t,...p.changes}):t;})};
}
