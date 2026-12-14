"""Extract only crop arrays and audit thumbnails from existing playback clips."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import cv2
import numpy as np

from prepare_experiment import crop


def decode(cap, wanted):
    frames = sorted(wanted)
    if not frames:
        return
    for group in np.split(np.array(frames), np.flatnonzero(np.diff(frames)>120)+1):
        first = int(group[0])
        if not cap.set(cv2.CAP_PROP_POS_FRAMES, first):
            continue
        for frame in range(first, int(group[-1])+1):
            if not cap.grab():
                break
            if frame in wanted:
                position = int(round(cap.get(cv2.CAP_PROP_POS_FRAMES)))
                ok, image = cap.retrieve()
                if ok and position == frame+1:
                    yield frame, image, cap.get(cv2.CAP_PROP_POS_MSEC)/1000


def audit_frame(image, mark, lines, directory):
    canvas = image.copy()
    # Show the lines through the field of view, including their extrapolated portions.
    for line_id, (line, color) in enumerate(zip(lines, ((0,207,255), (255,230,0))),1):
        a,b = map(np.array,line)
        unit = (b-a)/np.linalg.norm(b-a)
        cv2.line(canvas,tuple(np.rint(a-2000*unit).astype(int)),
                 tuple(np.rint(b+2000*unit).astype(int)),color,1,cv2.LINE_AA)
        cv2.line(canvas,tuple(np.rint(a).astype(int)),tuple(np.rint(b).astype(int)),color,2,cv2.LINE_AA)
        cv2.putText(canvas,f'L{line_id}',tuple(np.rint((a+b)/2).astype(int)),
                    cv2.FONT_HERSHEY_SIMPLEX,.65,color,2,cv2.LINE_AA)
    point=tuple(map(round,mark['point']))
    cv2.circle(canvas,point,9,(255,255,255),2,cv2.LINE_AA)
    cv2.circle(canvas,point,4,(0,0,255),-1,cv2.LINE_AA)
    cv2.imwrite(str(directory/f'{mark["id"]}.jpg'),canvas,[cv2.IMWRITE_JPEG_QUALITY,90])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('manifest',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    pictures=args.output/'audit_frames'
    pictures.mkdir(exist_ok=True)
    samples, images, masks, clocks, inventory = [], [], [], [], []
    for video in json.loads(args.manifest.read_text()):
        source=Path(video['path']) if video['path'] else None
        record={key:video[key] for key in ('video','site','split','path','source')}
        record.update(readable=False,crops=0,decoded_audits=0)
        inventory.append(record)
        if source is None or not source.is_file():
            continue
        cap=cv2.VideoCapture(str(source))
        try:
            if not cap.isOpened():
                continue
            count=int(round(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
            dimensions=[int(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]
            record.update(actual_frames=count,actual_dimensions=dimensions)
            if count != video['frames'] or dimensions!=video['size']:
                record['reason']='playback metadata mismatch'
                continue
            record['readable']=True
            work=defaultdict(list)
            audits=defaultdict(list)
            for item in video['crops']:
                work[item['frame']].append(item)
            for mark in video['audit']:
                audits[mark['human_frame']].append(mark)
            for frame,image,decoded_time in decode(cap,set(work)|set(audits)):
                for item in work[frame]:
                    cut=crop(image,item['box'],item['line'],item['polarity'])
                    if cut is None:
                        continue
                    pixels,mask,rect=cut
                    images.append(pixels)
                    masks.append(mask)
                    samples.append({k:item[k] for k in ('mark','frame','pts','box','box_origin')} | {'rect':rect})
                    record['crops']+=1
                for mark in audits[frame]:
                    audit_frame(image,mark,video['lines'],pictures)
                    record['decoded_audits']+=1
                    clocks.append(dict(mark=mark['id'],video=video['video'],frame=frame,
                                       decoded_clock=decoded_time,saved_pts=mark['human_pts']))
        finally:
            cap.release()
        print(video['video'],record['crops'],record['decoded_audits'],flush=True)
    np.savez_compressed(args.output/'pixels.npz',images=np.array(images),masks=np.array(masks))
    for name, data in [('samples',samples),('clocks',clocks),('inventory',inventory)]:
        (args.output/f'{name}.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    main()
