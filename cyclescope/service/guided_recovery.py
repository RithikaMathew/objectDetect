"""Read stored review-only recovery without replacing atomic method results."""
import json

from . import speed_method_jobs, speed_methods
from .speed_registry import ATOMIC


def review(folder,state,track,gate,baseline):
    if not speed_method_jobs.can_run(state,track,gate):
        return {}
    path=folder/'speed-method-cache'/f"{track['id']}-guided-review.json"
    if not path.is_file():
        return {}
    data=json.loads(path.read_text())
    artifacts=speed_method_jobs.versions()
    if artifacts is None:
        return {}
    key,_=speed_method_jobs.key_and_path(folder,state,track,gate,artifacts)
    if data.get('prior_sha256')!=key:
        return {}
    methods={m['id']:m for m in baseline['methods']}
    order=speed_methods.physical_order(gate['lines'])
    manual={str(p['line']):p['frame'] for p in methods['manual']['crossings']}
    results={}
    for method in ATOMIC:
        if method not in methods or methods[method]['mph'] is not None:
            continue
        saved={str(p['line']):p for p in methods[method]['crossings']}
        automatic=data.get('recovered',{}).get(method,{})
        assisted=data.get('assisted',{}).get(method,{})
        assisted={k:v for k,v in assisted.items() if v.get('center')==manual.get(k)}
        variants={}
        for mode,new in [('automatic',automatic),('assisted',automatic|assisted)]:
            if not new or mode=='assisted' and not assisted:
                continue
            proposals=new|saved
            points=[{**p,'line':int(number),'slot':order[int(number)-1]}
                    for number,p in proposals.items() if number not in saved]
            if not points:
                continue
            _,mph,clock=speed_methods.pair_clock(list(proposals.values()),state['meta'],gate.get('distance_feet'))
            variants[mode]=dict(crossings=points,mph=mph,clock=clock)
        if variants:
            results[method]=variants
    return results
