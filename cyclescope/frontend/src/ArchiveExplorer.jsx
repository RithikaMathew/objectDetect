import {useEffect,useMemo,useRef,useState} from 'react';

const number=(value,digits=0)=>value==null?'—':Number(value).toLocaleString(undefined,{maximumFractionDigits:digits});
const TIMING_GROUP={1:'Winter Park',3:'University',10:'Colonial',11:'Lee',14:'Edgewater',18:'Columbia',19:'Carroll',20:'Baxter',22:'Rinehart/CST',23:'West Orange/Park',24:'Daniels',25:'Aloma',26:'Pleasant Hill',64:'Silver Star'};
const facilityLabel=value=>value.replaceAll('_',' ').replace(/\b\w/g,letter=>letter.toUpperCase());
const gisFacilityLabel=code=>code==='N'?'None':code;
const hasSpeed=row=>row.references?.some(ref=>ref.mean_mph!=null)||row.speeds?.some(speed=>speed.automatic_mean_mph!=null||speed.manual_mean_mph!=null);

function download(data,name){
 const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
 const link=document.createElement('a');
 link.href=url;
 link.download=name;
 link.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
}

function downloadSites(inventory){
 const features=(inventory.records||inventory.sites).map(({attributes,coordinates,flags})=>({
  type:'Feature',
  geometry:coordinates?{type:'Point',coordinates:[coordinates.longitude,coordinates.latitude]}:null,
  properties:{...attributes,source_z:coordinates?.source_z,quality_flags:flags}
 }));
 download({type:'FeatureCollection',features},'miovision-study-sites.geojson');
}

function overviewRows(data){
 const sites=data?.mapped_sites?.sites||[];
 const bySite=new Map(sites.map(site=>[site.attributes.ID,site]));
 const links=new Map((data?.coverage_audit?.crosswalk?.entries||[]).map(entry=>[entry.entry_id,entry]));
 const visibleGroups=new Set((data?.timing_evidence?.sites||[]).filter(site=>site.visibility==='visible').map(site=>site.site));
 const linkedSites=new Set();
 const rows=(data?.rows||[]).map(row=>{
  const link=links.get(row.id);
  const mapped=(link?.gis_candidates||[]).map(candidate=>bySite.get(candidate.id)).filter(Boolean);
  mapped.forEach(site=>linkedSites.add(site.attributes.ID));
  return {...row,mapped,link,linesSeen:mapped.some(site=>visibleGroups.has(TIMING_GROUP[site.attributes.ID]))};
 });
 for(const site of sites){
  const a=site.attributes;
  if(!linkedSites.has(a.ID))rows.push({
   id:'gis-'+a.ID,location:a.Name,collection:'GIS site only',years:[],
   mapped:[site],gisOnly:true,linesSeen:visibleGroups.has(TIMING_GROUP[a.ID])
  });
 }
 return rows.sort((a,b)=>a.location.localeCompare(b.location));
}

