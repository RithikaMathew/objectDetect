"""Source-backed visibility review and workbook gate lengths; no geometry inferred."""
import csv
import json
from collections import defaultdict
from pathlib import Path


def inventory(root):
    root=Path(root)
    review_path=root/'reports/timing_lines/visibility_review_20261117.json'
    reference_path=root/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    if not review_path.exists():return dict(sites=[],message='Yellow-line visibility review unavailable.')
    review=json.loads(review_path.read_text());distances=defaultdict(lambda:defaultdict(set))
    if reference_path.exists():
        with reference_path.open() as stream:
            for row in csv.DictReader(stream):
                if row['zone_length_feet']:
                    distances[row['street']][row['facility'],row['direction']].add(float(row['zone_length_feet']))
    sites=[]
    for row in review['sites']:
        sites.append(dict(site=row['site'],visibility=row['status'],
            distances=[dict(facility=f,direction=d,feet=sorted(values)) for (f,d),values in sorted(distances[row['site']].items())]))
    return dict(sites=sites,review_date=review['review_date'],scope=review['scope'],
        visibility_source=str(review_path.relative_to(root)),distance_source=str(reference_path.relative_to(root)),
        distance_basis='Owner instructed that the corresponding workbook distance equals the visible yellow-line separation. Applies only to the matching camera, facility, direction and line pair; not independently surveyed. Non-visible sites have workbook timing lengths only, not identified visible gates.')
