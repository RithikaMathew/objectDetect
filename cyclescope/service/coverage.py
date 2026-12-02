"""Explicit candidate crosswalk and source-scoped workbook extraction; never a physical-match claim."""
from collections import defaultdict, Counter
import csv
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
NS='urn:schemas-microsoft-com:office:spreadsheet'
ALIASES='data/site_crosswalk/recording_gis_candidates.json'
WORKBOOK='Bike Lane Study Counts/Lakemont_Pathway_655478_05-01-2019.xls'
STUDY_SITES={
 96:['Lakemont Pathway'],1:['Winter Park Road'],2:['Alafaya East','Alafaya West'],3:['University North','University South'],
 4:['Livingston'],5:['Summerlin'],6:['S Orange NB','S Orange SB'],7:['Glenridge'],8:['Kaley'],
 9:['Curry Ford North','Curry Ford South'],10:['Colonial North','Colonial South'],11:['Lee Road N','Lee Road South'],
 12:['Par Street'],13:['Clay Ave'],14:['Edgewater'],15:['N Orange'],16:['Pine Hills BL','Pine Hills BL E'],
 17:['Pine Hills NBL','Pine Hils NBL E'],18:['Columbia Ave'],19:['Carroll NBL'],20:['Baxter'],
 22:['Rinehart Path','Rinehart Sidewalk'],23:['West Orange Path','West Orange Sidewalk'],
 24:['Daniels Path','Daniels Sidewalk'],25:['Aloma Path','Aloma Sidewalk'],26:['Pleasant Hill Path']}


def cells(row):
    out=[]
    for c in row.findall(f'{{{NS}}}Cell'):
        at=int(c.get(f'{{{NS}}}Index',len(out)+1))-1
        out.extend(['']*max(0,at-len(out)))
        d=c.find(f'{{{NS}}}Data');out.append(''.join(d.itertext()).strip() if d is not None else '')
    return out


def intervals(path,sheet_name):
    sheet=next(s for s in ET.parse(path).getroot().findall(f'{{{NS}}}Worksheet') if s.get(f'{{{NS}}}Name')==sheet_name)
    rows=[cells(r) for r in sheet.findall(f'{{{NS}}}Table/{{{NS}}}Row')]
    date=datetime.strptime(next(r[1] for r in rows if r and r[0]=='Start Date'),'%m/%d/%Y')
    direction=next(r for r in rows if r and r[0]=='Direction')
    channel=next(r for r in rows if r and r[0]=='Channel')
    n=next((i for i,v in enumerate(channel[1:]) if not v),len(channel)-1)
    if n<1 or len(channel)<n+1:raise ValueError('Missing declared count channels')
    out=[];previous=None;day=0
    for number,row in enumerate(rows,1):
        if not row:continue
        try:t=datetime.strptime(row[0],'%I:%M %p')
        except ValueError:continue
        minute=t.hour*60+t.minute
        if previous is not None and minute<previous:day+=1
        start=date+timedelta(days=day,minutes=minute)
        if len(row)<n+1:raise ValueError(f'Count channels missing at row {number}')
        count=[int(v or 0) for v in row[1:n+1]]
        if min(count)<0:raise ValueError('Negative count')
        out.append(dict(start=start.isoformat(),end=(start+timedelta(minutes=15)).isoformat(),
            workbook_row=number,counts=count,total=sum(count)))
        previous=minute
    return dict(channels=[dict(index=i+1,label=channel[i+1],direction=direction[i+1]) for i in range(n)],intervals=out)


