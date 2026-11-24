import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from fastapi import HTTPException
from cyclescope.service import main,execution,hipergator

class CancellationTests(unittest.TestCase):
    def state(self,folder,jid,**extra):
        (folder/jid).mkdir()
        main.save(jid,dict(id=jid,status='processing',tracks=[],**extra))

    def test_deletion_terminates_running_subprocess_and_waits_before_removal(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(main,'DATA',Path(tmp)):
            jid='123456abce';self.state(main.DATA,jid)
            started=threading.Event();control=execution.register(jid)
            pidfile=main.DATA/jid/'pid'
            def worker():
                with execution.scope(control):
                    try:
                        started.set()
                        execution.run([sys.executable,'-c','import os,time,pathlib; pathlib.Path('+repr(str(pidfile))+').write_text(str(os.getpid()));time.sleep(60)'])
                    except execution.Cancelled:pass
            thread=threading.Thread(target=worker);thread.start();started.wait()
            deadline=time.monotonic()+3
            while not pidfile.exists() and time.monotonic()<deadline:time.sleep(.01)
            pid=int(pidfile.read_text())
            result=main.delete_job(jid);thread.join(timeout=3)
            self.assertTrue(result['deleted']);self.assertFalse(thread.is_alive());self.assertFalse((main.DATA/jid).exists())
            with self.assertRaises(ProcessLookupError):__import__('os').kill(pid,0)

    def test_orphan_from_older_api_is_stopped_by_exact_video_path(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(main,'DATA',Path(tmp)):
            jid='123456abc1';self.state(main.DATA,jid)
            script=Path(tmp)/'xclip_overlay_v19_colonial.py'
            script.write_text('import time;time.sleep(60)')
            process=subprocess.Popen([sys.executable,str(script),'--video',str(main.DATA/jid/'upload')])
            try:
                main.delete_job(jid)
                self.assertIsNotNone(process.wait(timeout=3))
                self.assertFalse((main.DATA/jid).exists())
            finally:
                if process.poll() is None:process.kill();process.wait()

    def test_queued_future_is_cancelled_without_starting_worker(self):
        from concurrent.futures import ThreadPoolExecutor
        gate=threading.Event()
        with tempfile.TemporaryDirectory() as tmp,patch.object(main,'DATA',Path(tmp)),ThreadPoolExecutor(max_workers=1) as pool:
            jid='123456abc2';self.state(main.DATA,jid)
            blocker=pool.submit(gate.wait)
            try:
                with patch.object(main,'workers',pool),patch.object(main,'process') as process:
                    future=main.enqueue(jid)
                    main.delete_job(jid)
                    self.assertTrue(future.cancelled());process.assert_not_called()
            finally:gate.set();blocker.result(timeout=3)

    def test_gpu_cancellation_failure_retains_state_for_retry(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(main,'DATA',Path(tmp)):
            jid='123456abcf';self.state(main.DATA,jid,remote=dict(directory='/remote/job',config={},job_id='12',phase='running'))
            with patch.object(hipergator,'cancel',side_effect=RuntimeError('SSH disconnected')),self.assertRaises(HTTPException):main.delete_job(jid)
            self.assertTrue((main.DATA/jid/'state.json').exists())
            with patch.object(hipergator,'cancel') as cancel:main.delete_job(jid)
            cancel.assert_called_once()
            self.assertFalse((main.DATA/jid).exists())

    def test_ready_gpu_video_does_not_require_ssh_for_deletion(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(main,'DATA',Path(tmp)):
            jid='123456abc0';self.state(main.DATA,jid,remote=dict(directory='/remote/job',phase='completed'))
            with patch.object(hipergator,'cancel') as cancel:main.delete_job(jid)
            cancel.assert_not_called()

    def test_remote_cancel_uses_submission_lock_and_tombstone(self):
        with patch.object(hipergator,'ssh') as ssh:
            hipergator.cancel(dict(directory='/remote/job',config={}))
        command=ssh.call_args.args[1]
        self.assertIn('flock -x 9',command);self.assertIn('cancel.requested',command);self.assertIn('slurm.id',command);self.assertIn('scancel',command)
        self.assertIn('cancel.requested',__import__('inspect').getsource(hipergator.submit))

    def test_poll_wait_is_interrupted_by_cancellation(self):
        control=execution.Control();control.stop.set()
        with execution.scope(control),self.assertRaises(execution.Cancelled):execution.wait(30,threading.Event())

if __name__=='__main__':unittest.main()
