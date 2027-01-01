from pathlib import Path
import io,os,sys,re,json,zipfile,hashlib,math,base64,collections
from gerbonara import GerberFile
from shapely.geometry import Polygon,Point,LineString,MultiPolygon
from shapely.ops import unary_union
from PIL import Image
from shapely import affinity
import subprocess,numpy as np
ROOT=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError('Run without -O to enable checks')
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(Path(p).read_text(encoding='utf8'))
project=ROOT/'eda'/'NEXUS-B220-1p6mm.epro2'
package=ROOT/'fabrication'/'NEXUS-B220-R2-1p6mm-COLOR.zip'
with zipfile.ZipFile(project) as z:
 assert z.testzip() is None
 source=z.read('NEXUS-B220-1p6mm.epru')

 assert json.loads(z.read('project2.json'))['title']=='NEXUS-B220-1p6mm'
rows=collections.defaultdict(list);bids=[];active=None
for s in source.decode('utf8').splitlines():
 if not s:continue
 k,r=s.removesuffix('|').split('||',1)
 if not r:continue
 k,r=json.loads(k),json.loads(r);typ=k['type']
 if typ=='DOCHEAD':
  active=r['docType']
  if active=='BOARD':bids.append(r['uuid'])
 rows[typ].append((active,k,r))
assert len(bids)==1
assert len(rows['D3_ATTRIBUTE'])==1 and rows['D3_ATTRIBUTE'][0][2]['silkTechnology']=='colorSilk'
assert len(rows['OBJ'])==len(rows['BLOB'])==2
assert [r['board'] for domain,k,r in rows['META'] if domain=='PCB']==bids
assert len(rows['POLY'])==1 and len(rows['FILL'])==103
assert not rows['VIA'] and not rows['PAD'] and not rows['COMPONENT']
actualstack=sum(r['thickness'] for _,k,r in rows['LAYER_PHYS'])*.0254
assert abs(actualstack-1.6)<.0001
assert len(rows['SILK_OPTS'])==2 and all(r['baseColor']=='#0B1623' for _,k,r in rows['SILK_OPTS'])
assert all(r['boardColor']=='white' and r['sprayColor']=='gold' for _,k,r in rows['D3_ATTRIBUTE'])
assert len(rows['FILL'])==103
blobs={k['id']:r for _,k,r in rows['BLOB']}
layers={}
for dom,k,r in rows['OBJ']:
 assert dom=='PCB' and r['layerId'] in (3,4)
 lid=r['layerId'];nam='ART_'+('T' if lid==3 else 'B')+'.png'
 key=r['path'].split(':')[-1];blob=blobs[key];data=blob['content']
 assert hashlib.sha256(data.encode()).hexdigest()==key
 assert r['fileName']==nam==blob['filename'] and r['angle']==0 and r['mirror']==(lid==4)
 raw=base64.b64decode(data.split(',',1)[1],validate=True)
 assert raw==(ROOT/'assets'/nam).read_bytes() and len(raw)<2000000
 assert max(abs(a*.0254-t) for a,t in zip([r['startX'],r['startY'],r['width'],r['height']],[0,34.22,220,34.22]))<.0001
 im=Image.open(io.BytesIO(raw));assert im.size==(5940,924) and im.mode=='RGBA'
 pix=np.asarray(im)
 assert pix[round(15.685*27),round(106.13*27),3]==0
 assert pix[round(24*27),round(52*27),3]==255
 assert pix[round(14.2*27),round(178*27),3]==255
 layers[lid]=dict(hash=key,bytes=len(raw),size=im.size,dpi=round(25.4*im.width/220,1))
assert len(layers)==2 and layers[3]['hash']!=layers[4]['hash']
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
 assert all('/' not in n and '\\' not in n for n in z.namelist())
 files={Path(n).suffix.upper()[1:]:z.read(n) for n in z.namelist()}
 counts={n:len(z.read(n)) for n in z.namelist()}
assert all(k in files for k in ['GKO','GTL','GBL','GTS','GBS','FCBM','FCBO','FCTS','FCBS','GTO','GBO'])
assert not any(k in files for k in ['DRL','XLN','TXTDRL','EPRU','EPRJ3','EPRO2','SVG','PNG'])
assert len(files['FCBO'])>2000 and len(files['FCBM'])>2000
# Color files remain proprietary. Verify the native exporter actually included both payload lengths.
for ext,lid in [('FCTS',3),('FCBS',4)]:
 amount=len(files[ext]);raw64=(layers[lid]['bytes']+2)//3*4
 assert 11000<amount-raw64<18000,(amount,raw64)
