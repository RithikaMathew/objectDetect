"""Assemble Gate A's coverage, audit sheets, and development report."""
from collections import Counter
import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import numpy as np

HERE=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def sheets(name, keys, marks, pictures):
    width,height=410,310
    font=ImageFont.load_default(size=15)
    outputs=[]
    for start in range(0,len(keys),12):
        batch=keys[start:start+12]
        canvas=Image.new('RGB',(width*3,height*((len(batch)+2)//3)), '#16202a')
        draw=ImageDraw.Draw(canvas)
        for index,key in enumerate(batch):
            x=index%3*width
            y=index//3*height
            r=marks[key]
            if key in pictures:
                with Image.open(pictures[key]) as image:
                    px,py=map(round,r['point'])
                    detail=image.crop((px-34,py-27,px+34,py+27)).resize((102,81),Image.Resampling.LANCZOS)
                    image.thumbnail((width-8,height-49))
                    canvas.paste(image,(x+(width-image.width)//2,y))
                    inset=(x+12,y+8) if px>350 else (x+width-114,y+8)
                    canvas.paste(detail,inset)
                    draw.rectangle((*inset,inset[0]+102,inset[1]+81),outline='#d7e4ec',width=1)
            else:
                draw.text((x+12,y+105),'Playback frame unavailable',fill='white',font=font)
            draw.text((x+10,y+height-46),f'#{key}  {r["site"]}  {r["video"]}  frame {r["human_frame"]}',fill='white',font=font)
            draw.text((x+10,y+height-23),f'Stored L{r["stored_line"]+1} | coordinate L{r["line"]+1}',fill='#8be5ff',font=font)
        path=HERE/f'{name}_{start//12+1:02}.jpg'
        canvas.save(path,quality=90)
        outputs.append(path.name)
    return outputs


def main():
    marks={r['id']:r for r in read(HERE.parent/'experiment_marks.json')}
    requests=sum((read(HERE/f'{kind}_requests.json') for kind in ('local','remote')),[])
    selection=read(HERE/'audit_selection.json')
    report=read(HERE/'development_baselines.json')
    clusters=read(HERE/'line_clusters.json')
    source_dirs=[HERE/'local_pixels',HERE/'remote_pixels']
    inventories=sum((read(d/'inventory.json') for d in source_dirs),[])
    clocks=sum((read(d/'clocks.json') for d in source_dirs),[])
    sources={r['video']:r for r in inventories}
    pictures={int(p.stem):p for d in source_dirs for p in (d/'audit_frames').glob('*.jpg')}
    before={s['mark'] for s in read(HERE.parent/'crop_samples.json')}
    after=set()
    combined=[]
    arrays=[]
    masks=[]
    for d in source_dirs:
        samples=read(d/'samples.json')
        with np.load(d/'pixels.npz') as pixels:
            assert len(samples)==len(pixels['images'])==len(pixels['masks'])
            if samples:
                arrays.append(pixels['images'])
                masks.append(pixels['masks'])
        combined.extend(samples)
        after.update(s['mark'] for s in samples)
    assert len({(s['mark'],s['frame']) for s in combined})==len(combined)
    np.savez_compressed(HERE/'crops.npz',images=np.concatenate(arrays),masks=np.concatenate(masks))
    (HERE/'crop_samples.json').write_text(json.dumps(combined,indent=2)+'\n')

    with (HERE/'playback_inventory.csv').open('w',newline='') as f:
        fieldnames=['site','video','split','marks','source','readable','path','archive_recording','crops','reason']
        writer=csv.DictWriter(f,fieldnames=fieldnames)
        writer.writeheader()
        for r in sorted(requests,key=lambda r:(r['site'],r['source'],r['video'])):
            source=sources[r['video']]
            writer.writerow({k:source.get(k,r.get(k)) for k in fieldnames})

    with (HERE/'line_assignment_audit.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(clusters[0])+['changed','line_1_distance_px','line_2_distance_px','audit_image'])
        writer.writeheader()
        for r in clusters:
            a,b=marks[r['id']]['distances']
            relative=pictures[r['id']].relative_to(HERE) if r['id'] in pictures else ''
            writer.writerow(r|dict(changed=r['line']!=r['stored_line'],line_1_distance_px=a,line_2_distance_px=b,audit_image=relative))

    counts=Counter((m['site'],m['split']) for m in marks.values())
    audit_sheets=sheets('line_audit',selection['changed']+selection['controls'],marks,pictures)
    alignment_sheets=sheets('alignment',selection['alignment'],marks,pictures)
    test_ids={r['id'] for r in marks.values() if r['split']=='test'}
    alignment=set(selection['alignment'])
    clock_rows=[r for r in clocks if r['mark'] in alignment]
    clock_disagree=[r for r in clock_rows if r['saved_pts'] is None or
                    abs(r['saved_pts']-r['decoded_clock'])>.5/marks[r['mark']]['fps']]
    (HERE/'alignment_clocks.json').write_text(json.dumps(clock_rows,indent=2)+'\n')
    overall=len(marks)
    remote=[r for r in inventories if r['source']=='remote']
    unreachable=sum(not r['readable'] for r in remote)
    lines=[
        '# Tire-contact timing round 2 — Gate A',
        '',
        'Coverage and label counts describe the fixed dataset. All performance numbers below are exploratory development results. '
        'The pilot scored the holdout once. This round has not scored it. The split still contains 122 development and 31 holdout videos.',
        '',
        '## Playback and crop coverage',
        '',
        f'Decoded the existing playback clips using zero-based frame indices. Of {len(remote)} marked videos without local clips, '
        f'{len(remote)-unreachable} were readable on HiPerGator. The inventory lists the original source archive separately from the playback path. '
        'Only extracted crops, audit stills and manifests were transferred. A mark counts as covered if at least one geometry-window crop exists.',
        '',
        '| Site | Split | Total marks | Before | After | Crop at click frame |',
        '| --- | --- | ---: | ---: | ---: | ---: |',
    ]
    exact={s['mark'] for s in combined if s['frame']==marks[s['mark']]['human_frame']}
    for (site,split),count in sorted(counts.items()):
        keys={k for k,r in marks.items() if (r['site'],r['split'])==(site,split)}
        lines.append(f'| {site} | {split} | {count} | {len(before&keys)} | {len(after&keys)} | {len(exact&keys)} |')
    lines.extend([
        f'| **Total** | | **{overall}** | **{len(before)}** | **{len(after)}** | **{len(exact)}** |',
        '',
        '[Playback inventory](playback_inventory.csv) · [Crop sample manifest](crop_samples.json)',
        '',
        f'Alignment sample: {len(clock_rows)} of {len(alignment)} requested development frames decoded. '
        f'{len(clock_disagree)} decoded timestamps differed from the saved timestamp by more than half a frame or lacked a saved timestamp. '
        'Visual inspection found clear front-tire examples, including marks #174 and #139. '
        'At marks #0 and #109 the relevant area is clipped at the left edge, and #12 has headlight glare. '
        'For these cases the playback index agrees with saved PTS, while the precise contact position remains uncertain.',
        '',
        f'{overall-len(after)} marks still lack a geometry-window crop. '
        'Available playback alone cannot recover a crop when the track lacks a supported box sequence or crossing anchor.',
        '',
        ' · '.join(f'[Alignment sheet {i+1}]({path})' for i,path in enumerate(alignment_sheets)),
        '',
        '## Stored and coordinate-assigned line IDs',
        '',
        f'The audit shows {len(selection["changed"])} changed marks and {len(selection["controls"])} unchanged controls. '
        f'{sum(k in pictures for k in selection["changed"]+selection["controls"])} audit frames decoded. '
        'Both timing lines and the saved click are overlaid. The assignment rule stays frozen pending review.',
        '',
        '| Site | Changed / total |',
        '| --- | ---: |',
    ])
    for site in sorted({r['site'] for r in clusters}):
        group=[r for r in clusters if r['site']==site]
        lines.append(f'| {site} | {sum(r["line"]!=r["stored_line"] for r in group)} / {len(group)} |')
    lines.extend(['','| Estimated direction | Changed / total |','| --- | ---: |'])
    for direction in sorted({r['travel'] for r in clusters}):
        group=[r for r in clusters if r['travel']==direction]
        lines.append(f'| {direction} | {sum(r["line"]!=r["stored_line"] for r in group)} / {len(group)} |')
    affected=Counter(r['video'] for r in clusters if r['line']!=r['stored_line'])
    reverse=[r for r in clusters if r['line']!=r['stored_line']]
    directions={r['travel'] for r in reverse}
    if len(directions)==1:
        lines.extend(['',f'All {len(reverse)} changes are in the **{next(iter(directions))}** direction. '
                      'This pattern is consistent with click order being stored as line order for some reverse-direction riders.'])
    lines.extend(['', f'Changes appear across {len(affected)} videos. The largest counts are '+
                  ', '.join(f'`{v}` ({n})' for v,n in affected.most_common(5))+'.',
                  '', ' · '.join(f'[Line audit sheet {i+1}]({path})' for i,path in enumerate(audit_sheets)),
                  '', '[Per-mark assignment audit](line_assignment_audit.csv)',
                  '', '## Exploratory development baseline comparison', '',
                  '| Method | Predicted marks | Signed frame bias | Frame MAE (95% video bootstrap CI) | Within ±2 | Rider pairs | Speed MAE (95% video bootstrap CI) |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |'])
    for key,label in [('stored','Stored line'),('assigned','Coordinate line'),('common_stored','Stored line, common marks'),
                      ('common_assigned','Coordinate line, common marks'),('global_shift','Global time shift'),
                      ('site_shift','Per-site time shift'),('direction_shift','Travel-direction point shift')]:
        stats=report[key]
        frame,speed=stats['frames'],stats['speed']
        def mae(group,ci):
            if not group['n']:
                return '—'
            return f'{group["mae"]:.2f} [{ci[0]:.2f}, {ci[1]:.2f}]'
        lines.append(f'| {label} | {frame["n"]}/{frame["eligible"]} | {frame["bias"]:.2f} | '
                     f'{mae(frame,stats["frame_mae_ci"])} | {frame["within_2"]:.1%} | {speed["n"]} | '
                     f'{mae(speed,stats["speed_mae_ci"])} |')
    fit=report['frozen_development_fit']
    lines.extend(['',f'The full development fit subtracts {fit["global_frames"]:.2f} frames globally. '
                  f'The fitted direction shift uses {fit["box_width_fraction"]:.0%} of box width along travel. '
                  'The shift rows above use out-of-fold predictions. Intervals resample videos with all their marks and riders.',
                  '', 'The global shift nearly removed signed timing bias. Applying the same shift to both crossings leaves the time between them essentially unchanged. '
                  'The direction-aware point shift improved both timing and speed agreement in development. The number of predicted riders varies by method.',
                  '', '[Baseline metrics and frozen parameters](development_baselines.json)',
                  '', '## Limitations and gate',
                  '', f'{len(test_ids)} saved marks belong to holdout videos. Their coverage may be reported here. '
                  'Their crossing errors are reserved for the final evaluation. Rithika confirmed that she marked the crossings '
                  'independently without seeing automatic predictions. The experiment covers three camera sites and annotated crossings, and repeat reviewer speed measurements are unavailable.',
                  '', 'Gate A preceded retraining and the final holdout evaluation. The later physical-ID standardization is recorded in the round 2 results.'])
    (HERE/'GATE_A.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
