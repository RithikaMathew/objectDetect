import zipfile,json,subprocess,shutil
from pathlib import Path
rows=json.load(open('sources.json'));info=[]
with zipfile.ZipFile('/orange/xiangyan/rithika/vision/MioVision_Data.zip') as z:
 names=[n for n in z.namelist() if 'silver' in n.lower() and n.lower().endswith(('.xls','.csv','.xlsx','.txt','.pdf'))]
 for r in rows:
  m=r['archive_path']
  info.append([m,Path(r['video']).is_file(),z.getinfo(m).file_size if m in z.namelist() else 0])
 Path('availability.json').write_text(json.dumps(dict(sources=info,silver=names)))
 for r in rows:
  m=r['archive_path']
  if r['site']!='Columbia Ave' or not ('.02.' in m or m.endswith('.032.mp4')): continue
  with z.open(m) as src,open('probe.mp4','wb') as dest:shutil.copyfileobj(src,dest)
  result=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:format_tags=creation_time','-of','json','probe.mp4']))
  print(m.split('/')[-1],result,flush=True)
  subprocess.run(['ffmpeg','-loglevel','error','-y','-i','probe.mp4','-frames:v','1',m.split('/')[-1]+'.jpg'],check=True)
  Path('probe.mp4').unlink()
