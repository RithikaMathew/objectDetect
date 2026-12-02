import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from fastapi import BackgroundTasks, HTTPException
from cyclescope.service import hipergator as hpg, main


class HiPerGatorTests(unittest.TestCase):
    def test_settings_reject_shell_options_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'config.json'
            for key,value in [('host','-bad'),('remote_root','/tmp/../other'),('account','a\n#SBATCH --x'),('python','/x; touch nope')]:
                path.write_text(json.dumps({key:value}))
                with patch.dict(os.environ,{'CYCLESCOPE_HPG_CONFIG':str(path)}),self.assertRaises(ValueError):hpg.settings()

    def test_script_requests_gpu_and_does_not_run_pipeline_on_login(self):
        script=hpg.script(hpg.DEFAULTS,'/orange/test/unique')
        self.assertIn('#SBATCH --gpus=1',script)
        self.assertIn('remote_worker',script)
        self.assertIn('BatchMode=yes',hpg.ssh_options())
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'payload.zip';hpg.bundle(path)
            with zipfile.ZipFile(path) as z:
                self.assertIn('cyclescope/service/repository.py',z.namelist())
                self.assertIn('cyclescope/service/remote_worker.py',z.namelist())
                self.assertIn('vision3/best/test_colonial/code/run_batch4.sh',z.namelist())
                self.assertFalse(any(p.endswith('.pt') or 'jobs/' in p for p in z.namelist()))

    def test_transfer_submit_queue_and_import_use_selected_clip(self):
        with tempfile.TemporaryDirectory() as temp:
            video=Path(temp)/'video.mp4';video.write_bytes(b'selected clip only')
            state={};snapshots=[];copies=[]
            def copy(cfg,source,dest,download=False):
                copies.append((source,dest,download))
                if download and source.endswith('/result.json'):
                    Path(dest).write_text(json.dumps({'meta':{'device':'cuda','frames':36},'tracks':[{'id':1}]}))
            with patch.object(hpg,'check',return_value={'connected':True}),patch.object(hpg,'ssh'),patch.object(hpg,'copy',side_effect=copy),patch.object(hpg,'submit',return_value='12345') as submit,patch.object(hpg,'scheduler_state',side_effect=['PENDING','RUNNING','COMPLETED']):
                meta,tracks=hpg.run(video,None,state,lambda:snapshots.append(json.loads(json.dumps(state))),wait=lambda s:False)
            submit.assert_called_once()
            self.assertEqual(meta['device'],'cuda');self.assertEqual(tracks,[{'id':1}])
            self.assertIn((str(video),state['remote']['directory']+'/video.mp4',False),copies)
            self.assertTrue(any(s['remote'].get('job_id')=='12345' for s in snapshots))
            self.assertEqual(state['remote']['phase'],'completed')

    def test_resume_does_not_submit_again_and_handles_disconnect(self):
        with tempfile.TemporaryDirectory() as temp:
            state={'remote':dict(config=hpg.DEFAULTS,directory='/orange/test/job',prepared=True,job_id='12345')}
            def copy(cfg,source,dest,download=False):
                if source.endswith('result.json'):Path(dest).write_text(json.dumps({'meta':{'device':'cuda'},'tracks':[]}))
            with patch.object(hpg,'submit') as submit,patch.object(hpg,'copy',side_effect=copy),patch.object(hpg,'scheduler_state',side_effect=[RuntimeError('network interrupted'),'COMPLETED']):
                hpg.run(Path(temp)/'video.mp4',None,state,lambda:None,wait=lambda s:False)
            submit.assert_not_called();self.assertNotIn('connection_error',state['remote'])

    def test_missing_cuda_and_slurm_failure_never_fall_back(self):
        from cyclescope.service.remote_worker import main as worker
        import torch
        with patch.dict(os.environ,{'SLURM_JOB_ID':'123'}),patch.object(torch.cuda,'is_available',return_value=False),self.assertRaisesRegex(RuntimeError,'CPU fallback'):
            worker('/unused')
        with tempfile.TemporaryDirectory() as temp:
            state={'remote':dict(config=hpg.DEFAULTS,directory='/orange/test/job',prepared=True,job_id='12345')}
            with patch.object(hpg,'copy'),patch.object(hpg,'scheduler_state',return_value='FAILED'),self.assertRaises(hpg.RemoteJobFailed):
                hpg.run(Path(temp)/'video.mp4',None,state,lambda:None)
            self.assertEqual(state['remote']['phase'],'failed')

    def test_restart_pauses_monitoring_but_preserves_remote_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            state={'remote':dict(config=hpg.DEFAULTS,directory='/orange/test/job',prepared=True,job_id='12345')}
            with patch.object(hpg,'scheduler_state',return_value='RUNNING'),self.assertRaises(hpg.RemotePaused):
                hpg.run(Path(temp)/'video.mp4',None,state,lambda:None,wait=lambda s:True)
            self.assertEqual(state['remote']['job_id'],'12345')

    def test_preflight_rejects_before_saving_upload(self):
        with patch.object(hpg,'check',return_value={'connected':False,'message':'Login required'}),self.assertRaises(HTTPException) as exc:
            main.create_job(BackgroundTasks(),file=None,session_start=None,processing_target='hipergator')
        self.assertEqual(exc.exception.status_code,409)

    def test_scheduler_uses_allocation_state_and_survives_squeue_eviction(self):
        with patch.object(hpg,'ssh',side_effect=['','12345|COMPLETED|\n12345.batch|FAILED|']):
            self.assertEqual(hpg.scheduler_state(hpg.DEFAULTS,'12345'),'COMPLETED')
        with patch.object(hpg,'ssh',side_effect=[RuntimeError('Invalid job id'),'12345|CANCELLED by 100|']):
            self.assertEqual(hpg.scheduler_state(hpg.DEFAULTS,'12345'),'CANCELLED')
        with self.assertRaises(ValueError):hpg.scheduler_state(hpg.DEFAULTS,'1; touch /tmp/bad')

    def test_submit_uses_receipt_and_lock(self):
        with patch.object(hpg,'ssh',return_value='12345;cluster') as ssh:
            self.assertEqual(hpg.submit(hpg.DEFAULTS,'/orange/test/job'),'12345')
        command=ssh.call_args.args[1]
        self.assertIn('flock -x',command);self.assertIn('test -s slurm.id',command)
        self.assertIn('sbatch --parsable',command)

    def test_main_gpu_dispatch_preserves_clip_offset_without_local_inference(self):
        from unittest.mock import MagicMock
        with tempfile.TemporaryDirectory() as temp,patch.object(main,'DATA',Path(temp)):
            jid='123456abcd';(main.DATA/jid).mkdir()
            state=dict(id=jid,status='queued',processing_target='hipergator',name='fixture',tracks=[],
                clip_start_s=10,clip_end_s=20,session_start='2019-07-10T12:00:00',
                source_media={'duration_s':60},decisions={},calibration=None)
            main.save(jid,state)
            with patch.object(main.media,'extract'),patch.object(main.repository,'run') as local,patch.object(main.repository,'analyze',return_value={}),patch.object(hpg,'run',return_value=({'device':'cuda'},[])) as remote:
                main.process(jid)
            local.assert_not_called()
            self.assertEqual(remote.call_args.args[0],str(main.DATA/jid/'video.mp4'))
            self.assertEqual(remote.call_args.args[1],'2019-07-10 12:00:10')
            saved=main.load(jid)
            self.assertEqual(saved['status'],'ready');self.assertEqual(saved['meta']['source_offset_s'],10)

    def test_remote_archive_source_skips_local_conversion_and_preserves_clock_provenance(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(main,'DATA',Path(temp)):
            jid='123456abcd';(main.DATA/jid).mkdir()
            main.save(jid,dict(id=jid,status='queued',processing_target='hipergator',tracks=[],
                remote_source={'path':'/orange/xiangyan/rithika/vision/pilot_clips/hour.mp4'},
                session_start='2019-11-12T01:00:00',session_start_source='filename_inferred_not_verified',
                clip_start_s=0,clip_end_s=None,decisions={},calibration=None))
            with patch.object(main.media,'extract') as extract,patch.object(main.media,'probe',return_value={'duration_s':3599}),patch.object(main.repository,'run') as local,patch.object(main.repository,'analyze',return_value={}),patch.object(hpg,'run',return_value=({'device':'cuda'},[])):
                main.process(jid)
            extract.assert_not_called();local.assert_not_called()
            saved=main.load(jid)
            self.assertEqual(saved['status'],'ready')
            self.assertEqual(saved['meta']['clock_source'],'filename_inferred_not_verified')
            self.assertEqual(saved['meta']['selected_duration_s'],3599)

    def test_remote_source_completion_keeps_video_remote_without_resubmit(self):
        with tempfile.TemporaryDirectory() as temp:
            video=Path(temp)/'video.mp4'
            state=dict(remote_source={'path':'/orange/xiangyan/rithika/vision/pilot_clips/hour.mp4'},remote=dict(config=hpg.DEFAULTS,directory='/orange/test/job',prepared=True,job_id='12345'))
            def download(cfg,source,dest,download=False):
                if source.endswith('result.json'):Path(dest).write_text(json.dumps({'meta':{'device':'cuda'},'tracks':[]}))
                if source.endswith('video.mp4'):Path(dest).write_bytes(b'original remote source')
            with patch('cyclescope.service.video_cache.remote_media',return_value={'duration_s':900,'frame_timestamps_s':[0,.033,.066]}),patch.object(hpg,'submit') as submit,patch.object(hpg,'copy',side_effect=download),patch.object(hpg,'scheduler_state',return_value='COMPLETED'):
                meta, tracks = hpg.run(video,None,state,lambda:None)
            self.assertEqual(meta['frame_timestamps_s'],[0,.033,.066])
            submit.assert_not_called()
            self.assertFalse(video.exists())
            self.assertEqual(state['source_media']['duration_s'],900)
            self.assertFalse(Path(str(video)+'.part').exists())

    def test_archive_hour_extraction_occurs_inside_gpu_worker_only(self):
        from cyclescope.service.remote_worker import main as worker
        import torch
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp);archive=d/'archive.zip'
            with zipfile.ZipFile(archive,'w') as z:
                z.writestr('Data/selected.mp4',b'selected hour')
                z.writestr('Data/zero_hour.mp4',b'not requested')
            (d/'request.json').write_text(json.dumps(dict(source_archive=str(archive),source_archive_member='Data/selected.mp4')))
            with patch.dict(os.environ,{'SLURM_JOB_ID':'123'}),patch.object(torch.cuda,'is_available',return_value=True),patch.object(torch.cuda,'get_device_name',return_value='fixture'),patch.object(main.repository,'run',return_value=({'frames':10},[])):
                worker(d)
            self.assertEqual((d/'video.mp4').read_bytes(),b'selected hour')
            self.assertFalse((d/'Data/zero_hour.mp4').exists())
            self.assertTrue((d/'_SUCCESS').exists())

    def test_hosting_bundle_has_dashboard_inputs_and_omits_user_data(self):
        from cyclescope.scripts.hosting_bundle import build
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'app.zip';build(path)
            with zipfile.ZipFile(path) as z:
                self.assertIn('cyclescope/frontend/dist/index.html',z.namelist())
                self.assertIn('data/all_videos.txt',z.namelist())
                self.assertFalse(any('/jobs/' in p or '.venv' in p or 'node_modules' in p or p.endswith('.pt') for p in z.namelist()))


if __name__=='__main__':unittest.main()