def crosswalk(rows,inventory,sessions,root=ROOT):
    config=json.loads((Path(root)/ALIASES).read_text());aliases=config['aliases'];sites={r['attributes']['ID']:r['attributes'] for r in inventory['sites']}
    recorded=defaultdict(set)
    for s in sessions:recorded[s['collection'],s['location'],s['device']].add(s['date'])
    entries=[]
    for row in rows:
        ids=aliases.get(row['location'],[])
        if any(i not in sites for i in ids):raise ValueError('Unknown curated GIS ID')
        dates=sorted(recorded[row['collection'],row['location'],row['device']])
        note=config.get('caveats',{}).get(row['location'],'Explicit street/facility-name candidate only; exact camera position, viewpoint and channels require verification.')
        weak=any(t in note.lower() for t in ('corridor','weak name','proposed','segment not established'))
        status='unmatched' if not ids else 'ambiguous_candidates' if len(ids)>1 else 'weak_corridor_candidate' if weak else 'single_name_candidate'
        entries.append(dict(entry_id=row['id'],location=row['location'],collection=row['collection'],device=row['device'],
            videos=row['videos'],hours=row['hours'],years=row['years'],study_sites=row['study_sites'],
            listed_session_start_dates=dates,association_status=status,verified_physical_match=False,note=note,
            gis_candidates=[dict(id=i,name=sites[i]['Name'],latest_count_date=sites[i]['Most_Recen'],
                count_date_in_saved_session_starts=sites[i]['Most_Recen'] in dates)for i in ids]))
    site_rows=[]
    for gid,a in sites.items():
        links=[r for r in entries if any(c['id']==gid for c in r['gis_candidates'])]
        archived=[r for r in links if r['videos']]
        singles=[r for r in archived if r['association_status']=='single_name_candidate']
        status='single_candidate_archive_group' if singles else 'ambiguous_or_weak_archive_only' if archived else 'reference_only' if links else 'no_saved_candidate'
        site_rows.append(dict(gis_id=gid,name=a['Name'],latest_count_date=a['Most_Recen'],status=status,
            candidate_entry_ids=[r['entry_id']for r in links],candidate_video_entry_ids=[r['entry_id']for r in archived],
            recorded_years=sorted({y for r in archived for y in r['years']}),
            latest_count_date_listed=any(c['count_date_in_saved_session_starts']for r in archived for c in r['gis_candidates'] if c['id']==gid),
            verified_physical_match=False))
    return dict(entries=entries,sites=site_rows,summary=dict(entries=len(entries),named_gis_sites=len(sites),
        entry_statuses=dict(Counter(r['association_status']for r in entries)),site_statuses=dict(Counter(r['status']for r in site_rows)),
        verified_physical_matches=0,archive_entries=sum(bool(r['videos'])for r in entries),
        study_or_reference_only_entries=sum(not bool(r['videos'])for r in entries)),
        method='Explicit curated aliases, never fuzzy automatic merging. Single candidate means one proposed mapped site, not a verified camera match. Multiple alternatives do not establish coverage of each site. No-candidate means missing linkage in saved evidence, not proof no video exists.',alias_source=ALIASES)


def lakemont(root=ROOT):
    root=Path(root);bikes=intervals(root/WORKBOOK,'Bicycles');people=intervals(root/WORKBOOK,'Pedestrians')
    expected=[(datetime(2019,5,1)+timedelta(minutes=15*i)).isoformat() for i in range(192)]
    for sheet in (bikes,people):
        if [r['start']for r in sheet['intervals']]!=expected:raise ValueError('Lakemont intervals missing, duplicated or outside expected 48h')
    listing=(root/'data/all_videos.txt').read_text()
    paths=set(re.findall(r'MioVision Data/[^\r\n]+\.mp4',listing))
    sources=list(csv.DictReader((root/'reports/cluster_returns/20261024/recording_lengths/per_source.csv').open()))
    sources=[r for r in sources if r['site']=='Lakemont Pathway'];hours=[]
    for i in range(48):
        start=datetime(2019,5,1)+timedelta(hours=i);bs=bikes['intervals'][i*4:i*4+4];ps=people['intervals'][i*4:i*4+4]
        bc=[sum(r['counts'][j]for r in bs)for j in range(8)];pc=[sum(r['counts'][j]for r in ps)for j in range(8)]
        matches=[r for r in sources if r['clock']==start.strftime('%Y-%m-%d %H:%M:%S')]
        listed=[r for r in matches if r['archive_path'] in paths]
        hours.append(dict(start=start.isoformat(),end=(start+timedelta(hours=1)).isoformat(),bicycles=sum(bc),pedestrians=sum(pc),
            bicycle_southbound=sum(bc[:4]),bicycle_northbound=sum(bc[4:]),bicycle_lane=sum(bc[j]for j in (0,1,4,5)),
            bicycle_sidewalk=sum(bc[j]for j in (2,3,6,7)),bicycle_lane_with=bc[1]+bc[4],bicycle_lane_facing=bc[0]+bc[5],
            bicycle_channels=bc,pedestrian_channels=pc,workbook_rows_bicycles=[r['workbook_row']for r in bs],workbook_rows_pedestrians=[r['workbook_row']for r in ps],
            listing_status='listed_path_verified_nominal_hour' if len(listed)==1 else 'missing_or_ambiguous_saved_listing',
            listed_paths=[r['archive_path']for r in listed],camera_match='uncertain_saved_mapping_score_0.50',
            clock_alignment='filename_inferred_not_verified',individual_probe='not_probed_in_saved_report',
            legacy_extraction_exists=[r['exists'] for r in matches]))
    sheets=ET.parse(root/WORKBOOK).getroot().findall(f'{{{NS}}}Worksheet')
    duplicate=next(s for s in sheets if s.get(f'{{{NS}}}Name')=='Bicycles (2)')
    def timed_rows(sheet):
        result=[]
        for row in sheet.findall(f'{{{NS}}}Table/{{{NS}}}Row'):
            rr=cells(row)
            if not rr:continue
            try:datetime.strptime(rr[0],'%I:%M %p')
            except ValueError:continue
            result.append((rr[0],tuple(int(v or 0)for v in rr[1:9])))
        return Counter(result)
    original=next(s for s in sheets if s.get(f'{{{NS}}}Name')=='Bicycles')
    cached_totals=cells(original.findall(f'{{{NS}}}Table/{{{NS}}}Row')[-1])[1:9]
    channel_totals=[sum(r['counts'][i]for r in bikes['intervals'])for i in range(8)]
    return dict(duplicate_sheet_same_timed_count_rows=timed_rows(original)==timed_rows(duplicate),
        original_channel_cached_totals_match=[int(v)for v in cached_totals]==channel_totals,
        hours=hours,bicycle_intervals=bikes,pedestrian_intervals=people,
        totals={key:sum(r[key]for r in hours)for key in ('bicycles','pedestrians','bicycle_southbound','bicycle_northbound','bicycle_lane','bicycle_sidewalk','bicycle_lane_with','bicycle_lane_facing')},
        gis_totals=dict(bicycles=251,pedestrians=179,sidewalk_bicycles=125,roadway_with_source_field=126),
        workbook=WORKBOOK,video_hours_listed=sum(r['listing_status']=='listed_path_verified_nominal_hour'for r in hours),
        physical_camera_match_verified=False,source_end_date_in_gis='not_supplied',
        conclusion='All 192 original intervals present; totals and duplicate bicycle sheet agree at 238. GIS sidewalk125 agrees; its roadway field126 differs from workbook bike-lane total113 (with108 + facing5). The GIS roadway alias says with: category equivalence is not proven. No saved evidence establishes the cause of the 13-bike difference. GIS end time/duration, directions and original aggregation worksheet are unavailable. No missing videos or records are inferred from this arithmetic.')


