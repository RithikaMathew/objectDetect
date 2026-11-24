"""Read-only adapter for the supplied WGS84 PointZ/DBF study-site inventory."""
import datetime
import hashlib
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
BASENAME = 'miovision_locations_09302024/miovision_locations_09302024'
LABELS = dict(zip(
    'Name ID Street_Nam Path_Name Street_Cha AADT Lanes Posted_Spe Bike_Facil Complete_S Context_Cl BLTS Equity_Ana Total_Traf Most_Recen Total_Pede Ped_Mode_S Total_Bicy Bike_Mode_ Bicyclists Bicyclis_1 Bicyclis_2 Bicyclis_3 F__Night Roadway_Ni Overtaking Overtaki_1 F_I_Overta Day_Overta Daytime_F_ Night_Over Night_time'.split(),
    ['Name','Site ID','Street name','Path name','Street characteristics','AADT','Lanes','Posted speed (source unit unspecified)','Bike facility code','Complete sidewalks?','Context class','BLTS','Equity analysis area','Total traffic (source definition)','Most recent count date','Total pedestrians','Pedestrian mode share','Total bicyclists','Bicycle mode share','Bicyclists on sidewalk / path','Bicyclists on roadway (with)','Bicyclists percent roadway','Bicyclists at night','Night share','Roadway night','Overtaking analysis','Overtaking crashes','F&I overtaking (estimated)','Day overtaking crashes (estimated)','Daytime F&I overtaking (estimated)','Night overtaking crashes (estimated)','Night-time F&I overtaking (estimated)']))


def read_inventory(root=ROOT):
    base = Path(root) / BASENAME
    if not base.with_suffix('.dbf').exists():
        return {'status':'unavailable','sites':[], 'message':'The supplied GIS study-site bundle is not installed.'}
    try:
        dbf = base.with_suffix('.dbf').read_bytes()
        n, header, length = struct.unpack_from('<IHH', dbf, 4)
        fields = []
        at = 32
        while at < header and dbf[at] != 13:
            desc = dbf[at:at+32]
            name = desc[:11].split(b'\0')[0].decode('ascii')
            fields.append(dict(name=name,label=LABELS.get(name,name),type=chr(desc[11]),width=desc[16],decimals=desc[17]))
            at += 32
        if at >= header or sum(f['width'] for f in fields)+1 != length or len(dbf) < header+n*length:
            raise ValueError('Invalid DBF layout')
        shp = base.with_suffix('.shp').read_bytes()
        if struct.unpack_from('>i',shp)[0] != 9994 or struct.unpack_from('>i',shp,24)[0]*2 != len(shp) or struct.unpack_from('<i',shp,32)[0] != 11:
            raise ValueError('Expected a complete PointZ shapefile')
        shapes=[]; at=100
        while at < len(shp):
            number, words=struct.unpack_from('>ii',shp,at)
            end=at+8+words*2
            if words < 2 or end > len(shp) or number != len(shapes)+1:
                raise ValueError('Invalid shape record')
            typ=struct.unpack_from('<i',shp,at+8)[0]
            if typ == 0:
                shapes.append(None)
            elif typ == 11 and words*2 >= 28:
                x,y,z=struct.unpack_from('<3d',shp,at+12)
                if not all(math.isfinite(v) for v in (x,y,z)) or not (-180<=x<=180 and -90<=y<=90):
                    raise ValueError('Invalid geographic coordinates')
                shapes.append(dict(longitude=x,latitude=y,source_z=z))
            else:
                raise ValueError('Unexpected geometry')
            at=end
        if len(shapes)!=n:raise ValueError('Shape/attribute record counts differ')
        rows=[]
        for i in range(n):
            rec=dbf[header+i*length:header+(i+1)*length]
            if rec[:1]==b'*':continue
            values={}; offset=1
            for f in fields:
                raw=rec[offset:offset+f['width']].decode('utf-8').strip(); offset+=f['width']
                value=raw or None
                if raw and f['type'] in ('N','F'):
                    value=float(raw) if f['decimals'] else int(raw)
                    if not math.isfinite(value):raise ValueError('Nonfinite attribute')
                if raw and f['type']=='D':value=datetime.datetime.strptime(raw,'%Y%m%d').date().isoformat()
                values[f['name']]=value
            flags=[]
            if not values['Name']:flags.append('Unnamed source record; excluded from named-site totals.')
            if not values['Most_Recen']:flags.append('Count date unknown; zero counts are not verified absence.')
            if values['Total_Bicy'] != (values['Bicyclists'] or 0)+(values['Bicyclis_1'] or 0):
                flags.append('Reported facility components do not sum to total; roadway field covers “with” direction. Original values retained.')
            if 'incomplete sidewalk' in (values['Street_Cha'] or '').lower() and values['Complete_S']=='Y':
                flags.append('Sidewalk description conflicts with complete-sidewalk flag.')
            rows.append(dict(attributes=values,coordinates=shapes[i],flags=flags))
        sites=[r for r in rows if r['attributes']['Name']]
        years={}
        for r in sites:
            year=(r['attributes']['Most_Recen'] or 'Unknown')[:4] if r['attributes']['Most_Recen'] else 'Unknown'
            years[year]=years.get(year,0)+1
        sources=[]
        for path in sorted(base.parent.glob(base.name+'.*')):
            sources.append(dict(path=str(path.relative_to(root)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        return dict(status='available',sites=sites,records=rows,fields=fields,record_count=n,named_sites=len(sites),count_years=years,sources=sources,crs='WGS84 longitude / latitude (EPSG:4326); source Z values are not measured elevation')
    except (ValueError,IndexError,struct.error,UnicodeError) as exc:
        return dict(status='invalid',sites=[],message=f'Study-site source could not be validated: {exc}')
