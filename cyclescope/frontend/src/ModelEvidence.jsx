const pct=value=>typeof value==='number'&&Number.isFinite(value)?`${(value*100).toFixed(1)}%`:'Not recorded';
export default function ModelEvidence({evidence,track}){
 const single=evidence?.members?.length===1?evidence.members[0]:null;
 return <details className="model-evidence"><summary>Model confidence & how classification works{single&&<> · RT-DETR {pct(single.detector_mean_confidence)}{single.xclip_bicyclist!=null&&<> · X-CLIP bicyclist {pct(single.xclip_bicyclist)} / pedestrian {pct(single.xclip_pedestrian)}</>}</>}</summary>
 {evidence?.manual?<p>Manually added object. No model confidence is assigned.</p>:!evidence?.members?.length?<p>Original model scores were not retained for this object. A confidence value cannot be reconstructed from its box or your class edits.</p>:<>
 {evidence.merged&&<p>Merged ID: original member scores are shown separately.</p>}
 {evidence.members.map((m,i)=><div key={i}><strong>Original track #{m.track_id}</strong><p>RT-DETR mean detection confidence: {pct(m.detector_mean_confidence)}{m.detector_label&&<> · detector class: {m.detector_label}</>}</p>
 <p>X-CLIP bicyclist: {pct(m.xclip_bicyclist)} · pedestrian: {pct(m.xclip_pedestrian)}.{m.xclip_bicyclist==null&&m.xclip_pedestrian==null&&<> X-CLIP scores people tracks; vehicles are not passed through that classifier. Short people tracks may remain unscored.</>}</p>
 {m.final_pipeline_label&&<p>Original pipeline label: {m.final_pipeline_label}. Current review label: {track.cls}.</p>}</div>)}
 <p>These are whole-track summaries, not confidence at the paused frame or validated accuracy percentages.</p></>}
 <p>RT-DETR detects boxes and object classes in frames. ByteTrack links detections into tracks. X-CLIP compares short people-track clips with bicyclist and pedestrian text prompts.</p>
 <p>X-CLIP scores use softmax over prompt similarities, summed into the two classes. The track score is a box-height-weighted mean: Σ(height × clip score) / Σ(height). RT-DETR confidence is averaged over detected observations.</p>
 <p>Enabled detector-fusion, motion, duration and static-object rules can change the final pipeline class or whether a track is counted. Your review edits remain separate. RT-DETR and X-CLIP scores are not added or multiplied into a combined confidence. Crossing speed and TTC/PET are calculated separately from trajectories and timing.</p>
 </details>;
}
