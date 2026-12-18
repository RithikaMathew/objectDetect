import {unpackReview} from './reviewPayload';
// Fast object edits return small patches; full analyses load separately.
const parse = async (r) => {
  if (!r.ok) {
    const body = await r.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : r.statusText);
  }
  return r.json();
};
// Keep the revision the reviewer actually opened. Background polls must not advance it.
const versions = new Map(), configs = new Map();
async function readVersioned(id, response) {
  const value = await parse(response);
  const version = response.headers.get("X-CycleScope-Version");
  const config=response.headers.get("X-CycleScope-Config");
  if(config) configs.set(String(id),config);
  if (version) versions.set(String(id), version);
  return value;
}
const send = (method, url, body) => {
  const id = url.match(/^\/api\/jobs\/([^/?]+)/)?.[1];
  const headers = { "Content-Type": "application/json" };
  if(configs.has(id)) headers["X-CycleScope-Config"]=configs.get(id);
  if (versions.has(id)) headers["X-CycleScope-Version"] = versions.get(id);
  return fetch(url, { method, headers, body: JSON.stringify(body) })
    .then(response => /\/(?:speed-methods\/run|independent(?:\/.*)?|resume-result-import|cancel-remote)$/.test(url.split('?')[0]) ? parse(response) : readVersioned(id, response));
};