assert abs((len(files['FCTS'])-len(files['FCBS']))-((layers[3]['bytes']+2)//3*4-(layers[4]['bytes']+2)//3*4))<110
def gerb(ext):
 d=files[ext].decode('ascii')
 assert '%MOMM*%' in d and d.strip().endswith('M02*')
 return GerberFile.from_string(d).objects
def xy(o):return (o.x1,o.y1)
def end(o):return (o.x2,o.y2)
oo=gerb('GKO');mark=gerb('FCBM')
assert [type(x).__name__ for x in oo]==['Line']*165+['Arc']*2
assert all(x.polarity_dark for x in oo)
for i,o in enumerate(oo[:-2]):
 q=mark[i]
 assert xy(q)==xy(o) and end(q)==end(o)
assert len(mark)==len(oo)-2+3 and all(type(f).__name__=='Flash' and abs(f.aperture.diameter-.508)<.0001 for f in mark[-3:])
for seq in [oo[:-2],oo[-2:]]:
 for x,y in zip(seq,seq[1:]+seq[:1]):assert math.dist(end(x),xy(y))<1e-4
outer=Polygon([xy(q) for q in oo[:-2]]);assert outer.is_valid
assert max(abs(a-b) for a,b in zip(outer.bounds,[0,0,220,34.22]))<.005
arcs=oo[-2:]
center=arcs[0].x1+arcs[0].cx,arcs[0].y1+arcs[0].cy
r=math.dist(center,xy(arcs[0]))
assert all(math.dist(center,(o.x1+o.cx,o.y1+o.cy))<1e-4 for o in arcs)
assert all(not o.clockwise and abs(o.cy)<.0001 for o in arcs) and abs(r*2-19.14815)<.001
assert math.dist(center,(106.12963,18.53481))<.0003
ring=Point(*center).buffer(r,quad_segs=420);board=outer.difference(ring)
assert board.is_valid and len(board.interiors)==1 and board.geom_type=='Polygon'
web=outer.exterior.distance(ring);assert web>4.1
expected=js(ROOT/'assets'/'shape.json')
def flip(outline):return [(x,34.22-y) for x,y in outline]
assert outer.hausdorff_distance(Polygon(flip(expected['points'])))<.0001
def poly(e):
 obs=gerb(e)
 assert all(type(g).__name__=='Region' and g.polarity_dark and not any(g.arc_centers) for g in obs)
 parts=[Polygon(g.outline) for g in obs]
 assert all(p.is_valid for p in parts)
 return parts
copper=poly('GTL');assert len(copper)==2
assert unary_union(copper).equals(unary_union(poly('GBL')))
cu=unary_union(copper)
assert cu.is_valid and board.contains(cu)
edge=board.boundary.distance(cu);split=copper[0].distance(copper[1])
holeCu=cu.distance(ring)
assert edge>.75 and split>.37 and holeCu>.77
assert cu.hausdorff_distance(unary_union([Polygon(flip(a)) for a in expected['parts']]))<.0002
def pads(k):
 obs=gerb(k)
 assert len(obs)==46 and all(type(q).__name__=='Flash' and q.polarity_dark for q in obs)
 return [(q.x,q.y,q.aperture.diameter/2) for q in obs]
openings=pads('GTS')
assert openings==pads('GBS')
assert sum(abs(math.dist(center,(x,y))-29.8*220/540)<.005 for x,y,r0 in openings)==33
assert max(math.dist((x,y),(tx,34.22-ty)) for (x,y,rd),(tx,ty,tr) in zip(openings,expected['gold']))<.0001
assert max(abs(rd-tr) for (x,y,rd),(tx,ty,tr) in zip(openings,expected['gold']))<.003
discs=[Point(x,y).buffer(d,quad_segs=90) for x,y,d in openings]
marg=min(cu.boundary.distance(q) for q in discs)
assert all(cu.contains(p) for p in discs) and marg>.30
maskgap=min(a.distance(b) for i,a in enumerate(discs) for b in discs[:i]);assert maskgap>.42
marks=poly('GTO');assert len(marks)==3 and unary_union(marks).equals(unary_union(poly('GBO')))
assert all(board.contains(m) and min(m.distance(q) for q in discs)>.2 for m in marks)
parsed={'outer':list(outer.exterior.coords),'center':center,'radius':r,'copper':[list(a.exterior.coords) for a in copper],'metal':openings,'marks':[list(a.exterior.coords) for a in marks]}
assert json.loads(json.dumps(parsed))==js(ROOT/'assets'/'parsed_R2_13.json')
assert hashfile(package)==js(ROOT/'assets'/'CAM_geometry_check.json')['original']
assert len(files)==len(counts)==14
import sqlite3
db=project.with_suffix('.eprj2')
with sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True) as conn:
 assert conn.execute('pragma integrity_check').fetchone()==('ok',)
 assert conn.execute('select name from projects').fetchone()==(project.stem,)
 pcbs=json.loads(conn.execute('select structure from project_structures').fetchone()[0])['pcbs']
 assert [p['board'] for p in pcbs.values()]==bids
 assert conn.execute('select count(*) from history_data').fetchone()[0] == 1
print('R2 PASS | 14 fabrication files | 2 distinct 5940 x 924 prints | 46 mask openings per side')
print('Dimensions (mm)',outer.bounds[2:],'stack',round(actualstack,6),'hole',round(2*r,5),'web',round(web,5))
print('ZIP SHA-256',hashfile(package))
