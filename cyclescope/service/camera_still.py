"""One cached native-size camera JPEG; never downloads a whole remote video."""
import base64
import os
import uuid
import json
import shlex
import subprocess
import threading
from pathlib import Path
import cv2
import numpy as np
from . import hipergator

_guard=threading.Lock()
_locks={}


def ensure(directory,state):
    directory=Path(directory);target=directory/'camera-still-v1.jpg'
    with _guard:guard=_locks.setdefault(str(directory),threading.Lock())
    with guard:
        if target.is_file():return target
        args=['ffmpeg','-v','error','-nostdin','-ss','1','-i',str(directory/'video.mp4'),'-frames:v','1','-threads','1','-f','image2pipe','-vcodec','mjpeg','-q:v','3','pipe:1']
        from .video_cache import local_clip
        local=directory/'video.mp4'
        if not local.is_file():local=local_clip(directory,state)
        if local:
            args[args.index('-i')+1]=str(local)
            result=subprocess.run(args,capture_output=True,timeout=30)
            if result.returncode:raise RuntimeError('Could not extract the camera picture from the local video.')
            content=result.stdout
        else:
            remote=state.get('remote') or {}
            if not remote.get('directory'):raise RuntimeError('No local video or saved remote video is available for this camera.')
            args[args.index('-i')+1]=remote['directory']+'/video.mp4'
            command='set -euo pipefail; module load ffmpeg/4.3.1 >/dev/null 2>&1; '+shlex.join(args)+' | base64'
            encoded=hipergator.ssh(hipergator.settings() if os.getenv('CYCLESCOPE_ORANGE') else (remote.get('config') or hipergator.settings()),'bash -lc '+shlex.quote(command),timeout=45)
            try:content=base64.b64decode(encoded,validate=False)
            except ValueError as exc:raise RuntimeError('The remote camera picture could not be decoded.') from exc
        image=cv2.imdecode(np.frombuffer(content,dtype=np.uint8),cv2.IMREAD_COLOR)
        meta=state.get('meta') or {}
        if image is None or list(image.shape[:2])!=[meta.get('height'),meta.get('width')]:
            raise RuntimeError('Camera picture dimensions do not match this recording; markings were not changed.')
        temp=target.with_suffix('.'+uuid.uuid4().hex+'.tmp');temp.write_bytes(content);temp.replace(target)
        (directory/'camera-still-v1.json').write_text(json.dumps(dict(source_job_id=state['id'],video_time_s=1,width=meta['width'],height=meta['height'],method='single_native_size_frame_no_video_download')))
        return target
