"""Create a small, local development-only image sample for failure diagnosis."""
import json
from collections import defaultdict
from pathlib import Path

import cv2
from PIL import Image,ImageDraw,ImageFont

from dev_guard import HERE,load,check,log


def main():
    allowed,rows=load()
    records={r['id']:r for r in rows}
    requests=json.loads((HERE/'development_requests.json').read_text())
    paths={r['video']:r['local'] for r in requests}
    diag=sum((json.loads((HERE/f'diag_{i}.json').read_text()) for i in range(3)),[])
    sites=defaultdict(list)
    for d in diag:
        r=records[d['mark']]
        check(r['video'],allowed)
        if d['status']=='ok' and Path(paths[r['video']]).is_file():
            sites[r['site']].append(d)
    picked=[]
    for group in sites.values():
        group.sort(key=lambda d:d['local_luma'])
        if group:
            picked.extend(group[i] for i in sorted({0,len(group)//2,len(group)-1}))
    log('B0b_visual_failure_sample',dict(selection='local dimmest, median and brightest per site',seed=20261204),
        [HERE/f'diag_{i}.json' for i in range(3)])
    canvas=Image.new('RGB',(1200,300*((len(picked)+2)//3)),'#101820')
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.load_default(size=14)
    for index,d in enumerate(picked):
        r=records[d['mark']]
        check(r['video'],allowed)
        cap=cv2.VideoCapture(paths[r['video']])
        cap.set(cv2.CAP_PROP_POS_FRAMES,r['human_frame'])
        ok,im=cap.read()
        cap.release()
        if not ok:
            continue
        x,y=map(round,r['point'])
        cv2.circle(im,(x,y),8,(255,255,255),1)
        cv2.circle(im,(x,y),3,(0,0,255),-1)
        photo=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
        photo.thumbnail((398,265))
        col,top=index%3*400,index//3*300
        canvas.paste(photo,(col,top))
        draw.text((col+6,top+269),f'#{r["id"]} {r["site"]}  |  local luma {d["local_luma"]:.0f}',font=font,fill='white')
    canvas.save(HERE/'detector_failure_sample.jpg',quality=91)
    (HERE/'detector_failure_sample.json').write_text(json.dumps([r['mark'] for r in picked])+'\n')


if __name__=='__main__':
    main()
