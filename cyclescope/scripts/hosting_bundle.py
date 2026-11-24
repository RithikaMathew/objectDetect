"""Build a small deployment archive with prebuilt UI, code and dashboard sources."""
from pathlib import Path
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[2]


def build(destination):
    if not (ROOT/'cyclescope/frontend/dist/index.html').exists():
        raise RuntimeError('First run: cd cyclescope/frontend && npm run build')
    files=[]
    for folder in ['cyclescope/service','cyclescope/frontend/dist','vision3/best/test_colonial/code']:
        files += [p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pt')]
    for rel in ['cyclescope/requirements.txt','cyclescope/host_hipergator.slurm',
        'cyclescope/README.md','cyclescope/HIPERGATOR_NEXT_STEPS.md',
        'docs/MIOVISION_ARCHIVE_INVENTORY_README.md','docs/SPEED_WORKFLOWS.md',
        'reports/cluster_returns/20261028/full_archive_inventory/camera_years_hours.csv',
        'Bike Lane Study Counts/ground_truth_bicycle_counts_v2.csv',
        'data/video_site_mapping.csv','data/all_videos.txt',
        'manual/analysis/recording_durations.csv','manual/analysis/same_video_comparison.csv',
        'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv']:
        files.append(ROOT/rel)
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(set(files)):z.write(path,path.relative_to(ROOT))
    print(f'Hosting archive: {destination} ({Path(destination).stat().st_size/1024/1024:.1f} MB). No weights, user uploads or environments included.')


if __name__=='__main__':build(sys.argv[1] if len(sys.argv)>1 else '/tmp/cyclescope-hosting.zip')
