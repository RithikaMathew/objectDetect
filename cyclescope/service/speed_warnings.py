"""Advisory checks shared by review and the saved-state sweep."""
import math

MIN_MPH, MAX_MPH = 3, 35
SMALL_ELAPSED_S = .10


def physical_line(point, gate):
    if not gate or not point:
        return None
    x, y = point
    distances = []
    for (ax, ay), (bx, by) in gate.get('lines', ()):
        span = math.hypot(bx - ax, by - ay)
        if not span:
            return None
        distances.append(abs((bx - ax)*(y - ay) - (by - ay)*(x - ax))/span)
    if len(distances) != 2 or min(distances) > 28 or abs(distances[0] - distances[1]) < 6:
        return None
    return distances.index(min(distances))


def elapsed_time(first, second, meta):
    pts = meta.get('frame_timestamps_s') or []
    def time_at(frame):
        if not (0 <= frame <= len(pts)-1):
            return None
        left, right = math.floor(frame), math.ceil(frame)
        a, b = pts[left], pts[right]
        if not all(isinstance(t, (int,float)) and math.isfinite(t) for t in (a,b)):
            return None
        return a + (frame-left)*(b-a)
    a, b = time_at(first), time_at(second)
    if a is not None and b is not None and (a != b or first == second):
        return abs(a-b), 'playback PTS'
    fps = meta.get('fps')
    return (abs(first-second)/fps, 'saved FPS') if fps and fps > 0 else (None, 'unavailable')


def assess(contacts, meta, gate, saved_mph=None):
    issues = []
    elapsed = mph = None
    clock = None
    first, second = (contacts.get(k) for k in ('0_crossing','1_crossing'))
    if first and second:
        a, b = (physical_line(c.get('point'), gate) for c in (first,second))
        if a is not None and a == b:
            issues.append(dict(code='same_physical_line',message='Both clicks are on the same physical timing line.'))
        elapsed, clock = elapsed_time(first['frame'],second['frame'],meta)
        if elapsed == 0:
            issues.append(dict(code='zero_elapsed',message='Both crossings have the same time.'))
        elif elapsed is not None and elapsed < SMALL_ELAPSED_S:
            issues.append(dict(code='short_elapsed',message=f'Only {elapsed:.3f} s elapsed between crossings.'))
        distance = (gate or {}).get('distance_feet')
        if distance and elapsed:
            mph = distance*3600/(5280*elapsed)
            if mph < MIN_MPH or mph > MAX_MPH:
                issues.append(dict(code='pair_speed_outside_range',message=f'The clicks imply {mph:.1f} mph, outside the 3–35 mph review range.'))
    if isinstance(saved_mph,(int,float)) and math.isfinite(saved_mph) and (saved_mph < MIN_MPH or saved_mph > MAX_MPH):
        issues.append(dict(code='saved_speed_outside_range',message=f'The saved speed is {saved_mph:.1f} mph, outside the 3–35 mph review range.'))
    return dict(issues=issues, pair_elapsed_s=elapsed, pair_mph=mph, clock=clock)


def for_track(state, track, gate):
    if track.get('cls')!='cyclist':
        return []
    override = state.get('speed_overrides', {}).get(str(track['id']), {})
    if not track.get('speed_contacts') and not override:
        return []
    return assess(track.get('speed_contacts', {}), state.get('meta') or {}, gate, override.get('mph'))['issues']
