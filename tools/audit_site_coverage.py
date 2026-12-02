"""Export source-preserving GIS/archive crosswalk and Lakemont hourly evidence."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from cyclescope.service import coverage,repository


def csv_write(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader()
        for row in rows:writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    root=coverage.ROOT;out=args.output;out.mkdir(parents=True,exist_ok=True)
    paths=[root/coverage.ALIASES,root/'data/all_videos.txt',root/'data/video_site_mapping.csv',root/'Bike Lane Study Counts/ground_truth_bicycle_counts_v2.csv',root/'reports/cluster_returns/20261024/recording_lengths/per_source.csv',root/'reports/cluster_returns/20261028/full_archive_inventory/camera_years_hours.csv']
    paths+=sorted((root/'Bike Lane Study Counts').glob('*.xls'))+sorted((root/'miovision_locations_09302024').glob('*'))
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
    data=repository.dashboard();result=coverage.build(data['rows'],data['mapped_sites'],data['sessions']);assert result['status']=='available',result
    for rel,digest in hashes.items():assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==digest,rel
    result['source_sha256']=hashes;result['source_files_unchanged']=True;result['remote_check']='SSH reusable session unavailable; no fresh remote existence/decode/clock check performed.'
    (out/'coverage.json').write_text(json.dumps(result,indent=2))
    x=result['crosswalk'];l=result['lakemont'];c=result['comparisons']
    csv_write(out/'recording_to_gis.csv',x['entries']);csv_write(out/'gis_site_coverage.csv',x['sites']);csv_write(out/'lakemont_hourly.csv',l['hours']);csv_write(out/'other_site_counts.csv',c)
    raw=[]
    for name,sheet in [('Bicycles',l['bicycle_intervals']),('Pedestrians',l['pedestrian_intervals'])]:
        for row in sheet['intervals']:
            for col,ch in enumerate(sheet['channels']):raw.append(dict(sheet=name,start=row['start'],end=row['end'],row=row['workbook_row'],column=col+2,channel=ch['label'],direction=ch['direction'],count=row['counts'][col]))
    csv_write(out/'lakemont_original_channels_15min.csv',raw)
    def safe(v):return str(v).replace('|',' / ').replace('\n',' ')
    lines=['# Archive / GIS candidate crosswalk','',x['method'],'','**No physical camera-to-site match is independently verified by this crosswalk.** It verifies saved names/paths and explicitly lists possible associations. Candidate coverage is not a surveyed identity or proof of full video/time coverage.','', '| Recording entry | Collection / device | Videos | Years | GIS candidate IDs / names | Association |','|---|---|---:|---|---|---|']
    for r in x['entries']:lines.append('| '+' | '.join(map(safe,[r['location'],r['collection']+' / '+r['device'],r['videos'],','.join(r['years']),'; '.join(f"{v['id']} {v['name']}"for v in r['gis_candidates'])or 'No candidate',r['association_status']]))+' |')
    lines+=['','## All 96 GIS sites','','| GIS ID / site | Status | Candidate archive groups | Recording years | Latest count date listed as session start? |','|---|---|---:|---|---|']
    for r in x['sites']:lines.append('| '+' | '.join(map(safe,[f"{r['gis_id']} {r['name']}",r['status'],len(r['candidate_video_entry_ids']),','.join(r['recorded_years']),r['latest_count_date_listed']]))+' |')
    (out/'CROSSWALK.md').write_text('\n'.join(lines)+'\n')
    lines=['# Lakemont hourly count and video evidence','', 'Workbook: '+coverage.WORKBOOK+'. Original eight count channels only; four 15-minute rows per hour. Bicycles (2) is a duplicate sorted copy, not additional observations.','', '**48/48 nominal hourly filenames are verified in the saved ZIP listing.** This verifies a listed recording, not its current remote existence, exact duration, clock alignment or physical camera identity. The saved camera/workbook mapping score is 0.50; every hourly association is uncertain. All48 were unprobed and marked exists=0 at the old extraction path; that is not proof of missing archive entries. No fresh SSH session was available.','', '| Date / hour start | Bicycles | Pedestrians | Bike lane | Sidewalk bicycles | SB bicycles | NB bicycles | Archive chunk | Evidence |','|---|---:|---:|---:|---:|---:|---:|---|---|']
    for r in l['hours']:lines.append('| '+' | '.join(map(safe,[r['start'].replace('T',' '),r['bicycles'],r['pedestrians'],r['bicycle_lane'],r['bicycle_sidewalk'],r['bicycle_southbound'],r['bicycle_northbound'],r['listed_paths'][0].rsplit('.',2)[-2] if r['listed_paths'] else 'Not listed','Listed; nominal hour; camera / clock unverified']))+' |')
    lines+=['', 'Totals: '+json.dumps(l['totals']), '', '## Discrepancy assessment','',l['conclusion'],'','GIS Most Recent Count Date and workbook start both equal2019-05-01. GIS supplies no end date, time interval, direction breakdown or camera identifier. Workbook labels identify Lakemont BL/SW and north/south movement. Same corridor/date is supported, but identical measurement scope is not verified.','',f"All192 quarter-hour bins exist in each primary sheet; channel cached totals match: {l['original_channel_cached_totals_match']}; duplicate sheet same timed count rows: {l['duplicate_sheet_same_timed_count_rows']}.", '', 'The discrepancy is not explained by omitted workbook bins, double-counting its duplicate sheet, counting pedestrians as bicycles, or a demonstrable arithmetic error in the primary channels. No saved revision history or GIS aggregation worksheet identifies why roadway126 differs from bike-lane113. A source revision, category definition or GIS transcription/aggregation difference remains possible, not proven.']
    (out/'LAKEMONT.md').write_text('\n'.join(lines)+'\n')
    lines=['# Other-site count reconciliation','', 'GIS aggregates and camera-scoped workbooks are different evidence. Same start date does not establish same end time, facility, camera or category. Multiple dates must not be pooled into a matched-period accuracy claim. CSV counts were checked against each workbook\'s own channel labels; embedded other-site channels are kept separate.','', '| Site | GIS count / latest date | Workbooks (own channels) | Same-start-date count | All candidate workbook counts | GIS minus all | Scope |','|---|---|---:|---:|---:|---:|---|']
    for r in c:lines.append('| '+' | '.join(map(safe,[r['name'],f"{r['gis_bicycles']:g} / {r['gis_date']}",'; '.join(f"{v['workbook']}: {v['bicycles']} ({v['hours']:g}h)"for v in r['workbooks']),r['same_start_date_bicycles'],r['all_candidate_workbook_bicycles'],r['gis_minus_all_workbooks'],r['scope']]))+' |')
    lines+=['', 'Same-start-date unresolved numeric differences include Lakemont(+13), Livingston(+52), West Orange/Park(-2) and Pleasant Hill(+54; only30.25h in workbook). Other mismatches often reflect different deployment dates or scope, not detector error.','', 'Embedded-channel findings: Alafaya West workbook has own251 +embedded East245 =496 (GIS496); S Orange NB has own25 +embedded SB54 =79 (GIS79). University North has own95 +embedded other-site242 =337 (GIS337), whereas the separate University South workbook has248, giving343 when dedicated North/South files are combined. These arithmetic matches suggest aggregation/version differences but do not prove the GIS import history. Existing source extraction deliberately excludes embedded other-site copies to avoid double-counting.']
    (out/'OTHER_SITES.md').write_text('\n'.join(lines)+'\n')
    report=['# Site coverage and Lakemont audit — November 23, 2026','',json.dumps(x['summary'],indent=2),'', '83 GIS sites have at least one single-name archive candidate,10 only ambiguous/weak candidates,3 no saved candidate. None are independently verified physical camera matches. The180 evidence rows include179 archive groups and one speed-reference-only row; 26 rows (19 distinct labels) have no curated GIS candidate.','', 'No saved GIS candidate linkage: US17/92 Maitland(ID53), Shingle Creek Trail JYP(ID68), Shingle Creek Trail Obama Pkwy(ID69). Similarly named but unresolved recordings are retained on the unmatched side; missing linkage is not proof missing footage.','', 'See [all180 entries / all96 sites](CROSSWALK.md), [48 Lakemont hours](LAKEMONT.md), and [26-site reconciliation](OTHER_SITES.md). Machine-readable CSVs and coverage.json contain paths, row references and source SHA-256. All hashed original input files remained unchanged.','',result['remote_check'],'', 'No GIS/Excel correction, inference, model change, speed change or new calibration.']
    (out/'REPORT.md').write_text('\n'.join(report)+'\n');print(json.dumps(x['summary']));print('Lakemont totals',l['totals'],'video hours',l['video_hours_listed'])


if __name__=='__main__':main()