export default function ArchiveExplorer({data,error}){
 const [query,setQuery]=useState(''),[year,setYear]=useState('all'),[facility,setFacility]=useState('all');
 const [countsOnly,setCountsOnly]=useState(false),[linesOnly,setLinesOnly]=useState(false),[speedOnly,setSpeedOnly]=useState(false);
 const [page,setPage]=useState(0),[detail,setDetail]=useState(null);
 const rows=useMemo(()=>overviewRows(data),[data]);
 const recordings=data?.rows||[];
 const labelsFor=row=>[...Object.keys(row.facilities||{}),...(row.references||[]).flatMap(ref=>ref.facilities||[])];
 const facilityOptions=[...new Map(rows.flatMap(labelsFor).map(value=>[value.toLowerCase(),value])).values()].sort();
 const years=[...new Set(recordings.flatMap(row=>row.years||[]))].sort();
 const filtered=rows.filter(row=>{
  const names=[row.location,row.device,...(row.study_sites||[]),...row.mapped.flatMap(({attributes:a})=>[a.Name,a.Street_Nam,a.Path_Name])];
  return names.join(' ').toLowerCase().includes(query.trim().toLowerCase())
   &&(year==='all'||(year==='unknown'?!row.years.length:row.years.includes(year)))
   &&(facility==='all'||labelsFor(row).some(value=>value.toLowerCase()===facility.toLowerCase()))
   &&(!countsOnly||row.bicycles!=null)
   &&(!linesOnly||row.yellow_lines_saved||row.linesSeen)
   &&(!speedOnly||hasSpeed(row));
 });
 const pages=Math.max(1,Math.ceil(filtered.length/12)),current=Math.min(page,pages-1),shown=filtered.slice(current*12,current*12+12);
 useEffect(()=>setPage(0),[query,year,facility,countsOnly,linesOnly,speedOnly]);
 const clearFilters=()=>{setQuery('');setYear('all');setFacility('all');setCountsOnly(false);setLinesOnly(false);setSpeedOnly(false);};
 return <>
  <div className="evidence-overview-stats" aria-label="Archive summary">
   <div><span>GIS study sites</span><strong>{data?.mapped_sites?.named_sites??'—'}</strong></div>
   <div><span>Archive videos</span><strong>{data?number(recordings.reduce((n,r)=>n+(r.videos||0),0)):'—'}</strong></div>
   <div><span>Hours of footage</span><strong>{data?number(recordings.reduce((n,r)=>n+(r.hours||0),0)):'—'}</strong></div>
  </div>
  <section className="archive-section evidence-explorer" aria-labelledby="archive-explorer-title">
   <div className="section-heading">
    <h2 id="archive-explorer-title">Recordings and speed references</h2>
    <details className="evidence-downloads"><summary>Sources and downloads</summary>
     <p>GIS source: <code>miovision_locations_09302024</code>, the supplied shapefile bundle.</p>
     <div className="btns">
      <button className="btn" onClick={()=>downloadSites(data.mapped_sites)} disabled={!data?.mapped_sites?.sites?.length}>Download GIS points (GeoJSON)</button>
      <button className="btn" onClick={()=>download(data,'cyclescope-study-evidence.json')} disabled={!data}>Download study data (JSON)</button>
     </div>
    </details>
   </div>
   <div className="evidence-search unified-filters">
    <label className="evidence-search-main">Search<input aria-label="Search study evidence" placeholder="Location, GIS site, or device" value={query} onChange={e=>setQuery(e.target.value)}/></label>
    <label>Year<select aria-label="Recording year" value={year} onChange={e=>setYear(e.target.value)}><option value="all">All years</option>{years.map(y=><option key={y}>{y}</option>)}<option value="unknown">Unknown</option></select></label>
    <label>Facility<select aria-label="Facility" value={facility} onChange={e=>setFacility(e.target.value)}><option value="all">All facilities</option>{facilityOptions.map(value=><option key={value} value={value}>{facilityLabel(value)}</option>)}</select></label>
    <label className="evidence-checkbox"><input type="checkbox" checked={countsOnly} onChange={e=>setCountsOnly(e.target.checked)}/> With workbook counts</label>
    <label className="evidence-checkbox"><input type="checkbox" checked={linesOnly} onChange={e=>setLinesOnly(e.target.checked)}/> With yellow lines</label>
    <label className="evidence-checkbox"><input type="checkbox" checked={speedOnly} onChange={e=>setSpeedOnly(e.target.checked)}/> With speed data</label>
   </div>
   <p className="evidence-context">GIS points locate study sites. GIS and workbook counts come from separate records and can cover different dates, hours, or facilities.</p>
   {!data?<p className="evidence-empty" role="status">{error?'Study data could not be loaded. Refresh to try again.':'Loading study data…'}</p>:!filtered.length?<div className="evidence-empty"><h3>No locations match</h3><button className="btn" onClick={clearFilters}>Clear filters</button></div>:
    <div className="evidence-list-wrap"><table className="evidence-browse-table evidence-unified">
     <thead><tr><th scope="col">Location / recording</th><th scope="col">GIS site · latitude, longitude</th><th scope="col">Recording years</th><th scope="col">Videos / hours</th><th scope="col">Workbook cyclists</th><th scope="col">Facility</th><th scope="col">Yellow lines</th><th scope="col">Excel speed · mph</th><th scope="col"><span className="sr-only">Details</span></th></tr></thead>
     <tbody>{shown.map(item=><tr key={item.id}>
      <td><strong>{item.location}</strong><small>{item.device||item.collection}</small></td>
      <td className="evidence-gis-cell">{item.mapped.length?item.mapped.map(({attributes:a,coordinates})=><div key={a.ID}>
       <strong>{a.Name}</strong><small>{item.gisOnly?'GIS site':'Possible match'} #{a.ID}</small>
       {coordinates&&<small className="evidence-coordinates">Lat {coordinates.latitude.toFixed(6)} · Lon {coordinates.longitude.toFixed(6)}</small>}
       {a.Most_Recen&&a.Total_Bicy!=null&&<small>GIS count {number(a.Total_Bicy)} · {a.Most_Recen}</small>}
      </div>):'—'}</td>
      <td>{item.years.join(', ')||'—'}</td>
      <td>{item.videos==null?'—':<>{number(item.videos)}<small>{number(item.hours,1)} hours</small></>}</td>
      <td>{number(item.bicycles)}</td>
      <td>{[...new Set(labelsFor(item).map(facilityLabel))].join(', ')||[...new Set(item.mapped.map(site=>gisFacilityLabel(site.attributes.Bike_Facil)).filter(Boolean))].join(', ')||'—'}</td>
      <td>{item.yellow_lines_saved?'Timing lines saved for this camera':item.linesSeen?'Seen in study footage': '—'}</td>
      <td>{item.references?.some(ref=>ref.mean_mph!=null)?item.references.map(ref=><span className="evidence-speed-value" key={ref.location}>{number(ref.mean_mph,1)}<small>{ref.facilities?.map(facilityLabel).join(', ')||ref.location} · n={ref.sample}</small></span>):'—'}
       {item.speeds?.length>0&&<small>Earlier clip speeds in Details</small>}
      </td>
      <td><button className="evidence-open" aria-label={item.gisOnly?'View GIS site '+item.location:'View recording '+item.location+' '+(item.device||'')} onClick={()=>setDetail({item})}>Details <span aria-hidden="true">→</span></button></td>
     </tr>)}</tbody>
    </table></div>}
   {data&&filtered.length>0&&<div className="evidence-pagination"><span aria-live="polite">{current*12+1}–{Math.min((current+1)*12,filtered.length)} of {filtered.length} rows</span><div><button className="btn" disabled={current===0} onClick={()=>setPage(current-1)}>Previous</button><button className="btn" disabled={current>=pages-1} onClick={()=>setPage(current+1)}>Next</button></div></div>}
  </section>
  {detail&&<EvidenceDialog detail={detail} data={data} onClose={()=>setDetail(null)} onSelect={setDetail}/>}
 </>;
}

