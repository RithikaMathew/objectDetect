export default function CountComparison({data,compact=false}){
 if(!data)return null;
 const text=`Excel (full hour): ${data.expected_cyclists??'unavailable'} · Current cyclist tracks: ${data.current_cyclist_tracks} · Reviewed: ${data.reviewed_cyclist_tracks}${data.difference!=null?` · Difference: ${data.difference>0?'+':''}${data.difference}`:''}`;
 return compact?<small className="muted" title={`${data.reason} ${data.note}`}>{text}</small>:<section className="hint" aria-label="Cyclist count comparison"><strong>{text}</strong>{data.interval_start&&<p>Reference hour: {data.interval_start.replace('T',' ')} · 60 minutes</p>}<p>{data.reason}</p><small>{data.note}</small>{data.workbook_sources?.length>0&&<details><summary>Excel source</summary>{data.workbook_sources.map(p=><p key={p}>{p}</p>)}</details>}</section>;
}
