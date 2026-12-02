import json,zipfile,shutil,subprocess,os
from pathlib import Path
sources=json.load(open('sources.json'));results=[]
for n,row in enumerate(sources):
 path=Path(row['path']);local=path if path.is_file() else Path('source_'+str(n)+'.mp4')
 if not local.exists():
  with zipfile.ZipFile('/orange/xiangyan/rithika/vision/MioVision_Data.zip') as z,z.open(row['member']) as src,local.open('wb') as dst:shutil.copyfileobj(src,dst)
 cmd=['ffprobe','-v','error','-show_entries','format=duration','-of','json',str(local)]
 info=json.loads(subprocess.check_output(cmd));results.append(dict(row,duration_s=float(info['format']['duration']),slurm_job_id=os.environ['SLURM_JOB_ID']))
Path('result.json').write_text(json.dumps(dict(sources=results),indent=2))
print(json.dumps(results),flush=True)
