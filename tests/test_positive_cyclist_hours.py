import json
from pathlib import Path
from unittest.mock import patch
import pytest
from tools import plan_positive_cyclist_hours as planner
from tools import queue_positive_cyclist_hours as queue

ROOT=Path(__file__).resolve().parents[1]


def test_aloma_and_pleasant_channel_totals_exclude_appended_aggregates():
    for filename,total in [('Aloma_Path_716686_10-30-2019.xls',191),('Pleasant_Hill_Path_723248_11-12-2019.xls',56),('Rinehart_Path_704275_10-02-2019.xls',164)]:
        rows=planner.bicycle_bins(ROOT/'Bike Lane Study Counts'/filename)
        assert sum(r['total'] for r in rows)==total
        assert rows[-1]['start']>rows[0]['start']
        assert all(len(r['counts'])==2 for r in rows)


def test_generic_batch_orders_every_positive_hour_and_prevents_duplicate_sources(tmp_path):
    data_dir=tmp_path/'jobs';data_dir.mkdir()
    manifest=tmp_path/'manifest.json'
    prefix='/orange/xiangyan/rithika/vision/pilot_clips/'
    rows=[dict(hour=f'2019-10-30T{hour}:00:00',selected=count>0,study_bicycles=count,
               source_status='nominal_hour_source_matched',source_path=prefix+f'{hour}.mp4',source_archive_path=f'{hour}.mp4') for hour,count in [('12',4),('06',6),('00',0)]]
    manifest.write_text(json.dumps(dict(site='Aloma Path',hours=rows)))
    with patch.object(queue,'ROOT',tmp_path),patch.object(queue,'DATA',data_dir),patch.object(queue.hpg,'settings',return_value=dict(queue.hpg.DEFAULTS)):
        folder=queue.create(manifest)
        plan=json.loads((folder/'plan.json').read_text())
        assert len(plan['jobs'])==2
        assert plan['site']=='Aloma Path' and plan['pilot_slurm_job_id'] is None
        assert [r['hour'][11:13] for r in plan['jobs']]==['06','12']
        names=[json.loads((data_dir/r['website_job_id']/'state.json').read_text())['name'] for r in plan['jobs']]
        assert names[0].startswith('Aloma Path · 01/02')
        assert names[1].startswith('Aloma Path · 02/02')
        with pytest.raises(ValueError,match='already registered'):queue.create(manifest)