function EvidenceDialog({detail,data,onClose,onSelect}){
 const ref=useRef(null);
 useEffect(()=>{const dialog=ref.current,previous=document.activeElement;dialog.showModal();return()=>{dialog.close();if(previous?.isConnected)previous.focus();};},[]);
 useEffect(()=>{ref.current?.scrollTo(0,0);},[detail]);
 const {item,reference}=detail;
 return <dialog className="evidence-dialog" ref={ref} aria-labelledby="evidence-detail-title" onCancel={e=>{e.preventDefault();onClose();}}>
  <div className="evidence-dialog-heading"><h2 id="evidence-detail-title">{reference?reference.location+' · speed comparison':item.location}</h2><button className="evidence-close" autoFocus aria-label="Close details" onClick={onClose}>×</button></div>
  <div className="evidence-dialog-body">
   {reference?<><button className="link" onClick={()=>onSelect({item})}>← Recording details</button><SpeedDetails row={{ref:reference}}/></>:<>
    {item.mapped.map(site=><details className="evidence-source-details" key={site.attributes.ID} open={item.gisOnly||undefined}>
     <summary>{site.attributes.Name} · GIS attributes</summary>
     {item.link?.note&&<p>{item.link.note}</p>}
     <dl>{(data.mapped_sites.fields||[]).filter(field=>!['Name','ID'].includes(field.name)).map(field=><div key={field.name}><dt>{field.label}</dt><dd>{(field.name==='Bike_Facil'?gisFacilityLabel(site.attributes[field.name]):site.attributes[field.name])??'—'}</dd></div>)}</dl>
     {site.flags?.map(flag=><p className="evidence-small-note" key={flag}>{flag}</p>)}
    </details>)}
    {item.study_sites?.length>0&&<p><strong>Workbook labels</strong> · {item.study_sites.join(', ')}</p>}
    {item.dates?.length>0&&<details className="evidence-source-details"><summary>Listed recording dates</summary><p>{item.dates.join(', ')}</p></details>}
    {item.references?.map(ref=><button className="evidence-related" key={ref.location} onClick={()=>onSelect({item,reference:ref})}><span>Current video speeds · {ref.location}</span><span aria-hidden="true">→</span></button>)}
    {item.speeds?.length>0&&<section><h3>Earlier selected-clip speeds</h3>
     {item.speeds.map(speed=><p key={speed.camera}><strong>{speed.camera}</strong> · {speed.clips} clips, {number(speed.minutes,1)} minutes<br/>
      Automatic estimate: {number(speed.automatic_mean_mph,1)} mph · n={speed.automatic_speed_sample}<br/>
      Manual measurement: {number(speed.manual_mean_mph,1)} mph · n={speed.manual_speed_sample}</p>)}
     <p className="evidence-small-note">Source: <code>manual/analysis/same_video_comparison.csv</code>. These are fixed results from earlier clips.</p>
    </section>}
    {item.notes?.length>0&&<details className="evidence-source-details"><summary>Recording source notes</summary>{item.notes.map((note,i)=><p key={i}>{note}</p>)}</details>}
   </>}
  </div>
 </dialog>;
}