export const api = {
  geometry:(id,classes,{rider,signal}={})=>fetch(
    `/api/jobs/${id}/review-geometry?classes=${classes.join(',')}`+(rider==null?'':`&rider=${rider}`),
    {signal}
  ).then(parse).then(unpackReview),
  interactions:(id,focus)=>fetch(`/api/jobs/${id}/interaction-analysis${focus?"?cyclist_only=true":""}`).then(parse),
  quality: (id,session='') => fetch(`/api/jobs/${id}/quality${session?'?session_id='+encodeURIComponent(session):''}`).then(parse),
  speedContact: (id,tid,body) => send('PUT',`/api/jobs/${id}/tracks/${tid}/speed-contact?compact=true`,body),
  speedPreviews: (id,signal) => fetch(`/api/jobs/${id}/speed-previews`,{signal,cache:'no-store'}).then(parse),
  speedMethods: (id,tid,recordOpen=false,pairId='',signal) => {
    const path=`/api/jobs/${id}/tracks/${tid}/speed-methods`;
    return recordOpen?send('POST',path+'/open',{}):fetch(path+(pairId?'?pair_id='+encodeURIComponent(pairId):''),{signal}).then(parse);
  },
  setSpeedQueueDecision: (id,tid,body) => send('PUT',`/api/jobs/${id}/tracks/${tid}/speed-queue-decision`,body),
  runSpeedMethods: (id,tid,pairId='') => send('POST',`/api/jobs/${id}/tracks/${tid}/speed-methods/run`+(pairId?'?pair_id='+encodeURIComponent(pairId):''),{}),
  completeReview: (id,complete,resolveInvalidMarks=false) => send('PUT',`/api/jobs/${id}/review-completion?compact=true`,{complete,resolve_invalid_marks:resolveInvalidMarks}),
  cameraSetup:id=>fetch(`/api/jobs/${id}/camera-setup`).then(r=>readVersioned(id,r)),
  saveCameraRegions:(id,regions)=>send("PUT",`/api/jobs/${id}/camera-regions`,{regions}),
  timingSetup: id => fetch(`/api/jobs/${id}/timing-setup`).then(parse),
  saveTimingSetup: (id,body,setupOnly=false) => send('PUT',`/api/jobs/${id}/timing-setup${setupOnly?'?setup_only=true':''}`,body),
  follow: (id,tid,seconds=10,clear=false) => send('POST',`/api/jobs/${id}/tracks/${tid}/follow`,{seconds,clear}),
  independentList: id => fetch(`/api/jobs/${id}/independent`).then(parse),
  independentStart: (id,body) => send('POST',`/api/jobs/${id}/independent`,body),
  independentGet: (id,sid) => fetch(`/api/jobs/${id}/independent/${sid}`).then(parse),
  independentSave: (id,sid,frame,body) => send('PUT',`/api/jobs/${id}/independent/${sid}/frames/${frame}`,body),
  hipergatorStatus: () => fetch("/api/hipergator/status").then(parse),
  cancelRemote: (id) => send("POST", `/api/jobs/${id}/cancel-remote`),
  config: () => fetch("/api/config").then(parse),
  setSpeed: (id, tid, body) => send("PUT", `/api/jobs/${id}/tracks/${tid}/speed`, body),
  dashboard: () => fetch('/api/dashboard').then(parse),
  remove: (id) => send('DELETE', `/api/jobs/${id}`),
  resumeResultImport:id=>send('POST',`/api/jobs/${id}/resume-result-import`),
  reprocess: (id) => send('POST', `/api/jobs/${id}/reprocess`),
  list: () => fetch("/api/jobs").then(parse),
  get: (id,rider) => fetch(`/api/jobs/${id}?compact=true${rider==null?"":`&rider=${rider}`}`, {cache:"no-store",signal:AbortSignal.timeout(45000)}).then(response=>readVersioned(id,response)).then(unpackReview),
  upload: (file, sessionStart, clip = {}) => {
    const f = new FormData();
    f.append("file", file);
    f.append("research_raw_capture", Boolean(clip.rawCapture));
    f.append("processing_target", clip.target || "hipergator");
    if (clip.start != null) f.append("clip_start_s", clip.start);
    if (clip.end != null) f.append("clip_end_s", clip.end);
    if (sessionStart) f.append("session_start", sessionStart);
    return fetch("/api/jobs", { method: "POST", body: f }).then(parse);
  },
  videoUrl: (id) => `/api/jobs/${id}/video`,
  exportUrl: (id, fmt) => `/api/jobs/${id}/export/${fmt}`,
  setRegions: (id, regions) => send("PUT", `/api/jobs/${id}/regions`, {regions}),
  setCalibration: (id, body) => send("PUT", `/api/jobs/${id}/calibration`, body),
  addTrack: (id, body) => send("POST", `/api/jobs/${id}/tracks`, body),
  addKeyframe: (id, tid, body) => send("POST", `/api/jobs/${id}/tracks/${tid}/keyframes`, body),
  mergeTrack: (id,tid,target_id)=>send('POST',`/api/jobs/${id}/tracks/${tid}/merge?compact=true`,{target_id}),
  undoMerge: (id,merge)=>send('POST',`/api/jobs/${id}/merges/${merge}/undo?compact=true`,{}),
  timings: id=>fetch(`/api/jobs/${id}/timing-measurements`).then(parse),
  linkTiming: (id,tid,measurement_id)=>send('PUT',`/api/jobs/${id}/tracks/${tid}/timing-measurement`,{measurement_id}),
  mergeSelected: (id,body)=>send('POST',`/api/jobs/${id}/merge-selected?compact=true`,body),
  assistedPath:(id,tid,clear=false)=>send('POST',`/api/jobs/${id}/tracks/${tid}/assisted-path`,{clear}),
  displayGaps: (id,tid,max_gap_s=2,clear=false)=>send('POST',`/api/jobs/${id}/tracks/${tid}/display-gaps`,{max_gap_s,clear}),
  bulkTracks: (id, body) => send("POST", `/api/jobs/${id}/tracks/bulk`, body),
  patchTrack: (id, tid, body) => send("PATCH", `/api/jobs/${id}/tracks/${tid}?compact=true`, body),
  reviewMoment:(id,key,frame)=>send('PUT',`/api/jobs/${id}/interaction-moments/${encodeURIComponent(key)}`,{frame}),
  flagEncounter: (id,body)=>send('POST',`/api/jobs/${id}/possible-near-misses`,body),
  setInteractionSettings: (id, body) => send("PUT", `/api/jobs/${id}/interaction-settings`, body),
  bulkEvents: (id, event_keys, status) => send("PUT", `/api/jobs/${id}/events/bulk`, {event_keys,status}),
  setEvent: (id, key, status) => send("PUT", `/api/jobs/${id}/events/${encodeURIComponent(key)}`, { status }),
};
