from pathlib import Path
import os, json,math,struct,base64,collections,hashlib,zipfile,re
import numpy as np
import shapely
from shapely.geometry import Point,Polygon
from shapely.geometry.polygon import orient
ROOT=Path(__file__).resolve().parent
from PIL import Image,ImageDraw
import io
def dump(o):return json.dumps(o,separators=(',',':'),ensure_ascii=False,allow_nan=False)
a=json.loads((ROOT/'assets'/'parsed_R2_13.json').read_text(encoding='utf8'))
build=ROOT/'build'
build.mkdir(exist_ok=True)
# The release model embeds the original two composited UV images.
# For new colour designs point this script at regenerated textures in build/uv_T.png and uv_B.png.
ref=(ROOT/'assets'/'NEXUS-B220-1p6mm.glb').read_bytes()
jsize=struct.unpack_from('<I',ref,12)[0]
data_doc=json.loads(ref[20:20+jsize])
def texture(t,i):
 p=build/('uv_'+t+'.png')
 if p.exists():return p.read_bytes()
 view=data_doc['bufferViews'][data_doc['images'][i]['bufferView']]
 off=28+jsize+view.get('byteOffset',0)
 return ref[off:off+view['byteLength']]
def circle(x,y,r,n):
 return [(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n))for i in range(n)]
outer=orient(Polygon(a['outer'],[circle(*a['center'],a['radius'],192)]),sign=1)
dots=[circle(x,y,r,40) for x,y,r in a['metal']]
face=orient(Polygon(outer.exterior,[*list(outer.interiors),*dots]),sign=1)
assert face.is_valid and len(face.interiors)==47
def tri2(poly):
 pieces=shapely.constrained_delaunay_triangles(poly)
 assert abs(sum(x.area for x in pieces.geoms)-poly.area)<1.e-6
 return [list(orient(f,sign=1).exterior.coords)[:-1] for f in pieces.geoms]
def coords(line):return [(float(x),float(y)) for x,y in list(line.coords)[:-1]]
# Same millimetre coordinates and triangulation are used for the in-chat viewer.
outline=coords(outer.exterior);cut=coords(outer.interiors[0]);v=outline+cut;look={p:i for i,p in enumerate(v)}
lite={'p':[[round(x,5),round(y,5)] for x,y in v],'n':len(outline),
 't':[look[p] for f in tri2(outer) for p in f],'g':[[round(k,5) for k in v] for v in a['metal']],'c':[round(x,5) for x in a['center']]}
