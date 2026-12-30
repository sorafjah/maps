import glob,json,collections,lxml.etree as E,numpy as np,shapely,pickle
from shapely.geometry import Polygon,box
N={'b':'http://www.opengis.net/citygml/building/2.0','g':'http://www.opengis.net/gml','t':'http://www.opengis.net/citygml/transportation/2.0','c':'http://www.opengis.net/citygml/2.0'}
LAT0,LON0=34.66905,135.50130
A=box(-345,-300,465,262)
def ring(e):
    v=np.array(list(map(float,e.text.split()))).reshape(-1,3)
    return np.stack([(v[:,1]-LON0)*91560,v[:,2],(LAT0-v[:,0])*110940],1)[:-1]
def polys(e): 
    o=[]
    for p in e.iterfind('.//g:Polygon',N):
        o.append((ring(p.find('g:exterior//g:posList',N)),[ring(i) for i in p.iterfind('g:interior//g:posList',N)]))
    return o
B=[];T=[]
for f in sorted(glob.glob('gml/*bldg*')):
    for b in E.parse(f,E.XMLParser(huge_tree=True)).getroot().iterfind('.//b:Building',N):
        p=b.find('b:lod0FootPrint',N)
        if p is None: p=b.find('b:lod0RoofEdge',N)
        r=polys(p)[0]; P=Polygon(r[0][:,[0,2]],[h[:,[0,2]] for h in r[1]]).buffer(0)
        if not A.contains(P.representative_point()): continue
        tx=lambda n:(lambda q:q is not None and q.text or None)(b.find('b:'+n,N))
        d=dict(id=b.get('{%s}id'%N['g']),fp=P,h=float(tx('measuredHeight') or 0),fl=int(tx('storeysAboveGround') or 0),use=tx('usage'),l1=polys(b.find('b:lod1Solid',N)),l2=None)
        s=[(q.tag.split('}')[1],polys(q)) for q in b.iterfind('b:boundedBy/*',N)]
        if s: d['l2']=s
        B.append(d)
for f in glob.glob('gml/*tran*'):
    for r in E.parse(f,E.XMLParser(huge_tree=True)).getroot().iterfind('.//t:Road',N):
        fn=r.find('t:function',N)
        for x,h in polys(r):
            P=Polygon(x[:,[0,2]],[k[:,[0,2]] for k in h]).buffer(0)
            if P.intersects(A): T.append((fn.text if fn is not None else None,P.intersection(A)))
pickle.dump((B,T),open('ex.pkl','wb'))
print(len(B),sum(b['l2'] is not None for b in B),collections.Counter(b['use'] for b in B),collections.Counter(b['fl'] for b in B));print(len(T),collections.Counter(t[0] for t in T))
print('tris',sum(sum(len(p[0])-2 for k,ps in b['l2'] for p in ps) if b['l2'] else sum(len(p[0])-2 for p in b['l1']) for b in B))
print(collections.Counter(k for b in B if b['l2'] for k,_ in b['l2']))
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP
fig,a=plt.subplots(figsize=(20,14));cm=plt.cm.turbo
def dr(P,**k):
    for g in getattr(P,'geoms',[P]):
        if g.geom_type=='Polygon': a.add_patch(MP(np.array(g.exterior.coords),**k))
for f,P in T: dr(P,fc='#ccc',ec='#999',lw=.4)
for r in json.load(open('data/water.json')):
    g=shapely.from_wkt(r['wkt'])
    if r['class']=='river' and 'Polygon' in g.geom_type: dr(shapely.transform(g,lambda c:np.stack([(c[:,0]-LON0)*91560,(LAT0-c[:,1])*110940],1)),fc='#9cf')
for b in B: dr(b['fp'],fc=cm(min(b['h'],80)/80),ec='k',lw=.3)
for r in json.load(open('data/segment.json')):
    g=shapely.from_wkt(r['wkt']);c=shapely.get_coordinates(g);
    if r['class'] in('footway','pedestrian','steps','motorway'): a.plot((c[:,0]-LON0)*91560,(LAT0-c[:,1])*110940,lw=.9,color={'footway':'m','pedestrian':'r','steps':'lime','motorway':'k'}[r['class']])
a.set_xlim(-345,465);a.set_ylim(262,-300);a.set_aspect(1);plt.tight_layout();plt.savefig('ov.png',dpi=75)
