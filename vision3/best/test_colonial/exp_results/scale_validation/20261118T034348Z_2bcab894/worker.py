import json,subprocess,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
requests=json.loads(Path('requests.json').read_text())
def one(r):
 out=Path('frames')/r['key'];out.mkdir(parents=True);images=[]
 if r.get('archive_member'):
  with zipfile.ZipFile(r['archive']) as z:(out/'original.jpg').write_bytes(z.read(r['archive_member']))
  subprocess.run(['ffmpeg','-v','error','-i',str(out/'original.jpg'),str(out/'0.png')],check=True)
  images=[dict(frame=0,source_offset_s=None,description='Original archived camera JPEG sidecar; precise video frame/time correspondence unverified')]
 else:
  for i,offset in enumerate([10,30,50]):
   subprocess.run(['ffmpeg','-v','error','-ss',str(offset),'-i',r['video'],'-frames:v','1',str(out/(str(i)+'.png'))],check=True)
   images.append(dict(frame=i,source_offset_s=offset,description='Clean video still at requested playback offset; inspection index is not native video frame number'))
 info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height','-of','json',str(out/'0.png')],text=True))['streams'][0]
 (out/'result.json').write_text(json.dumps(dict(images=images,width=info['width'],height=info['height'])))
 print(r['key'],flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,requests))
