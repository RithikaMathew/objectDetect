"""Explicit opt-in image-space scope. Does not establish physical calibration."""
import math
import cv2
import numpy as np

DEFAULT_TYPES=('cyclist_vehicle','person_vehicle')
PAIR_TYPES=(*DEFAULT_TYPES,'cyclist_cyclist','cyclist_person')
VEHICLES={'car','bus','truck','vehicle','other_vehicle'}


def pair_type(a,b):
    if a in ('cyclist','person') and b in VEHICLES:return a+'_vehicle'
    if a=='cyclist' and b=='cyclist':return 'cyclist_cyclist'
    if {a,b}=={'cyclist','person'}:return 'cyclist_person'
    return None


def validate_polygon(points,width,height):
    if points is None:return None
    if not 3<=len(points)<=32:raise ValueError('Outline 3–32 corners, or clear the conflict area')
    if any(len(p)!=2 or not all(math.isfinite(v) for v in p) or not (0<=p[0]<=width and 0<=p[1]<=height) for p in points):
        raise ValueError('Conflict-area corners must be finite image coordinates inside the video')
    poly=np.asarray(points,np.float32)
    if not cv2.isContourConvex(poly) or cv2.contourArea(poly)<1:
        raise ValueError('Use a convex outline with no crossed edges or inward corners')
    return poly


def effective_zone(strip,settings,width,height):
    poly=validate_polygon(settings.get('conflict_polygon_px'),width,height)
    if poly is None:return strip
    area,clipped=cv2.intersectConvexConvex(strip,poly)
    if area<1 or clipped is None:raise ValueError('Conflict area must overlap the yellow-line monitoring zone')
    return clipped.reshape(-1,2)


def review_zone(gate,settings,width,height):
    """Existing gate strip, or explicitly supplied unscaled image ROI. No fake gates."""
    from .pixel_interactions import zone_polygon
    if gate:return effective_zone(zone_polygon(gate['lines'],width,height),settings,width,height)
    polygon=validate_polygon(settings.get('conflict_polygon_px'),width,height)
    if polygon is None:return np.asarray([[0,0],[width,0],[width,height],[0,height]],np.float32)
    return polygon
