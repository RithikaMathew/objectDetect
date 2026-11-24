import {useState} from 'react';
const value=v=>v==null?'—':typeof v==='number'?v.toLocaleString(undefined,{maximumFractionDigits:6}):v;
export default function MappedSites({data}){
  const [query,setQuery]=useState(''),[year,setYear]=useState('all'),[facility,setFacility]=useState('all');
  if(!data)return <p>Loading mapped study sites…</p>;
  if(data.status!=='available')return <p role="status">{data.message}</p>;
  const sites=data.sites.filter(r=>JSON.stringify(r.attributes).toLowerCase().includes(query.toLowerCase())&&(year==='all'||(r.attributes.Most_Recen?.slice(0,4)||'Unknown')===year)&&(facility==='all'||(r.attributes.Bike_Facil||'Unspecified')===facility));
  const download=geo=>{
    const body=geo?{type:'FeatureCollection',features:data.records.map(r=>({type:'Feature',geometry:r.coordinates?{type:'Point',coordinates:[r.coordinates.longitude,r.coordinates.latitude]}:null,properties:{...r.attributes,source_z:r.coordinates?.source_z,quality_flags:r.flags}}))}:data;
    const url=URL.createObjectURL(new Blob([JSON.stringify(body,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=geo?'miovision-study-sites.geojson':'miovision-study-sites.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  return <div className="mapped-sites">
    <p><strong>{data.named_sites} named study sites</strong> · {data.record_count} source records · {data.record_count-data.named_sites} unnamed record retained in downloads. These are mapped sites, not verified camera positions.</p>
    <p><strong>What does a mapped-site total cover?</strong> This GIS file contains aggregate counts and a most-recent count date, but no hourly bins, start/end times or count duration. Do not assume these are one-hour or one-day totals. Separate count workbooks can provide 15-minute intervals, where available.</p>
    <p><strong>Why do the two views have different numbers?</strong> Recording entries are archive groups separated by collection, location/view and device, plus study-only evidence rows. Several can relate to one street or site. Mapped sites are the 96 named geographic records in this separate GIS inventory. Their coverage differs and there is no verified one-to-one camera mapping. The overview cards continue to describe recording evidence, not these 96 GIS sites.</p>
    <p>Latest count dates: {Object.entries(data.count_years).map(([y,n])=>`${y}: ${n} sites`).join(' · ')}. These dates do not establish video availability or a yearly time series.</p>
    <details className="scope-notes" open><summary>How these counts relate to the video evidence</summary>
      <p><strong>Lakemont Avenue:</strong> GIS reports 251 bicycles and 179 pedestrians, dated May 1, 2019. The separate Lakemont_Pathway_655478_05-01-2019.xls workbook has 192 quarter-hours spanning May 1 00:00–May 3 00:00 (48 hours). Its eight bicycle channels sum to 238, including 125 on sidewalks; pedestrian channels sum to 179. The GIS bicycle total differs by 13 and its scope is not verified. The GIS roadway value is 126, versus 113 across the workbook bike-lane channels. Original values are retained; no missing detections are inferred from this discrepancy.</p>
      <p><strong>Pleasant Hill:</strong> GIS reports 110 bicycles and 127 pedestrians on November 12, 2019. The available Pleasant Hill Path count workbook records 56 bicycles and 67 pedestrians in 121 quarter-hours (30.25 hours, November 12 00:00–November 13 06:15). The different coverage has not been reconciled; 54 is not a verified count of missing detections.</p>
      <p><strong>Cross Seminole Trail – Aloma:</strong> GIS reports 210 bicycles on October 30, 2019. The separate workbook facility totals are 191 on Aloma Path and 19 on Aloma Sidewalk, summing to 210. Compare the path videos with 191, not the combined total. Aloma Ave. E and W are distinct mapped sites.</p>
      <p>Pine Hills N/S and Silver Star Road / Silver Star Rd. E are distinct mapped points. Similar street names alone do not verify camera correspondence. GIS values do not overwrite the recording table or its workbook counts.</p>
    </details>
    <div className="filter-bar"><label>Search mapped sites<input aria-label="Search mapped sites" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Name, street or attribute…"/></label>
      <label>Latest count year<select aria-label="Latest count year" value={year} onChange={e=>setYear(e.target.value)}><option value="all">All dates</option>{Object.keys(data.count_years).sort().map(y=><option key={y}>{y}</option>)}</select></label>
      <label>Bike facility code<select aria-label="Bike facility code" value={facility} onChange={e=>setFacility(e.target.value)}><option value="all">All codes</option>{[...new Set(data.sites.map(r=>r.attributes.Bike_Facil||'Unspecified'))].sort().map(f=><option key={f}>{f}</option>)}</select></label>
      <button className="btn" onClick={()=>download(false)}>Download all attributes (JSON)</button><button className="btn" onClick={()=>download(true)}>Download mapped sites (GeoJSON)</button>
    </div>
    <p>{sites.length} sites match. Facility codes are preserved from the source; consult street characteristics in each record. Shares below are source fractions, not percentages.</p>
    <div className="mapped-sites-table"><table><thead><tr><th>Study site / coordinates</th><th>Latest count</th><th>Road context</th><th>Bicycles / pedestrians</th><th>All source attributes</th></tr></thead><tbody>{sites.map(r=>{const a=r.attributes;return <tr key={a.ID}>
      <td><strong>{a.Name}</strong><small>Site #{a.ID} · {a.Street_Nam||'Street unspecified'}<br/>{a.Path_Name}</small>{r.coordinates&&<small>Lat {r.coordinates.latitude.toFixed(6)}<br/>Lon {r.coordinates.longitude.toFixed(6)}</small>}</td>
      <td>{a.Most_Recen||'Unknown'}</td><td>{a.Street_Cha||'Unspecified'}<small>{value(a.Lanes)} lanes · posted speed {value(a.Posted_Spe)} (unit unspecified)<br/>AADT {value(a.AADT)} · facility {a.Bike_Facil||'unspecified'}<br/>Complete sidewalks: {a.Complete_S||'unspecified'}</small></td>
      <td>{value(a.Total_Bicy)} bicycles<br/>{value(a.Total_Pede)} pedestrians<small>Bicycles on path / sidewalk: {value(a.Bicyclists)}<br/>Bicycles on roadway (with): {value(a.Bicyclis_1)}<br/>Night bicycles: {value(a.Bicyclis_3)}</small></td>
      <td><details><summary>View all {data.fields.length} fields</summary><dl>{data.fields.map(f=><div key={f.name}><dt>{f.label} <code>({f.name})</code></dt><dd>{value(a[f.name])}</dd></div>)}</dl>{r.flags.map(f=><p className="source-warning" key={f}>{f}</p>)}</details></td>
    </tr>})}</tbody></table>{!sites.length&&<p>No mapped sites match these filters.</p>}</div>
    <details className="scope-notes"><summary>Source definitions, limitations and original files</summary>
      <p>{data.crs}. All source Z values are zero. No measured road widths, camera orientation or surveyed image-to-ground landmarks are supplied. These coordinates cannot calibrate speed or TTC/PET.</p>
      <p>Zeros are preserved source values and can mean missing or not applicable, particularly for road exposure on paths and undated counts. “Total traffic” is not a video vehicle count. Facility subtotals sometimes differ from the reported bicycle total; the roadway field specifically says “with”. No values have been repaired or inferred.</p>
      <p>Overtaking crash fields have no documented observation period here. Fields marked estimated are estimates; they are not detected near misses or TTC/PET ground truth. Facility, context and BLTS codes retain their original meanings pending an authoritative codebook.</p>
      <p>Individual rider speeds are not supplied by this GIS file. Existing speed workbooks cover only 14 location groups, with saved matched-video comparisons for nine camera views. Detailed hourly workbooks and corresponding footage are not established for every mapped site. US 17/92 Fern Park and E. Colonial Dr. have no count date; their zeros are unverified. Camera-to-site links and complete count coverage remain unresolved.</p>
      <p>Source: miovision_locations_09302024 shapefile bundle. Every named record and all 32 DBF attributes are available above. The unnamed record is retained in both exports. GeoJSON uses longitude, latitude only; source Z is an attribute, not elevation.</p>
      {data.sources.map(s=><p className="source-record" key={s.path}>{s.path} · {s.bytes.toLocaleString()} bytes<br/>SHA-256: {s.sha256}</p>)}
    </details>
  </div>;
}