(build/'panel.json').write_text(dump(lite),encoding='utf8')
mat=[dict(name='Front / UV print',pbrMetallicRoughness={'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.65}),
     dict(name='Back / UV print',pbrMetallicRoughness={'baseColorTexture':{'index':1},'metallicFactor':0,'roughnessFactor':.65})]
for name,color,metallic,rough in [('Routed FR-4 · illustrative',[.57,.43,.24,1],.0,.84),('White solder mask',[.88,.9,.9,1],.0,.66),('ENIG',[1,.636,.22,1],.81,.31)]:
 mat.append(dict(name=name,pbrMetallicRoughness={'baseColorFactor':color,'metallicFactor':metallic,'roughnessFactor':rough}))
doc={'asset':{'version':'2.0','generator':'B220 · Gerber overlay and CAD mesh'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Reshape B220 · 1.60 mm'}],
 'meshes':[{'name':'B220 / single board','primitives':[]}],'bufferViews':[],'accessors':[],'materials':mat,
 'samplers':[{'magFilter':9729,'minFilter':9729,'wrapS':33071,'wrapT':33071}],'textures':[],'images':[]}
blob=bytearray()
def view(data,target=None):
 while len(blob)%4:blob.append(0)
 meta=dict(byteOffset=len(blob),byteLength=len(data),buffer=0)
 if target is not None:meta['target']=target
 doc['bufferViews'].append(meta);blob.extend(data)
 return len(doc['bufferViews'])-1
def accessor(arr,typ,indices=False,bounds=False):
 x=np.array(arr,dtype='<u2' if indices else '<f4')
 assert np.isfinite(x).all()
 obj=dict(bufferView=view(x.tobytes(),34963 if indices else 34962),componentType=5123 if indices else 5126,count=len(x),type=typ)
 if bounds:obj.update(min=x.min(axis=0).tolist(),max=x.max(axis=0).tolist())
 doc['accessors'].append(obj);return len(doc['accessors'])-1
for i,t in enumerate('TB'):
 data=texture(t,i)
 assert data.startswith(b'\x89PNG') and struct.unpack('>2I',data[16:24])==(5940,924)
 doc['images'].append(dict(name='PCB '+t,bufferView=view(data),mimeType='image/png'))
 doc['textures'].append(dict(sampler=0,source=i))
meshes=[[] for m in mat]
flat=tri2(face)
def plane(material,xyz,sig=1):
 meshes[material].append((xyz if sig>0 else xyz[::-1],(0.,0.,float(sig))))
def wall(ring,z0,z1,m):
 for i,(x,y) in enumerate(ring):
  X,Y=ring[(i+1)%len(ring)]
  dx,dy=X-x,Y-y;length=math.hypot(dx,dy)
  if length<1.e-8:continue
  norm=(dy/length,-dx/length,0)
  p,q,r,s=(x,y,z0),(X,Y,z0),(X,Y,z1),(x,y,z1)
  meshes[m].extend([((p,q,r),norm),((p,r,s),norm)])
for i,sg in enumerate([1,-1]):
 for triangle in flat:plane(i,[(x,y,sg*.8) for x,y in triangle],sg)
 for (x,y,r),poly in zip(a['metal'],dots):
  z=sg*.79
  for j,(x1,y1) in enumerate(poly):
   x2,y2=poly[(j+1)%len(poly)]
   plane(4,[(x,y,z),(x1,y1,z),(x2,y2,z)],sg)
  wall(poly[::-1],min(z,sg*.80),max(z,sg*.80),3)
for r in [outline,cut]:
 wall(r,-.79,.79,2);wall(r,.79,.80,3);wall(r,-.80,-.79,3)
edges=collections.Counter();vol=0;tris=0
for m,rows in enumerate(meshes):
 pos=[];norm=[];uv=[];indices=[];keys={}
 for xyz,normal in rows:
  tris+=1
  vv=np.array(xyz)
  assert np.dot(np.cross(vv[1]-vv[0],vv[2]-vv[0]),normal)>1.e-11
  vol+=np.dot(vv[0],np.cross(vv[1],vv[2]))/6
  for i,p in enumerate(xyz):
   edges[(p,xyz[(i+1)%3])]+=1
   x,y,z=p;key=(p,normal)
   if key not in keys:
    keys[key]=len(pos);pos.append(((x-110)/1000,(y-17.11)/1000,z/1000));norm.append(normal)
    if m<2:uv.append((x/220,1-y/34.22))
   indices.append(keys[key])
 assert len(pos)<65535
 attributes={'POSITION':accessor(pos,'VEC3',bounds=True),'NORMAL':accessor(norm,'VEC3')}
 if m<2:attributes['TEXCOORD_0']=accessor(uv,'VEC2')
 doc['meshes'][0]['primitives'].append(dict(attributes=attributes,indices=accessor(indices,'SCALAR',True),material=m,mode=4))
bad=[(p,q) for (p,q),c in edges.items() if c!=1 or edges.get((q,p))!=1]
assert not bad,bad[:3]
nom=outer.area*1.6-(outer.area-face.area)*.02
assert abs(vol-nom)<.0001
while len(blob)%4:blob.append(0)
doc['buffers']=[{'byteLength':len(blob)}]
j=dump(doc).encode('utf8');j+=b' '*((-len(j))%4)
glb=struct.pack('<4sII',b'glTF',2,28+len(j)+len(blob))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\x00')+blob
out=build/'NEXUS-B220-1p6mm.glb';out.write_bytes(glb)
print(out.name, 'triangles', tris, 'unpaired edges',len(bad),'volume mm3',round(vol,5))
print('SHA-256',hashlib.sha256(glb).hexdigest(),'matches reference:',glb==ref)
