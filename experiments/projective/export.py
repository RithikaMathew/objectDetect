"""Export immutable snapshot summaries for the comparison tab."""
from pathlib import Path
import json,csv,numpy as np
from collections import Counter
D=Path(__file__).resolve().parent
data=sum((json.loads((D/(s+'.json')).read_text()) for s in ['dev','baxter']),[])
def write(name,rows):
 with (D/name).open('x',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]))
  writer.writeheader()
  writer.writerows(rows)
def metrics(rows,key):
 e=np.array([r['predictions'][key]-r['reference'] for r in rows if r['predictions'][key]!=None])
 frames=[x for r in rows for x in r['crossing_errors'].get(key,[])]
 output=dict(n=len(e),total=len(rows),coverage=len(e)/len(rows) if rows else None,mae=None,bias=None,median=None,p95=None,rmse=None,within1=None,within2=None,within3=None,within2_all=None,crossings=len(frames),frame_mae=np.mean(frames) if frames else None)
 if len(e):
  a=abs(e)
  output.update(mae=a.mean(),bias=e.mean(),median=np.median(a),p95=np.percentile(a,95),rmse=np.sqrt(np.mean(e**2)),within1=np.mean(a<=1),within2=np.mean(a<=2),within3=np.mean(a<=3),within2_all=sum(a<=2)/len(rows))
 return output
summary=[]
for site in ['Development','Baxter','Pleasant Hill Path','Rinehart Path','West Orange Path']:
 rows=[r for r in data if r['site']==site or site=='Development' and r['site']!='Baxter']
 accepted=[r for r in rows if r['predictions']['homography']!=None]
 if site=='Development':
  for p in rows[0]['trim']:
   e=[abs(abs(r['trim'][p]['velocity'])*15/22-r['reference']) for r in rows if all('velocity' in a for a in r['trim'].values())]
   print('matched',len(e),p,np.mean(e))
 for key in rows[0]['predictions']:
  method=key.removesuffix('_H')
  cohorts={'available':rows,'homography accepted':accepted}
  if key!='homography':
   cohorts.update({'paired':[r for r in rows if all(r['predictions'][k]!=None for k in (method,method+'_H'))],'projected':[r for r in rows if r['status'][method]=='projected']})
  for label,cohort in cohorts.items():
   m=metrics(cohort,key)
   summary.append(dict(site=site,method=key,cohort=label,**m))
   if site in ['Development','Baxter'] and label=='available':print(site,key,m['n'],round(m['mae'],3) if m['n'] else '-',round(m['bias'],3) if m['n'] else '-')
 print(site,Counter((r['clock'],r['pair']) for r in rows))
write('summary.csv',summary)
write('predictions.csv',[dict(site=r['site'],video=r['video'],track=r['track'],pair=r['pair'],reference=r['reference'],**r['predictions']) for r in data])
write('diagnostics.csv',[dict(video=r['video'],track=r['track'],independent=r['configs']['standard'].get('reason','accepted'),**r['status']) for r in data])