function SpeedDetails({row}){
 const {ref}=row;
 const [current,setCurrent]=useState(null),[failure,setFailure]=useState(''),[jobId,setJobId]=useState(''),[refresh,setRefresh]=useState(0);
 useEffect(()=>{let stopped=false;setCurrent(null);setFailure('');fetch(`/api/current-speed-comparison?location=${encodeURIComponent(ref.location)}`).then(r=>{if(!r.ok)throw Error('Current speeds could not be loaded');return r.json();}).then(value=>{if(!stopped){setCurrent(value);setJobId(old=>value.jobs.some(j=>j.id===old)?old:value.jobs[0]?.id||'');}}).catch(e=>{if(!stopped)setFailure(e.message);});return()=>{stopped=true;};},[ref.location,refresh]);
 const selected=current?.jobs.find(j=>j.id===jobId);

 return <><p className="evidence-small-note">Excel is the study reference. Current results below use your saved video edits. Different riders and recording periods are not an accuracy test.</p>
 <div className="evidence-reference-value"><strong>{number(ref.mean_mph,2)} <small>mph</small></strong><span>Excel reference mean · {ref.sample} observations</span></div>
 <section><h3>Current video results</h3><button className="link" onClick={()=>setRefresh(v=>v+1)}>Refresh current speeds</button>{!current&&!failure&&<p role="status">Loading current saved speeds…</p>}{failure&&<p role="alert">{failure}</p>}{current&&!current.jobs.length&&<p>No processed video is linked to this location.</p>}{!!current?.jobs.length&&<><label>Video<select aria-label="Current speed comparison video" value={jobId} onChange={e=>setJobId(e.target.value)}>{current.jobs.map(j=><option key={j.id} value={j.id}>{j.name}</option>)}</select></label>{selected&&<><div className="evidence-reference-value"><strong>{number(selected.mean_mph,2)} <small>mph</small></strong><span>Current mean · {selected.speed_sample} cyclist tracks with speeds</span></div><p>{selected.active_cyclist_tracks} active cyclist tracks · {selected.without_speed} without a crossing speed.</p><p className="evidence-small-note">{selected.sources.reviewed_gate_contacts||0} use your two crossing marks; {selected.sources.reviewed_override||0} use your entered speeds; {(selected.sources.automatic_gate||0)+(selected.sources.automatic_gate_coarse||0)} use automatic line crossings{selected.sources.automatic_gate_coarse?` (${selected.sources.automatic_gate_coarse} coarse estimates)`:''}. Reviewing an object alone does not measure its speed.</p>{selected.without_speed>0&&<p className="evidence-small-note">Missing speeds: {Object.entries(selected.missing_reasons).map(([reason,n])=>`${n} ${reason.replaceAll('_',' ')}`).join(' · ')}.</p>}<a className="btn" href={`#/job/${selected.id}`}>Open this video</a></>}</>}
 <p className="evidence-small-note">Sample size counts cyclists with speeds, not video hours. Videos are kept separate to avoid counting overlapping uploads twice.</p></section>
</>;
}
