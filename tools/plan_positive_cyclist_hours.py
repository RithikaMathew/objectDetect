"""Select existing hourly source files from cyclist-positive study workbook hours.

No inference/submission, video decoding, or clock alignment claims. Existing sources
are already split by nominal hour: selecting them requires no new video encoding.
"""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
NS='urn:schemas-microsoft-com:office:spreadsheet'


def cells(row):
    result=[]
    for cell in row.findall(f'{{{NS}}}Cell'):
        index=int(cell.get(f'{{{NS}}}Index',len(result)+1))-1
        result.extend(['']*max(0,index-len(result)))
        data=cell.find(f'{{{NS}}}Data')
        result.append(''.join(data.itertext()).strip() if data is not None else '')
    return result


def bicycle_bins(workbook):
    sheet=next(x for x in ET.parse(workbook).getroot().findall(f'{{{NS}}}Worksheet') if x.get(f'{{{NS}}}Name')=='Bicycles')
    rows=[cells(r) for r in sheet.findall(f'{{{NS}}}Table/{{{NS}}}Row')]
    date=datetime.strptime(next(r[1] for r in rows if r and r[0]=='Start Date'),'%m/%d/%Y')
    directions=next(r[1:] for r in rows if r and r[0]=='Direction')
    day=0;previous=None;bins=[]
    for number,row in enumerate(rows,1):
        if not row:continue
        try:t=datetime.strptime(row[0],'%I:%M %p')
        except ValueError:continue
        minute=t.hour*60+t.minute
        if previous is not None and minute<previous:day+=1
        start=date+timedelta(days=day,minutes=minute)
        if len(row)<len(directions)+1:raise ValueError(f'Missing declared channels on workbook row {number}')
        # Direction headers define actual count channels. Some workbooks append
        # row totals and hourly aggregates; counting them again doubles counts.
        counts=[int(x or 0) for x in row[1:len(directions)+1]]
        if any(x<0 for x in counts):raise ValueError('Negative count')
        bins.append(dict(start=start.isoformat(),end=(start+timedelta(minutes=15)).isoformat(),
            hour=start.replace(minute=0).isoformat(),counts={direction:sum(n for d,n in zip(directions,counts) if d==direction) for direction in dict.fromkeys(directions)},
            channel_counts=[dict(column=i+2,direction=d,count=n) for i,(d,n) in enumerate(zip(directions,counts))],total=sum(counts),workbook_row=number))
        previous=minute
    if not bins:raise ValueError('No bicycle intervals')
    return bins


def plan(workbook,site,inventory):
    bins=bicycle_bins(workbook)
    with inventory.open() as f:sources=[r for r in csv.DictReader(f) if r['site']==site]
    hours=sorted({r['hour'] for r in bins});result=[]
    for hour in hours:
        rows=[r for r in bins if r['hour']==hour]
        count=sum(r['total'] for r in rows)
        matches=[r for r in sources if r['clock'].replace(' ','T')==hour]
        result.append(dict(hour=hour,study_bicycles=count,selected=count>0,
            selection_reason='cyclist_positive_hour' if count>0 else 'zero_count_hour_excluded_from_targeted_sample',
            study_interval_count=len(rows),positive_15min_bins=[r for r in rows if r['total']>0],
            source_status='nominal_hour_source_matched' if len(matches)==1 else 'missing_or_ambiguous_source',
            source_path=matches[0]['video'] if len(matches)==1 else None,
            source_archive_path=matches[0]['archive_path'] if len(matches)==1 else None,
            clock_alignment='filename_inferred_not_verified'))
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workbook',type=Path,default=ROOT/'Bike Lane Study Counts/Pleasant_Hill_Path_723248_11-12-2019.xls')
    ap.add_argument('--site',default='Pleasant Hill Path')
    ap.add_argument('--inventory',type=Path,default=ROOT/'reports/cluster_returns/20261024/recording_lengths/per_source.csv')
    args=ap.parse_args();args.workbook=args.workbook.resolve();args.inventory=args.inventory.resolve();rows=plan(args.workbook,args.site,args.inventory)
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    out=ROOT/'reports/positive_cyclist_hours'/run;out.mkdir(parents=True,exist_ok=False)
    sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.workbook,args.inventory)}
    result=dict(site=args.site,hours=rows,source_sha256=sources,total_study_bicycles=sum(r['study_bicycles'] for r in rows),
        selected_hours=sum(r['selected'] for r in rows),excluded_zero_hours=sum(not r['selected'] for r in rows),
        source_selection='Existing nominal hourly files; no re-encoding needed for whole-hour selection.',
        scope='Targeted positive-hour sample, not whole-recording recall or false-positive-rate evaluation.',
        clock_note='Confirm visible camera clocks before treating source files as matched study intervals.',
        inference_submitted=False)
    (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    with (out/'hours.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=['hour','study_bicycles','selected','source_status','source_path','clock_alignment']);writer.writeheader()
        writer.writerows({k:r[k] for k in writer.fieldnames} for r in rows)
    (out/'_SUCCESS').write_text(json.dumps(dict(source_sha256=sources,code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),selected_hours=result['selected_hours'],total_study_bicycles=result['total_study_bicycles']))+'\n')
    print(out)
    print(json.dumps({k:result[k] for k in ('selected_hours','excluded_zero_hours','total_study_bicycles')}))
    for r in rows:
        if r['selected']:print(r['hour'],r['study_bicycles'],r['source_status'])

if __name__=='__main__':main()
