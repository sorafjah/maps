# まわりの町（町の外側 約700m）を軽い形で作る。入力：ex2.pkl（PLATEAU）、dem2.npy（地理院）、data2/*.json（OSM）、町の town.bin.gz（ふちの高さを合わせる）
# 使い方：python3 around.py <作業フォルダ> <town フォルダ>
import pickle,json,math,random,sys,gzip,collections,numpy as np,shapely
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from scipy.ndimage import gaussian_filter
import mapbox_earcut as earcut
W,OUT=sys.argv[1:3];rnd=random.Random(11)
B,T=pickle.load(open(W+'/ex2.pkl','rb'));LAT0,LON0=34.66905,135.50130
X0,Z0,X1,Z1=-345,-300,465,262;A=box(X0,Z0,X1,Z1);O=box(X0-700,Z0-700,X1+700,Z1+700);RING=O.difference(A)
P2=lambda w:shapely.transform(shapely.from_wkt(w),lambda c:np.stack([(c[:,0]-LON0)*91560,(LAT0-c[:,1])*110940],1))
J=lambda f:json.load(open(f'{W}/data2/{f}.json'));name=lambda r:(r.get('names') or {}).get('primary')
L=dict(grid=0,ribbon=1,glass=2,zakkyo=3,apart=4,hotel=5,panel=6,brick=7,blank=8,siding=9,roof=10,roof2=11,house=12,asphalt=17,walk=18,ped=19,deck=20,lot=21,quay=22,leaf=24,metal=25)
WATER=.5;LOW=1.3;UP=2.3
dout=lambda x,z:math.hypot(max(X0-x,0,x-X1),max(Z0-z,0,z-Z1))
# ---- 地面：遠くはなめらかな標高、町のふちでは町の地面にぴったり ----
H=np.load(W+'/dem2.npy');ok=~np.isnan(H);s=5;HS=gaussian_filter(np.nan_to_num(H),s)/np.maximum(gaussian_filter(ok.astype(float),s),1e-6)
meta=json.load(open(OUT+'/town.json'));buf=gzip.decompress(open(OUT+'/town.bin.gz','rb').read());g=meta['ground'];TG=np.frombuffer(buf,'<i2',g['nx']*g['nz'],meta['off'][2]).reshape(g['nz'],g['nx'])*.02
TG=TG.copy()
for i in range(g['nz']):                       # 川べりの低い所は、岸の道の高さで読みかえる
    if abs(Z0+i*2)<34: TG[i]=TG[(-36-Z0)//2]*(1-(Z0+i*2+36)/72)+TG[(36-Z0)//2]*((Z0+i*2+36)/72)
def bil(M,fx,fz):
    fx=min(max(fx,0),M.shape[1]-1.001);fz=min(max(fz,0),M.shape[0]-1.001);i=int(fz);j=int(fx);u=fx-j;v=fz-i
    return (M[i,j]*(1-u)+M[i,j+1]*u)*(1-v)+(M[i+1,j]*(1-u)+M[i+1,j+1]*u)*v
def ground(x,z):
    d=dout(x,z);t=min(1,d/90);t=t*t*(3-2*t);a=bil(TG,(x-X0)/2,(z-Z0)/2)
    return a if t==0 else a*(1-t)+max(2.6,bil(HS,(x+1100)/10,(z+1060)/10))*t
# ---- ため場 ----
tris=collections.defaultdict(list);pal={};CW=450
def tid(c):
    c=tuple(round(q,3) for q in c);return pal.setdefault(c,len(pal))
WHITE=tid((1,1,1));tally=collections.Counter();tag='?'
def emit(V,I,t=WHITE,at=None):
    x,z=at or (V[0][0],V[0][2]);tris[(int((x-X0+700)//CW),int((z-Z0+700)//CW))].append((t,V,I));tally[tag]+=len(I)//3
def geoms(g,mn=.3):
    for p in getattr(g,'geoms',[g]):
        if p.geom_type=='Polygon' and p.area>mn: yield shapely.geometry.polygon.orient(p,1)
        elif hasattr(p,'geoms'): yield from geoms(p,mn)
def tri2(P):
    r=[np.array(P.exterior.coords)[:-1]]+[np.array(i.coords)[:-1] for i in P.interiors];v=np.concatenate(r);return v,earcut.triangulate_float64(v,np.cumsum([len(q) for q in r]).astype(np.uint32)).reshape(-1,3)
def flat(q,layer,yf,scale,dy=0,sh=0,t=WHITE,down=False):
    v,tr=tri2(q);b=q.bounds;ox=round(b[0]/scale/8)*8*scale;oz=round(b[1]/scale/8)*8*scale
    V=[(x,yf(x,z)+dy,z,0,-1 if down else 1,0,(x-ox)/scale,(z-oz)/scale,layer,0,0,sh) for x,z in v];I=[]
    for a,b_,c in tr:
        A_,B_,C=v[a],v[b_],v[c]
        if ((B_[0]-A_[0])*(C[1]-A_[1])-(B_[1]-A_[1])*(C[0]-A_[0])>0)!=down: b_,c=c,b_
        I+=[a,b_,c]
    emit(V,I,t,(q.centroid.x,q.centroid.y))
# 近くは細かく、遠くはあらいます目
gridc=[]
for x in np.arange(X0-720,X1+720,120):
    for z in np.arange(Z0-720,Z1+720,120):
        q=box(x,z,x+120,z+120)
        if q.distance(A)<100: gridc+=[box(x+i*20,z+j*20,x+i*20+20,z+j*20+20) for i in range(6) for j in range(6)] if q.distance(A)<1 else [box(x+i*40,z+j*40,x+i*40+40,z+j*40+40) for i in range(3) for j in range(3)]
        else: gridc.append(q)
gt=STRtree(gridc)
def surf(g,layer,yf,scale=8,dy=0,sh=0,split=True):
    for p in geoms(g):
        if not split: flat(p,layer,yf,scale,dy,sh);continue
        for k in gt.query(p):
            for q in geoms(p.intersection(gridc[k])): flat(q,layer,yf,scale,dy,sh)
def quad(p,uv,info,t=WHITE):
    p=np.array(p,float);n=np.cross(p[1]-p[0],p[3]-p[0]);l=np.linalg.norm(n)
    if l<1e-6: return
    n=n/l;emit([(*q,*n,*w,*info) for q,w in zip(p,uv)],[0,1,2,0,2,3],t)
def vwall(a,b,y0,ya,yb,layer,us=4):
    l=math.dist(a,b)
    if l>.05: quad([(a[0],y0,a[1]),(b[0],y0,b[1]),(b[0],yb,b[1]),(a[0],ya,a[1])],[(0,y0/us),(l/us,y0/us),(l/us,yb/us),(0,ya/us)],(layer,0,0,0))
def edge(P,lo,hi,layer,cut=30,near=None):
    for p in geoms(P):
        for ri in [p.exterior]+list(p.interiors):
            c=list(shapely.segmentize(ri,cut).coords)
            for a,b in zip(c,c[1:]):
                m=((a[0]+b[0])/2,(a[1]+b[1])/2)
                if abs(m[0]-X0)<.1 or abs(m[0]-X1)<.1 or not INO.contains(Point(m)) or (near is not None and near.distance(Point(m))>.3): continue
                vwall(a,b,lo,hi(*a),hi(*b),layer)
INO=shapely.prepared.prep(O.buffer(-1))
# ---- 道と川 ----
seg=[(r,P2(r['wkt'])) for r in J('segment')]
rivs=[(name(r),P2(r['wkt'])) for r in J('water') if r['class']=='river' and 'POLYGON' in r['wkt']]
river=unary_union([g for _,g in rivs]).intersection(RING).simplify(.3);dob=[g for n,g in rivs if n=='道頓堀川'][0].intersection(RING).simplify(.3)
bu=unary_union([b[0] for b in B if b[0].distance(river)<20])
corr=dob.buffer(11,join_style=2).intersection(RING).difference(river).difference(bu.buffer(.3,join_style=2)).buffer(-.6,join_style=2).buffer(.6,join_style=2).simplify(.3)
corr=corr.intersection(box(X0-420,-400,X1+420,400))
road=unary_union(T).buffer(.05,join_style=2).simplify(.5).intersection(RING)
land=RING.difference(unary_union([river,corr]).buffer(.01));R=road.intersection(land)
near=A.buffer(140,join_style=2)
inner=R.buffer(-2.6,join_style=2).buffer(-1,join_style=2).buffer(1,quad_segs=1).simplify(.4);wide=inner.buffer(2.9,quad_segs=1)
walk=R.intersection(wide).difference(inner).intersection(near).buffer(-.05).simplify(.3);asph=R.difference(walk).simplify(.25)
tag='道';surf(asph,L['asphalt'],ground);surf(walk,L['walk'],ground,6)
tag='空き地';surf(land.difference(unary_union([asph,walk])).simplify(.25),L['lot'],ground)
tag='川べり';lowz=corr.intersection(river.buffer(4.3,join_style=2));upz=corr.difference(lowz.buffer(.01))
surf(lowz,L['deck'],lambda x,z:LOW,4,split=False);surf(upz,L['walk'],lambda x,z:UP,6,split=False)
edge(unary_union([river,corr]).buffer(.03),LOW-.4,ground,L['quay']);edge(unary_union([river,lowz]).buffer(.02),LOW-.3,lambda x,z:UP,L['quay'],near=upz);edge(lowz.union(river).buffer(.01).intersection(river.buffer(.02)),-1.2,lambda x,z:LOW if corr.distance(Point(x,z))<.2 else ground(x,z),L['quay'])
# 車線
tag='車線';stop=asph.buffer(-.5)
for r,g in seg:
    off={'trunk':(-9.9,-6.6,-3.3,0,3.3,6.6,9.9),'primary':(-1.7,1.7)}.get(r['class'] if r['subtype']=='road' else '',())
    for d in off:
        l=(g if d==0 else g.offset_curve(d)).intersection(stop).intersection(A.buffer(330))
        for s_ in getattr(l,'geoms',[l]):
            if s_.geom_type!='LineString': continue
            t=2
            while t+4<s_.length:
                a,b=s_.interpolate(t),s_.interpolate(t+4);n=(-(b.y-a.y)*.03,(b.x-a.x)*.03);q=[(a.x+n[0],a.y+n[1]),(a.x-n[0],a.y-n[1]),(b.x-n[0],b.y-n[1]),(b.x+n[0],b.y+n[1])]
                flat(shapely.geometry.polygon.orient(Polygon(q),1),L['metal'],ground,8,.05,1);t+=9
# 橋
tag='橋';WD=dict(trunk=21,primary=11,secondary=9,tertiary=6,unclassified=4,residential=4,pedestrian=4)
br=unary_union([g.buffer(WD[r['class']],cap_style=2) for r,g in seg if r['subtype']=='road' and r['class'] in WD and g.intersects(river) and g.intersection(river).length<70])
br=br.intersection(unary_union([river,corr]).buffer(1.5)).intersection(RING).simplify(.3)
for p in geoms(br,20):
    q=p.buffer(-1.2);yf=lambda x,z:ground(x,z)+.12
    surf(p,L['asphalt'],yf);flat(p,L['quay'],yf,4,-1.1,down=True)
    c=list(shapely.segmentize(p.exterior,20).coords)
    for a,b in zip(c,c[1:]):
        m=Point((a[0]+b[0])/2,(a[1]+b[1])/2);h=1.0 if unary_union([river,corr]).contains(m) else 0
        for a_,b_ in((b,a),(a,b)):
            y=[yf(*a_),yf(*b_)];quad([(a_[0],y[0]-1.1,a_[1]),(b_[0],y[1]-1.1,b_[1]),(b_[0],y[1]+h,b_[1]),(a_[0],y[0]+h,a_[1])],[(0,0),(4,0),(4,.6),(0,.6)],(L['quay'],0,0,0))
# 高速道路
tag='高速';hw=unary_union([g.buffer(4.6,cap_style=2,join_style=2) for r,g in seg if r['class']=='motorway']).buffer(.8,join_style=2).buffer(-.8,join_style=2).intersection(RING).simplify(.4);D=11
hy=lambda x,z:ground(x,z)+D
surf(hw,L['asphalt'],hy);surf_down=[flat(q,L['quay'],hy,8,-1.4,down=True) for p in geoms(hw) for k in gt.query(p) for q in geoms(p.intersection(gridc[k]))]
for p in geoms(hw):
    for ri in [p.exterior]+list(p.interiors):
        c=list(shapely.segmentize(ri,30).coords)
        for a,b in zip(c,c[1:]):
            m=((a[0]+b[0])/2,(a[1]+b[1])/2)
            if A.buffer(.2).contains(Point(m)) or not INO.contains(Point(m)): continue
            l=math.dist(a,b)
            for a_,b_,lo in((a,b,0),(b,a,-1.4)): quad([(a_[0],hy(*a_)+lo,a_[1]),(b_[0],hy(*b_)+lo,b_[1]),(b_[0],hy(*b_)+1,b_[1]),(a_[0],hy(*a_)+1,a_[1])],[(0,0),(l/3,0),(l/3,.8),(0,.8)],(L['quay'],0,0,0))
blk=unary_union([river.buffer(1),corr]);
for r,g in seg:
    if r['class']!='motorway': continue
    t=15
    while t<g.length:
        p=g.interpolate(t);q=g.interpolate(t+1);t+=38
        if not RING.contains(p) or blk.contains(p) or dout(p.x,p.y)>420: continue
        d=math.atan2(q.y-p.y,q.x-p.x);y=ground(p.x,p.y);c=[(p.x+math.cos(d+k)*1.5,p.y+math.sin(d+k)*1.5) for k in(.78,2.36,3.93,5.5)]
        for a,b in zip(c,c[1:]+c[:1]): quad([(b[0],y,b[1]),(a[0],y,a[1]),(a[0],y+10,a[1]),(b[0],y+10,b[1])],[(0,0),(.6,0),(.6,2.5),(0,2.5)],(L['quay'],0,0,0))
# 並木（御堂筋のつづき）
tag='並木'
ib_=shapely.prepared.prep(inner);bb=unary_union([b[0] for b in B if abs(b[0].centroid.x+88)<70]);bb=shapely.prepared.prep(bb)
for sd in(-1,1):
    for z in list(np.arange(Z0-5,Z0-420,-9))+list(np.arange(Z1+5,Z1+420,9)):
        x=-88
        while ib_.contains(Point(x,z)) and abs(x+88)<30: x+=sd*.5
        x+=sd*1.1
        if not 10<abs(x+88)<26 or bb.intersects(Point(x,z).buffer(1.5)) or ib_.intersects(Point(x,z).buffer(.6)): continue
        y=ground(x,z);V=[];I=[];n=6;f=rnd.random();k=tid((round(rnd.uniform(.8,1.05),1),)*3)
        for i,(yy,rr) in enumerate(((2.3,.8),(4.6,1.95),(8.2,.1))):
            for j in range(n): a=6.2832*(j+f)/n;V.append((x+math.cos(a)*rr,y+yy,z+math.sin(a)*rr,math.cos(a)*.8,(-.2,.3,.6)[i],math.sin(a)*.8,j/3,i*.6,L['leaf'],0,0,0))
        for i in range(2):
            for j in range(n): a=i*n+j;b=i*n+(j+1)%n;I+=[a,a+n,b,b,a+n,b+n]
        emit(V,I,k)
# ---- 建物 ----
TINT=dict(grid=['#f2efe8','#dcd6ca','#d8dce0','#c9bfae'],ribbon=['#f0f0ee','#d9dcdd','#e8dfd0','#b9b0a2'],glass=['#cfe0ea','#b9cfdc','#c8d4d0'],zakkyo=['#e8dcc6','#d9c9ae','#cfd2cc','#e3cfc4','#c7cdd2'],apart=['#efe6da','#e2d3c0','#d9d4cc'],hotel=['#f0ebe2','#ddd2c4','#cbbfb2'],
 panel=['#f4f4f4','#d6d6d8','#e24b3b','#3b6fb0','#e9e4d8'],brick=['#d9b9a0','#c99a80','#cdb6a4'],house=['#e8dcc6','#d8c8ae','#e6e2da'])
hexc=lambda s:tuple(int(s[i:i+2],16)/255 for i in(1,3,5))
def style(u,A_,fl):
    if fl<=2: c=['house','zakkyo','panel']
    elif u in('402','454'): c=['zakkyo','zakkyo','grid','ribbon','brick','glass'] if A_<500 else ['panel','glass','ribbon','grid']
    elif u=='401': c=['grid','ribbon','glass','brick','grid']
    elif u=='403': c=['hotel','hotel','brick']
    elif u in('411','412'): c=['apart']
    else: c=['grid','zakkyo','apart']
    return rnd.choice(c)
F=[];KEEP=[]
for P,y0,y1,u in B:
    P=max(geoms(P,0),key=lambda p:p.area,default=None)
    if P is None: continue
    d=P.distance(A);h=y1-y0
    if d>680 or P.area<8 or (d>60 and P.area*h<120) or (d>250 and P.area*h<350) or (d>420 and P.area*h<900): continue
    q=P.simplify(.35 if d<120 else .8 if d<300 else 1.5)
    if q.is_empty or q.geom_type!='Polygon' or q.area<P.area*.6: q=P
    q=Polygon(shapely.geometry.polygon.orient(q,1).exterior);F.append(q);KEEP.append((d,y1,u,h))
tr=STRtree(F);pr=[shapely.prepared.prep(f) for f in F];sr=shapely.prepared.prep(R.union(corr));nb=0
for i,(P,(d,y1,u,h)) in enumerate(zip(F,KEEP)):
    c=P.representative_point();fl=max(1,round(h/3.7));st=style(u,P.area,fl);t=tid(hexc(rnd.choice(TINT[st])));fh=h/fl;yb=y1-h;side=rnd.choice(['blank','blank','siding']);co=list(P.exterior.coords);gm=min(ground(*q) for q in co[:-1])-.5
    if P.intersects(corr) or P.distance(corr)<2: gm=min(gm,LOW)
    uo=rnd.randrange(0,50);nb+=1
    tag='屋根';flat(P,L[rnd.choice(['roof','roof','roof2'])],lambda x,z:y1,8,t=t)
    if d<260 and P.area>90 and h>9:                      # 屋上の小屋
        tag='屋上';e=np.array(shapely.minimum_rotated_rectangle(P).exterior.coords)[:4];cc=np.array([c.x,c.y]);k=[cc+(q-e.mean(0))*.28 for q in e];k=Polygon(k)
        if P.contains(k):
            k=shapely.geometry.polygon.orient(k,1);flat(k,L['roof'],lambda x,z:y1+2.8,8,t=t);q=list(k.exterior.coords)
            for a,b in zip(q,q[1:]): quad([(b[0],y1,b[1]),(a[0],y1,a[1]),(a[0],y1+2.8,a[1]),(b[0],y1+2.8,b[1])],[(0,0),(1,0),(1,.7),(0,.7)],(L['blank'],0,0,0),t)
    tag='かべ'
    for a,b in zip(co,co[1:]):
        w=math.dist(a,b)
        if w<.3: continue
        n=((b[1]-a[1])/w,-(b[0]-a[0])/w);m=((a[0]+b[0])/2,(a[1]+b[1])/2);yy=None;hid=False
        for off in(1.0,):
            for f in((.5,) if w<8 else (.2,.5,.8)):
                q=Point(a[0]+(b[0]-a[0])*f+n[0]*off,a[1]+(b[1]-a[1])*f+n[1]*off);hs=[KEEP[j][1] for j in tr.query(q) if j!=i and pr[j].contains(q)];v=max(hs,default=-99);yy=v if yy is None else min(yy,v)
        lo=gm
        if yy>y1-.5: continue                            # となりの建物でかくれる壁は作らない
        if yy>gm: lo=yy-1
        front=yy<gm and any(sr.contains(Point(m[0]+n[0]*k,m[1]+n[1]*k)) for k in(1.5,4))
        lay=st if front or w>9 or rnd.random()<.3 else side;bay=max(1,round(w/3.2));shop=rnd.randrange(1,17) if front and d<200 and lo==gm else 0
        v0=(lo-yb)/fh;lit={'glass':90,'ribbon':90,'grid':100,'hotel':120,'apart':110,'zakkyo':130}.get(lay,70)
        quad([(b[0],lo,b[1]),(a[0],lo,a[1]),(a[0],y1,a[1]),(b[0],y1,b[1])],[(uo,v0),(uo+bay,v0),(uo+bay,fl),(uo,fl)],(L[lay],shop,lit,int(max(0,90-d*.4)) if front else 0),t)
print('建物',nb,dict(tally),'計',sum(tally.values()),'色',len(pal))
# ---- 書き出し ----
chunks=[];vb=bytearray();ib=bytearray()
for key in sorted(tris):
    ox,oz=X0-700+(key[0]+.5)*CW,Z0-700+(key[1]+.5)*CW;part=tris[key];fl=np.array([v for q in part for v in q[1]]);n=len(fl);ids=np.concatenate([np.full(len(q[1]),q[0]) for q in part])
    A_=np.zeros(n,np.dtype([('p','<i2',4),('n','i1',4),('uv','<i2',2),('a','u1',4)]));fl[:,0]-=ox;fl[:,2]-=oz;assert np.abs(fl[:,:3]).max()<655,np.abs(fl[:,:3]).max(0)
    A_['p'][:,:3]=np.round(fl[:,:3]*50);A_['p'][:,3]=ids;A_['n'][:,:3]=np.round(fl[:,3:6]/np.maximum(np.linalg.norm(fl[:,3:6],axis=1,keepdims=True),1e-6)*127);A_['uv']=np.clip(np.round(fl[:,6:8]*256),-32768,32767);A_['a']=np.clip(fl[:,8:12],0,255)
    ix=[];k=0
    for _,V,I in part: ix+=[k+j for j in I];k+=len(V)
    un,inv=np.unique(A_,return_inverse=True);first=np.full(len(un),1<<30);np.minimum.at(first,inv.ravel(),np.arange(n));od=np.argsort(first);rk=np.empty_like(od);rk[od]=np.arange(len(od));A_=un[od];ix=rk[inv.ravel()[np.array(ix)]];assert len(A_)<65536,len(A_)
    chunks.append(dict(mat=0,x=ox,z=oz,v=len(vb),nv=len(A_),i=len(ib),ni=len(ix),min=[round(float(q),1) for q in fl[:,:3].min(0)],max=[round(float(q),1) for q in fl[:,:3].max(0)]))
    vb+=A_.tobytes();ib+=ix.astype('<u2').tobytes()
    if len(ib)%4: ib+=b'\0\0'
wv=[];wi=[]
for p in geoms(river):
    v,t=tri2(p);k=len(wv)//2;wv+=[round(float(q),1) for q in v.ravel()]
    for a,b,c in t:
        P_,Q,S=v[a],v[b],v[c]
        if (Q[0]-P_[0])*(S[1]-P_[1])-(Q[1]-P_[1])*(S[0]-P_[0])>0: b,c=c,b
        wi+=[int(k+a),int(k+b),int(k+c)]
open(OUT+'/around.bin.gz','wb').write(gzip.compress(bytes(vb+ib),9,mtime=0))
json.dump(dict(io=len(vb),palette=[list(map(float,c)) for c in pal],chunks=chunks,water=dict(v=wv,i=wi)),open(OUT+'/around.json','w'),separators=(',',':'),default=float)
import os;print('chunks',len(chunks),'verts',sum(c['nv'] for c in chunks),'gz',os.path.getsize(OUT+'/around.bin.gz'))