def comparisons(root,inventory):
    root=Path(root);csv_path=root/'Bike Lane Study Counts/ground_truth_bicycle_counts_v2.csv'
    grouped=defaultdict(list)
    for r in csv.DictReader(csv_path.open()):grouped[r['site']].append(r)
    result=[]
    for row in inventory['sites']:
        a=row['attributes'];names=STUDY_SITES.get(a['ID'],[])
        if not names:continue
        selected=[r for n in names for r in grouped[n]];files=sorted({r['source_file']for r in selected})
        details=[]
        for f in files:
            path=root/'Bike Lane Study Counts'/f
            data=intervals(path,'Bicycles');rr=data['intervals']
            own=[r for r in selected if r['source_file']==f]
            csv_total=sum(int(r['count'])for r in own)
            allowed={(r['channel_label'],r['direction'])for r in own}
            indices=[i for i,c in enumerate(data['channels']) if (c['label'],c['direction'])in allowed]
            own_total=sum(r['counts'][i]for r in rr for i in indices)
            details.append(dict(workbook=f,start=rr[0]['start'],end=rr[-1]['end'],intervals=len(rr),hours=len(rr)/4,
                bicycles=own_total,all_declared_channels_bicycles=sum(r['total']for r in rr),embedded_other_site_bicycles=sum(r['total']for r in rr)-own_total,csv_bicycles=csv_total,
                csv_matches_original=csv_total==own_total))
        dated=[r for r in selected if r['date']==a['Most_Recen']]
        dates=sorted({r['date']for r in selected});total=sum(int(r['count'])for r in selected)
        result.append(dict(gis_id=a['ID'],name=a['Name'],gis_date=a['Most_Recen'],gis_bicycles=a['Total_Bicy'],
            workbook_sites=names,workbook_dates=dates,all_candidate_workbook_bicycles=total,
            same_start_date_bicycles=sum(int(r['count'])for r in dated) if dated else None,
            gis_minus_all_workbooks=a['Total_Bicy']-total,
            scope='multiple_start_dates_not_one_matched_period' if len(dates)>1 else 'different_start_date' if dates!=[a['Most_Recen']] else 'same_start_date_duration_camera_categories_unverified',
            workbooks=details))
    return result


def build(rows,inventory,sessions,root=ROOT):
    if inventory.get('status')!='available':return dict(status='unavailable',message='GIS source not available for crosswalk.')
    try:
        return dict(status='available',crosswalk=crosswalk(rows,inventory,sessions,root),lakemont=lakemont(root),comparisons=comparisons(root,inventory))
    except (OSError,ValueError,KeyError,StopIteration,ET.ParseError) as exc:
        return dict(status='unavailable',message=f'Coverage sources could not be validated: {exc}')
