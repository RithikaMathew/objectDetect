"""Check out-of-fold pose motion near clicks and prepare a small optional label sheet."""
import csv
import json
from pathlib import Path
import random
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from prepare_experiment import CFG, signed


def read(name):
    return json.loads((HERE/name).read_text())


def main():
    marks={r['id']:r for r in read('physical_marks.json')}
    lookup={(s['mark'],s['frame']):(i,s) for i,s in enumerate(read('crop_samples.json'))
            if marks[s['mark']]['split']=='development'}
    motion={r['mark']:r['sequence'] for r in read('pose_development.json')['motion']}
    results=[]
    for key,r in marks.items():
        if r['split']!='development' or not r.get('line_geometry'):
            continue
        origin=r['human_frame']
        sequence=motion.get(key,[])
        by_frame={f:(d,p) for f,d,p in sequence}
        frames=[f for f,d,_ in sequence]
        before=[f for f in frames if f<origin]
        after=[f for f in frames if f>origin]
        if not before or not after:
            results.append(dict(mark=key,status='missing_supported_points_on_both_sides'))
            continue
        a,b=min(before),max(after)
        def box_distance(frame):
            _,s=lookup[key,frame]
            x0,y0,x1,y1=s['box']
            return signed(((x0+x1)/2,y1),r['line_geometry'])*r['polarity']
        expected=box_distance(b)-box_distance(a)
        actual=by_frame[b][0]-by_frame[a][0]
        ratio=actual/expected if expected>1 else None
        failure=ratio is None or not .4<=ratio<=1.6
        results.append(dict(mark=key,frames=[a,b],box_normal_displacement_px=expected,
                            point_normal_displacement_px=actual,ratio=ratio,
                            status='inspect_motion' if failure else 'motion_consistent'))
    (HERE/'pose_motion.json').write_text(json.dumps(results,indent=2)+'\n')
    flagged=[r['mark'] for r in results if r['status']=='inspect_motion']
    missing=[r['mark'] for r in results if r['status'].startswith('missing') and r['mark'] in motion]
    rng=random.Random(CFG['seed'])
    rng.shuffle(flagged)
    rng.shuffle(missing)
    selected=(flagged+missing)[:8]
    if not selected:
        return
    tile,height=152,156
    canvas=Image.new('RGB',(tile*7,height*len(selected)),'#17222c')
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.load_default(size=13)
    fields=['mark','site','video','track','frame','offset','proposed_x','proposed_y','corrected_x','corrected_y']
    with np.load(HERE/'crops.npz') as crops:
        images=crops['images']
    with (HERE/'pose_extra_labels.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        for row,key in enumerate(selected):
            m=marks[key]
            predicted={f:p for f,_,p in motion.get(key,[])}
            for col,offset in enumerate(range(-3,4)):
                frame=m['human_frame']+offset
                x,y=col*tile,row*height
                point=predicted.get(frame)
                found=lookup.get((key,frame))
                if found:
                    index,s=found
                    crop=Image.fromarray(cv2.cvtColor(images[index],cv2.COLOR_BGR2RGB)).resize((136,112))
                    canvas.paste(crop,(x+8,y+23))
                    if point:
                        x0,y0,x1,y1=s['rect']
                        px=x+8+(point[0]-x0)*136/(x1-x0)
                        py=y+23+(point[1]-y0)*112/(y1-y0)
                        draw.ellipse((px-4,py-4,px+4,py+4),outline='white',fill='#e23d3d')
                    writer.writerow(dict(mark=key,site=m['site'],video=m['video'],track=m['track'],
                                         frame=frame,offset=offset,proposed_x=point[0] if point else None,
                                         proposed_y=point[1] if point else None))
                else:
                    draw.text((x+8,y+68),'Crop unavailable',font=font,fill='white')
                draw.text((x+8,y+4),f'#{key} | {offset:+}',font=font,fill='white')
                draw.text((x+8,y+137),f'Frame {frame}',font=font,fill='white')
    canvas.save(HERE/'pose_extra_labels.jpg',quality=90)


if __name__=='__main__':
    main()
