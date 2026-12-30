# 道頓堀の町を組み立てる。入力：ex.pkl（PLATEAU）、dem.npy（地理院）、data/*.json（OSM）。出力：town/town.bin と town/town.json
import pickle,json,math,random,sys,os,struct,collections
import numpy as np,shapely
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from scipy.ndimage import gaussian_filter
import mapbox_earcut as earcut
W=sys.argv[1]; OUT=sys.argv[2]
B,T=pickle.load(open(W+'/ex.pkl','rb'))
LAT0,LON0=34.66905,135.50130
X0,Z0,X1,Z1=-345,-300,465,262
AREA=box(X0,Z0,X1,Z1)
P2=lambda w:shapely.transform(shapely.from_wkt(w),lambda c:np.stack([(c[:,0]-LON0)*91560,(LAT0-c[:,1])*110940],1))
J=lambda f:json.load(open(f'{W}/data/{f}.json'))
seg=[(r,P2(r['wkt'])) for r in J('segment')]
inf=[(r,P2(r['wkt'])) for r in J('infrastructure')]
name=lambda r:(r.get('names') or {}).get('primary')
river=[P2(r['wkt']) for r in J('water') if r['class']=='river' and 'POLYGON' in r['wkt']][0].intersection(AREA)
rnd=random.Random(7)
# ---- 面の種類（facade の層） ----
L=dict(grid=0,ribbon=1,glass=2,zakkyo=3,apart=4,hotel=5,panel=6,brick=7,blank=8,siding=9,roof=10,roof2=11,house=12,shopA=13,asphalt=17,walk=18,ped=19,deck=20,lot=21,quay=22,arcade=23,leaf=24,metal=25)
WATER=.5; LOW=1.3; UP=2.3
# ---- 地面 ----
H=np.load(W+'/dem.npy')            # 5m 格子（-420 から）
xs=np.arange(-420,561,5);zs=np.arange(-420,421,5)
polyR=[t[1] for t in T]
bfp=[b['fp'] for b in B]
bridges=[(name(r),g) for r,g in inf if r['subtype']=='bridge' and g.geom_type=='Polygon' and name(r) in('大黒橋','新戎橋','道頓堀橋','戎橋','太左衛門橋','相合橋','日本橋')]
bridges=[(n,g.intersection(AREA)) for n,g in bridges]
app=[]
for n,g in bridges:
    a=g.bounds; m=1.5 if n!='戎橋' else 0
    app.append(box(a[0]-m,-37,a[2]+m,34))
approach=unary_union(app)
ARC=[676,802,940,1467]
bu=unary_union([b['fp'] for i,b in enumerate(B) if i not in ARC])
brg=unary_union([g for _,g in bridges])
corr0=river.buffer(11,join_style=2).intersection(box(X0,-30,X1,30)).difference(bu.buffer(.25,join_style=2).simplify(.1))
corr=corr0.difference(approach.difference(river.buffer(11,join_style=2).intersection(box(X0,-15.5,X1,14.5))))
corr=corr.buffer(-.4,join_style=2).buffer(.4,join_style=2).simplify(.08).intersection(AREA)
mask=np.array([[0 if (np.isnan(H[i,j]) or abs(z)<24) else 1 for j,x in enumerate(xs)] for i,z in enumerate(zs)],float)
Hf=np.where(mask>0,np.nan_to_num(H),0)
s=2.4;HL=gaussian_filter(Hf,s)/np.maximum(gaussian_filter(mask,s),1e-6)
w=gaussian_filter(mask,s)
for i,z in enumerate(zs):
    if abs(z)<24:   # 川の上は両岸の道の高さをつなぐ
        a=np.argmin(abs(zs+25));b=np.argmin(abs(zs-25));t=(z+25)/50;HL[i]=HL[a]*(1-t)+HL[b]*t
GS=20
gx=np.arange(X0,X1+GS,GS);gz=np.arange(Z0,Z1+GS,GS)
def dem(x,z):
    fx=(x+420)/5;fz=(z+420)/5;i=int(fz);j=int(fx);u=fx-j;v=fz-i
    return (HL[i,j]*(1-u)+HL[i,j+1]*u)*(1-v)+(HL[i+1,j]*(1-u)+HL[i+1,j+1]*u)*v
G=np.array([[dem(min(x,540),min(z,400)) for x in gx] for z in gz])
def ground(x,z):
    fx=min(max((x-X0)/GS,0),len(gx)-1.001);fz=min(max((z-Z0)/GS,0),len(gz)-1.001);i=int(fz);j=int(fx);u=fx-j;v=fz-i
    return (G[i,j]*(1-u)+G[i,j+1]*u)*(1-v)+(G[i+1,j]*(1-u)+G[i+1,j+1]*u)*v
# ---- 頂点のため場 ----
objs=[]
def obj(kind,x,y,z,h,fp=None,tint=(1,1,1),**k):
    o=dict(id=len(objs)+1,kind=kind,x=x,y=y,z=z,h=h,fp=fp,tint=tint,**k);objs.append(o);return o
tris=collections.defaultdict(list)   # (cx,cz,mat) -> [(id,verts)]  verts: (x,y,z,nx,ny,nz,u,v,a,b,c,d)
def cell(o,x,z): 
    if o: x,z=o['x'],o['z']
    return (int((x-X0)//205),int((z-Z0)//190))
TALLY=collections.Counter()
def emit(o,mat,V,I,at=None):
    f=sys._getframe(1);nm=[]
    while f and len(nm)<3: nm.append(f.f_code.co_name+':'+str(f.f_lineno));f=f.f_back
    if os.environ.get('TALLY'): TALLY['<'.join(nm[1:])]+=len(I)//3
    c=cell(o,*(at or (V[0][0],V[0][2])));tris[(c[0],c[1],mat)].append((o['id'] if o else 0,V,I))
def tri2(P):  # 多角形 -> 点と三角
    r=[np.array(P.exterior.coords)[:-1]]+[np.array(i.coords)[:-1] for i in P.interiors]
    v=np.concatenate(r);e=np.cumsum([len(q) for q in r]).astype(np.uint32)
    return v,earcut.triangulate_float64(v,e).reshape(-1,3)
def geoms(g,mn=.05):
    for p in getattr(g,'geoms',[g]):
        if p.geom_type=='Polygon' and p.area>mn: yield shapely.geometry.polygon.orient(p,1)
        elif hasattr(p,'geoms'): yield from geoms(p,mn)
def surf(g,layer,yf,scale=8,o=None,split=True,dy=0,sh=0):
    for p in geoms(g):
        b=p.bounds;cs=[p]
        if split:
            cs=[]
            for i in range(int((b[0]-X0)//GS),int((b[2]-X0)//GS)+1):
                for j in range(int((b[1]-Z0)//GS),int((b[3]-Z0)//GS)+1):
                    q=p.intersection(box(X0+i*GS,Z0+j*GS,X0+i*GS+GS,Z0+j*GS+GS));cs+=[k for k in geoms(q,.02)]
        for q in cs:
            v,t=tri2(q)
            V=[(x,yf(x,z)+dy,z,0,1,0,x/scale,z/scale,layer,0,0,sh) for x,z in v]
            I=[]
            for a,b_,c in t:
                A,B_,C=v[a],v[b_],v[c]
                if (B_[0]-A[0])*(C[1]-A[1])-(B_[1]-A[1])*(C[0]-A[0])>0: b_,c=c,b_
                I+=[a,b_,c]
            emit(o,0,V,I,at=(q.centroid.x,q.centroid.y))
def quad(o,mat,p,uv,info,at=None):
    p=np.array(p,float);n=np.cross(p[1]-p[0],p[3]-p[0]);l=np.linalg.norm(n)
    if l<1e-6: n=np.cross(p[2]-p[1],p[3]-p[1]);l=np.linalg.norm(n) or 1
    n=n/l;emit(o,mat,[(*q,*n,*w,*info) for q,w in zip(p,uv)],[0,1,2,0,2,3],at)
def vwall(o,a,b,y0a,y0b,y1a,y1b,layer,us=4,flip=False,sh=0):   # 地面の段差の壁（a→b の右が表）
    l=math.hypot(b[0]-a[0],b[1]-a[1]);
    if l<.05: return
    p=[(a[0],y0a,a[1]),(b[0],y0b,b[1]),(b[0],y1b,b[1]),(a[0],y1a,a[1])];uv=[(0,y0a/us),(l/us,y0b/us),(l/us,y1b/us),(0,y1a/us)]
    if flip: p=p[::-1];uv=uv[::-1]
    quad(o,0,p,uv,(layer,0,0,sh))
# 色見本（看板の画像の中の単色のます）
ATW,ATH=4096,2048
def sw(k): i=k%8;j=k//8; return ((3840+16+i*32)/ATW,(1792+16+j*32)/ATH)
SW=dict(white=0,black=1,red=2,orange=3,yellow=4,green=5,blue=6,pink=7,brown=8,cream=9,gray=10,dgray=11,gold=12,purple=13,sky=14,lime=15,wood=16,dgreen=17,navy=18,ivory=19,lred=20,steel=21,lamp=22,skin=23)
def mesh(o,pts,nrm,idx,col,glow=0):
    uv=sw(SW[col]);emit(o,1,[(*p,*n,*uv,glow,0,0,0) for p,n in zip(pts,nrm)],idx,None)
def bx(o,c,sz,col,rot=0,glow=0,mat=1,layer=25,sh=0,bottom=True):
    x,y,z=c;a,h,d=[q/2 for q in sz];C,S=math.cos(rot),math.sin(rot)
    R=lambda q:(x+q[0]*C+q[2]*S,y+q[1],z-q[0]*S+q[2]*C)
    F=[[(-a,-h,d),(a,-h,d),(a,h,d),(-a,h,d)],[(a,-h,-d),(-a,-h,-d),(-a,h,-d),(a,h,-d)],[(a,-h,d),(a,-h,-d),(a,h,-d),(a,h,d)],[(-a,-h,-d),(-a,-h,d),(-a,h,d),(-a,h,-d)],[(-a,h,d),(a,h,d),(a,h,-d),(-a,h,-d)]]
    if bottom: F.append([(-a,-h,-d),(a,-h,-d),(a,-h,d),(-a,-h,d)])
    for f in F:
        if mat==1: quad(o,1,[R(q) for q in f],[sw(SW[col])]*4,(glow,0,0,0),at=(x,z))
        else:
            l=math.dist(f[0],f[1]);k=math.dist(f[1],f[2]);quad(o,0,[R(q) for q in f],[(0,0),(l/4,0),(l/4,k/4),(0,k/4)],(layer,0,0,sh),at=(x,z))
def ball(o,c,r,col,n=12,m=8,sc=(1,1,1),glow=0,rot=0):
    P=[];N=[];I=[];C,S=math.cos(rot),math.sin(rot)
    for i in range(m+1):
        t=math.pi*i/m
        for j in range(n+1):
            f=2*math.pi*j/n;d=(math.sin(t)*math.cos(f),math.cos(t),math.sin(t)*math.sin(f))
            q=(d[0]*r*sc[0],d[1]*r*sc[1],d[2]*r*sc[2]);e=np.array([d[0]/sc[0],d[1]/sc[1],d[2]/sc[2]]);e/=np.linalg.norm(e)
            P.append((c[0]+q[0]*C+q[2]*S,c[1]+q[1],c[2]-q[0]*S+q[2]*C));N.append((e[0]*C+e[2]*S,e[1],-e[0]*S+e[2]*C))
    for i in range(m):
        for j in range(n):
            a=i*(n+1)+j;b=a+n+1
            if i>0: I+=[a,a+1,b]
            if i<m-1: I+=[a+1,b+1,b]
    mesh(o,P,N,I,col,glow)
def tube(o,a,b,r0,r1,col,n=10,glow=0,cap=True):
    a=np.array(a,float);b=np.array(b,float);d=b-a;d/=np.linalg.norm(d);u=np.cross(d,(0,1,0) if abs(d[1])<.9 else (1,0,0));u/=np.linalg.norm(u);w=np.cross(d,u)
    P=[];N=[];I=[]
    for j in range(n+1):
        f=2*math.pi*j/n;e=u*math.cos(f)+w*math.sin(f);P+=[tuple(a+e*r0),tuple(b+e*r1)];N+=[tuple(e)]*2
    for j in range(n):
        k=j*2;I+=[k,k+3,k+1,k,k+2,k+3]
    if cap:
        for q,r,s_ in((a,r0,-1),(b,r1,1)):
            k=len(P);P.append(tuple(q));N.append(tuple(d*s_))
            for j in range(n+1): f=2*math.pi*j/n;P.append(tuple(q+(u*math.cos(f)+w*math.sin(f))*r));N.append(tuple(d*s_))
            for j in range(n): I+=[k,k+1+j,k+2+j] if s_>0 else [k,k+2+j,k+1+j]
    # 向きをそろえる
    p=np.array(P);J_=[]
    for t in range(0,len(I),3):
        x,y,z=I[t:t+3];nn=np.cross(p[y]-p[x],p[z]-p[x])
        if np.dot(nn,np.array(N[x])+np.array(N[y])+np.array(N[z]))<0: y,z=z,y
        J_+=[x,y,z]
    mesh(o,P,N,J_,col,glow)
# ---- 道 ----
pedl=unary_union([g for r,g in seg if r['subtype']=='road' and r['class']=='pedestrian'])
Rall=unary_union(polyR).buffer(.05,join_style=2).simplify(.15).intersection(AREA)
land=AREA.difference(corr).difference(river)
apr=approach.difference(corr).difference(river).difference(bu.buffer(.2,join_style=2).simplify(.1)).difference(Rall)
R=unary_union([Rall,apr]).intersection(land)
pedz=unary_union([pedl.simplify(.5).buffer(7.5,join_style=2),*[a for (n,g),a in zip(bridges,app) if n in('戎橋','太左衛門橋','相合橋','新戎橋')]]).difference(box(-111,Z0,-67,Z1)).difference(box(X0,187,X1,Z1)).intersection(R).buffer(0)
main=box(-104.5,Z0,-71.5,Z1)                     # 御堂筋の車道（歩道の広さは見た目で決めた）
inner=R.difference(pedz).buffer(-2.7,join_style=2).buffer(-1.2,join_style=2).buffer(1.2,quad_segs=2).simplify(.12)
wide=inner.buffer(2.75,quad_segs=2)
narrow=R.difference(pedz).difference(wide)
asph=unary_union([inner.difference(box(-112,Z0,-66,185).difference(main)),narrow]).difference(pedz)
walk=R.difference(asph).difference(pedz)
surf(asph,L['asphalt'],ground);surf(walk,L['walk'],ground,6);surf(pedz,L['ped'],ground,8)
surf(land.difference(R),L['lot'],ground)
# 横断歩道と車線
white=[]
road=[(r,g) for r,g in seg if r['subtype']=='road' and r['class'] in('trunk','primary','secondary','tertiary','unclassified','residential')]
crs=[g for r,g in seg if r.get('subclass')=='crosswalk']
cw=[]
for g in crs:
    c=g.intersection(asph)
    for l in getattr(c,'geoms',[c]):
        if l.geom_type!='LineString' or l.length<3: continue
        n=max(1,int(l.length/4));k=max(1,round(l.length/.95))/n
        for i in range(n):
            a,b=l.interpolate(i/n*l.length),l.interpolate((i+1)/n*l.length);d=np.array([b.x-a.x,b.y-a.y])/a.distance(b);q=np.array([-d[1],d[0]])*1.6
            p=[(a.x+q[0],a.y+q[1]),(b.x+q[0],b.y+q[1]),(b.x-q[0],b.y-q[1]),(a.x-q[0],a.y-q[1])]
            quad(None,0,[(x,ground(x,z)+.05,z) for x,z in p],[(i*k/4,0),((i+1)*k/4,0),((i+1)*k/4,.8),(i*k/4,.8)],(26,0,0,1))
cwz=unary_union([g.buffer(2.6) for g in crs]) if crs else Polygon()
cross=[]
for i,(r,g) in enumerate(road):
    for q,k in road[i+1:]:
        if name(q)!=name(r) or name(r) is None:
            x=g.intersection(k)
            if not x.is_empty: cross.append(x.buffer(7))
stop=unary_union(cross+[cwz])
for r,g in road:
    off={'trunk':(-9.9,-6.6,-3.3,0,3.3,6.6,9.9),'primary':(-1.7,1.7)}.get(r['class'],())
    for d in off:
        l=g if d==0 else g.offset_curve(d)
        l=l.intersection(asph.buffer(-.5)).difference(stop)
        for s_ in getattr(l,'geoms',[l]):
            if s_.geom_type!='LineString': continue
            t=0
            while t+4<s_.length:
                white.append(LineString([s_.interpolate(t),s_.interpolate(t+4)]).buffer(.09,cap_style=2));t+=9
surf(unary_union(white).intersection(asph),L['metal'],ground,8,dy=.04,sh=1)
# ---- 川べり ----
lowz=corr.intersection(river.buffer(4.3,join_style=2)).difference(river)
upz=corr.difference(river.buffer(4.3,join_style=2))
surf(lowz,L['deck'],lambda x,z:LOW,4,split=False);surf(upz,L['walk'],lambda x,z:UP,6,split=False)
def walls(P,lo,hi,layer,inside=True,cut=5):
    for p in geoms(P):
        for ri in [p.exterior]+list(p.interiors):
            c=list(ri.coords)
            for a,b in zip(c,c[1:]):
                n=max(1,int(math.hypot(b[0]-a[0],b[1]-a[1])/cut))
                for i in range(n):
                    q=[(a[k]+(b[k]-a[k])*i/n) for k in(0,1)];s_=[(a[k]+(b[k]-a[k])*(i+1)/n) for k in(0,1)]
                    m=((q[0]+s_[0])/2,(q[1]+s_[1])/2)
                    e=(-(s_[1]-q[1]),s_[0]-q[0]);l=math.hypot(*e) or 1
                    if abs(m[0]-X0)<.1 or abs(m[0]-X1)<.1: continue
                    ha,hb=hi(*q),hi(*s_)
                    if inside: vwall(None,q,s_,lo,lo,ha,hb,layer,flip=False)
                    else: vwall(None,s_,q,lo,lo,hb,ha,layer)
walls(unary_union([corr,river]).buffer(.01),LOW-.4,ground,L['quay'])         # 道から下りる壁（川のほうが表）
walls(unary_union([river,lowz]).buffer(.01),LOW-.3,lambda x,z:UP,L['quay'])
walls(river,-1.2,lambda x,z:LOW,L['quay'])
water=[]
for p in geoms(river): 
    v,t=tri2(p);water.append((v,t))
# 手すり
def rail(line,yf,o=None,col='steel',h=1.05,step=2.4,skip=None):
    n=max(1,round(line.length/step));P=[line.interpolate(i/n*line.length) for i in range(n+1)]
    for a,b in zip(P,P[1:]):
        if skip is not None and skip.contains(Point((a.x+b.x)/2,(a.y+b.y)/2)): continue
        ya,yb=yf(a.x,a.y),yf(b.x,b.y);l=a.distance(b);r=math.atan2(-(b.y-a.y),b.x-a.x)
        bx(o,(a.x,ya+h/2,a.y),(.09,h,.09),col,r,bottom=False)
        for k,t in((h,.09),(h*.55,.045),(h*.25,.045)):
            nx,nz=-(b.y-a.y)/l*t/2,(b.x-a.x)/l*t/2
            for s_ in(1,-1):
                p=[(a.x+nx*s_,ya+k-t/2,a.y+nz*s_),(b.x+nx*s_,yb+k-t/2,b.y+nz*s_),(b.x+nx*s_,yb+k+t/2,b.y+nz*s_),(a.x+nx*s_,ya+k+t/2,a.y+nz*s_)]
                quad(o,1,p if s_>0 else p[::-1],[sw(SW[col])]*4,(0,0,0,0))
for p in geoms(river.buffer(.35,join_style=2).intersection(box(X0+.5,-40,X1-.5,40))):
    c=LineString(p.exterior.coords).difference(box(X0,-40,X0+1,40)).difference(box(X1-1,-40,X1,40))
    for l in getattr(shapely.line_merge(c),'geoms',[shapely.line_merge(c)]): rail(l,lambda x,z:LOW)
# 階段（OSM の位置）
stz=unary_union([corr.buffer(3)])
def level(x,z):
    p=Point(x,z)
    if lowz.contains(p): return LOW
    if upz.contains(p): return UP
    return ground(x,z)
ns=0
for r,g in seg:
    if r['class']!='steps' or not g.intersects(stz) or g.length>25: continue
    c=np.array(g.coords);a,b=c[0],c[-1];ya,yb=level(*a),level(*b)
    if abs(ya-yb)<.5: continue
    if ya>yb: a,b,ya,yb=b,a,yb,ya
    l=math.hypot(*(b-a));n=round((yb-ya)/.17);d=(b-a)/l;need=n*.3
    if l<1: continue
    a=b-d*max(l,need);l=max(l,need);rt=math.atan2(-d[1],d[0]);ns+=1
    for i in range(n):
        m=a+d*(l*(i+.5)/n);y=ya+(yb-ya)*(i+1)/n;bx(None,(m[0],(ya-.1+y)/2,m[1]),(l/n+.01,y-ya+.1,2.4),'cream',rt,bottom=False)
print('steps',ns)
# ---- 橋 ----
bdeck=[]
def bridge(n,g):
    b=g.bounds;cx=(b[0]+b[2])/2;za,zb=b[1],b[3];ya=ground(cx,za-1);yb=ground(cx,zb+1);arch=.55
    fy=lambda x,z:ya+(yb-ya)*min(1,max(0,(z-za)/(zb-za)))+arch*max(0,1-((2*(z-za)/(zb-za)-1)**2))
    o=obj('bridge',cx,(ya+yb)/2-1,(za+zb)/2,3,[[round(x,2),round(z,2)] for x,z in list(shapely.simplify(g,.1).exterior.coords)[:-1]],name=n)
    bdeck.append((g,fy))
    return o,fy,b
def slab(o,g,fy,th,top,side='quay',scale=6):
    cs=[]
    b=g.bounds;n=8
    for i in range(n):
        q=g.intersection(box(b[0]-1,b[1]+(b[3]-b[1])*i/n,b[2]+1,b[1]+(b[3]-b[1])*(i+1)/n));surf(q,L[top],fy,scale,o,split=False)
        for p in geoms(q):   # 裏
            v,t=tri2(p);V=[(x,fy(x,z)-th,z,0,-1,0,x/4,z/4,L['quay'],0,0,0) for x,z in v];I=[]
            for a,b_,c in t:
                A,B_,C=v[a],v[b_],v[c]
                if (B_[0]-A[0])*(C[1]-A[1])-(B_[1]-A[1])*(C[0]-A[0])<0: b_,c=c,b_
                I+=[a,b_,c]
            emit(o,0,V,I)
    ln=shapely.segmentize(shapely.geometry.polygon.orient(g,1).exterior,3)
    c=list(ln.coords)
    for a,b_ in zip(c,c[1:]): vwall(o,b_,a,fy(*b_)-th,fy(*a)-th,fy(*b_),fy(*a),L[side],3)
for n,g in bridges:
    g=max(geoms(g),key=lambda p:p.area)
    if n=='戎橋':
        o,fy,b=bridge(n,g);inn=[k for r,k in inf if r['subtype']=='bridge' and k.geom_type=='Polygon' and name(r) is None and k.centroid.distance(Point(0,-2))<4][0]
        inn=inn.intersection(g.buffer(.3));f2=lambda x,z:fy(x,z)-.35
        slab(o,g,f2,1.0,'walk');slab(o,inn,fy,.6,'ped',scale=8)
        for k,h in((g,.0),(inn,0)):
            c=LineString(k.exterior.coords);c=c.difference(box(-6.2,-20,6.4,-13)).difference(box(-6.2,9.8,6.4,20))
            c=shapely.line_merge(c)
            for l in getattr(c,'geoms',[c]):
                if k is inn:                # 石の手すり
                    s_=shapely.segmentize(l,1.6);q=list(s_.coords)
                    for i,(a,b_) in enumerate(zip(q,q[1:])):
                        m=((a[0]+b_[0])/2,(a[1]+b_[1])/2);r=math.atan2(-(b_[1]-a[1]),b_[0]-a[0]);y=fy(*m);ll=math.dist(a,b_)
                        bx(o,(m[0],y+1.0,m[1]),(ll+.06,.16,.34),'ivory',r);bx(o,(m[0],y+.12,m[1]),(ll+.06,.24,.3),'ivory',r,bottom=False)
                        for t in(-.3,0,.3): bx(o,(m[0]+math.cos(r)*ll*t,y+.58,m[1]-math.sin(r)*ll*t),(.14,.7,.14),'cream',r,bottom=False)
                else: rail(l,f2,o,'brown')
        q=list(shapely.segmentize(LineString(inn.exterior.coords),1).coords)
        for k in((-5.6,-13.6),(5.2,-13.6),(-5.2,10.2),(5.6,10.2),(-8.6,-1.5),(8,-1.5)):   # 橋の灯り
            y=fy(*k);bx(o,(k[0],y+.7,k[1]),(.8,1.4,.8),'ivory');bx(o,(k[0],y+1.5,k[1]),(1,.2,1),'cream');tube(o,(k[0],y+1.6,k[1]),(k[0],y+4.2,k[1]),.1,.07,'dgreen',8)
            ball(o,(k[0],y+4.6,k[1]),.42,'lamp',10,6,glow=200)
            for s_ in(-1,1): ball(o,(k[0]+s_*.7,y+3.8,k[1]),.27,'lamp',8,6,glow=200);bx(o,(k[0]+s_*.35,y+3.55,k[1]),(.8,.07,.07),'dgreen')
    else:
        o,fy,b=bridge(n,g);big=n in('道頓堀橋','日本橋')
        if big:
            m=(b[2]-b[0])/2-5;slab(o,g,fy,1.2,'walk');c=(b[0]+b[2])/2
            surf(g.intersection(box(c-m,b[1],c+m,b[3])),L['asphalt'],fy,8,o,split=False,dy=.04)
            for d in range(-3,4): 
                if abs(d*3.3)<m-1:
                    for t in np.arange(b[1]+2,b[3]-5,9): surf(box(c+d*3.3-.09,t,c+d*3.3+.09,t+4),L['metal'],fy,8,o,split=False,dy=.09,sh=1)
        else: slab(o,g,fy,.9,'ped' if n!='大黒橋' else 'walk')
        side=LineString(g.exterior.coords).difference(box(b[0]-5,b[1]-1,b[2]+5,b[1]+1.4)).difference(box(b[0]-5,b[3]-1.4,b[2]+5,b[3]+1))
        side=shapely.line_merge(side)
        for l in getattr(side,'geoms',[side]):
            if l.length>4: 
                rail(l,fy,o,{'相合橋':'cream','太左衛門橋':'wood','新戎橋':'dgreen'}.get(n,'steel'))
                for t in np.linspace(.08,.92,4):
                    p=l.interpolate(t,normalized=True);y=fy(p.x,p.y);tube(o,(p.x,y,p.y),(p.x,y+3.4,p.y),.07,.05,'dgray',6);ball(o,(p.x,y+3.6,p.y),.28,'lamp',8,6,glow=200)
    for z in ([-1.5] if n!='戎橋' else []):   # 橋脚
        w_=min(b[2]-b[0]-2,40);bx(o,((b[0]+b[2])/2,1.0,z),(w_,3.6,1.2),'gray',0,0,0,L['quay'],bottom=False)
# ---- 建物 ----
prep=[shapely.prepared.prep(p) for p in bfp];tree=STRtree(bfp)
streets=unary_union([R,corr]);sp=shapely.prepared.prep(streets)
corrb=shapely.prepared.prep(corr.buffer(1.5))
busy=[]
for r,g in seg:
    if r['subtype']=='road' and r['class']=='pedestrian': busy.append(g)
busy=unary_union(busy)
soe=LineString([(-60,-45),(275,-41)])
def lively(x,z):
    p=Point(x,z);return max(0,min(1,max(1.25-p.distance(busy)/16,1.1-p.distance(soe)/18,(1.0 if corr.distance(p)<4 else 0))*(1.2-math.hypot(x*.6,z)/420)))
TINT=dict(grid=['#f2efe8','#e6e2da','#dcd6ca','#e9e0cf','#d8dce0','#c9bfae','#f5f5f2'],ribbon=['#f0f0ee','#d9dcdd','#e8dfd0','#c8ccd0','#b9b0a2'],glass=['#cfe0ea','#d8e4e6','#b9cfdc','#c8d4d0'],
 zakkyo=['#e8dcc6','#d9c9ae','#cfd2cc','#e3cfc4','#d5bfa9','#c7cdd2','#efe6d6'],apart=['#efe6da','#e2d3c0','#d9d4cc','#e9ddd2'],hotel=['#f0ebe2','#ddd2c4','#cbbfb2','#e8e8e6'],panel=['#f4f4f4','#d6d6d8','#e24b3b','#f0c53a','#3b6fb0','#2f3338','#e88c30','#e9e4d8'],
 brick=['#d9b9a0','#c99a80','#e6d3bd','#b98a72','#cdb6a4'],house=['#e8dcc6','#d8c8ae','#c9b79d','#e6e2da'])
hexc=lambda s:tuple(int(s[i:i+2],16)/255 for i in(1,3,5))
def style(b,h,fl):
    u=b['use'];A_=b['fp'].area
    if fl<=2: c=['house','zakkyo','panel'] if u!='402' else ['zakkyo','panel','grid','house']
    elif u=='402' or u=='454': c=['zakkyo','zakkyo','grid','ribbon','brick','panel','glass'] if A_<500 else ['panel','glass','ribbon','grid']
    elif u=='401': c=['grid','ribbon','glass','brick','grid']
    elif u=='403': c=['hotel','hotel','brick']
    elif u in('411','412'): c=['apart']
    elif u in('413','414'): c=['zakkyo','apart','brick','grid']
    else: c=['grid','zakkyo','ribbon']
    return rnd.choice(c)
fronts=[]   # 看板を付ける候補
tops={}
def wallinfo(i,p,ptop):
    r=p[:,[0,2]];
    n=np.zeros(3)
    for a,b_ in zip(p,np.roll(p,-1,0)): n+=np.cross(a,b_)
    l=np.linalg.norm(n);return n/l if l>1e-6 else None
stat=collections.Counter()
for i,b in enumerate(B):
    if i in ARC: continue
    c=b['fp'].representative_point() if not b['fp'].contains(b['fp'].centroid) else b['fp'].centroid
    faces=[(k,p) for k,ps in b['l2'] for p in ps] if b['l2'] else [('?',p) for p in b['l1']]
    ys=np.concatenate([p[0][:,1] for _,p in faces]);yb=float(ys.min());yt=float(ys.max());h=max(2.2,yt-yb)
    ring=np.array(b['fp'].exterior.coords);gm=min(min(ground(*q) for q in ring),yb)
    if corrb.intersects(b['fp']): gm=min(gm,LOW)
    gm-=.4;gr=ground(c.x,c.y)
    hh=float(np.median([p[0][:,1].max() for k,p in faces if k in('RoofSurface','?')]))-yb if b['l2'] else h
    fl=b['fl'] if 0<b['fl']<60 else 0
    ref=max(3,h)
    if not fl or not 2.6<=ref/fl<=6: fl=max(1,round(ref/3.7))
    fh=ref/fl
    st=style(b,h,fl);tint=hexc(rnd.choice(TINT[st]));lb=lively(c.x,c.y)
    if fl>2 and rnd.random()<lb*.45: st=rnd.choice(['panel','zakkyo','panel','brick']);tint=hexc(rnd.choice(TINT[st]+(['#d8402e','#f2b632','#2f62a8','#1f7a52','#e27aa0','#7a4a9a'] if st=='panel' else [])))
    if b['fp'].area<25 and h<5: st='house'
    o=obj('building',round(c.x,2),round(gr,2),round(c.y,2),round(yt-gr,2),[[round(x,2),round(z,2)] for x,z in list(shapely.simplify(b['fp'],.05).exterior.coords)[:-1]],tint,plateau=b['id'],floors=fl,use=b['use'],mh=b['h'])
    o['_i']=i;tops[i]=yt
    side=rnd.choice(['blank','blank','siding']);rf=rnd.choice(['roof','roof','roof2']);com=b['use'] in('402','454','403','461','413','414')
    roofs=[]
    for k,(ex,ho) in faces:
        n=wallinfo(i,ex,yt)
        if n is None: continue
        if k=='GroundSurface' or n[1]<-.7: continue
        if n[1]>.35:
            q=Polygon(ex[:,[0,2]],[z[:,[0,2]] for z in ho]).buffer(0)
            for p in geoms(q,.05):
                v,t=tri2(p);pt=ex[0];yy=lambda x,z,n=n,pt=pt:pt[1]-(n[0]*(x-pt[0])+n[2]*(z-pt[2]))/n[1]
                V=[(x,yy(x,z),z,*n,x/8,z/8,L[rf],0,0,0) for x,z in v];I=[]
                for a,b_,d in t:
                    A,B_,C=v[a],v[b_],v[d]
                    if (B_[0]-A[0])*(C[1]-A[1])-(B_[1]-A[1])*(C[0]-A[0])>0: b_,d=d,b_
                    I+=[a,b_,d]
                emit(o,0,V,I);roofs.append((p.area,p,yy,n[1]))
            continue
        t=np.array([n[2],0,-n[0]]);t/=np.linalg.norm(t)           # 外から見て右向き
        s_=ex@t;s0,s1=s_.min(),s_.max();w_=s1-s0
        if w_<.05: continue
        y0,y1=ex[:,1].min(),ex[:,1].max()
        im=(s0+s1)/2;mid=ex.mean(0);base=ex[0]
        nn=np.array([n[0],n[2]]);nn/=np.linalg.norm(nn)
        m2=mid[[0,2]]-nn*0+ (t[[0,2]]*(im-mid@t))
        near=[j for j in tree.query(Point(*(m2+nn*.9))) if j!=i and j not in ARC and prep[j].contains(Point(*(m2+nn*.9)))]
        nb=bool(near);front=False;riv=False
        if w_>1.2:
            for d in(1.2,2.5,4,6):
                q=Point(*(m2+nn*d))
                if any(j!=i and j not in ARC and prep[j].contains(q) for j in tree.query(q)): break
                if sp.contains(q): front=True;riv=corr.contains(q) or river.contains(q);break
        lv=lively(*(m2+nn*2)) if front else 0
        lay=st if front or (not nb and (st in('glass','hotel','apart','ribbon') or w_>9) and rnd.random()<.75) else side
        bay=max(1,round(w_/3.2));low=y0<yb+.6
        shop=0
        if front and low:
            shop=rnd.choice(range(1,13)) if (com or rnd.random()<.55 or lv>.6) else rnd.choice(range(13,17))
            if shop<13 and fl>2 and rnd.random()<lv*.75: shop+=16
        lit={'glass':90,'ribbon':90,'grid':100,'hotel':120,'apart':110,'zakkyo':140}.get(lay,80)
        if st=='panel': lit=60
        pr=lambda q:((q@t-s0)/w_*bay if w_>1.6 else (q@t-s0)/3.2,(q[1]-yb)/fh)
        R3=[ex]+ho;fl2=np.concatenate(R3);uv2=np.array([[q@t,q[1]] for q in fl2]);e=np.cumsum([len(q) for q in R3]).astype(np.uint32)
        ti=earcut.triangulate_float64(uv2,e).reshape(-1,3)
        V=[]
        for q in fl2:
            u,v=pr(q);y=q[1]
            if y<yb+.35: y=gm;v=(gm-yb)/fh
            V.append((q[0],y,q[2],*n,u,v,L[lay],shop,min(230,int(lit*(1+lv*.7))),int(lv*255)))
        I=[]
        for a,b_,d in ti:
            A,B_,C=uv2[a],uv2[b_],uv2[d]
            if (B_[0]-A[0])*(C[1]-A[1])-(B_[1]-A[1])*(C[0]-A[0])<0: b_,d=d,b_
            I+=[a,b_,d]
        emit(o,0,V,I);stat[lay]+=1
        if front and w_>2.6 and y1-y0>5 and low: fronts.append(dict(o=o,m=m2,n=nn,t=t[[0,2]],w=w_,y0=max(yb,gr),y1=y1,fh=fh,riv=riv,st=st,com=com))
    # 屋上のもの
    roofs=[r for r in roofs if r[3]>.97 and r[0]>30]
    if roofs and st!='house':
        r=max(roofs,key=lambda r:r[0]*(.4+r[2](*r[1].centroid.coords[0])/max(yt,1)));q=r[1].buffer(-1.8)
        k=0
        for tr in range(14):
            if q.is_empty or k>=min(4,1+int(r[0]/70)): break
            a,b0,c0,d=q.bounds;x,z=rnd.uniform(a,c0),rnd.uniform(b0,d)
            if not q.contains(Point(x,z)): continue
            y=r[2](x,z);k+=1;e=np.array(shapely.minimum_rotated_rectangle(b['fp']).exterior.coords);rot=math.atan2(-(e[1]-e[0])[1],(e[1]-e[0])[0])
            z_=rnd.random()
            if k==1 and r[0]>110: bx(o,(x,y+1.4,z),(3.4,2.8,3),'gray',rot,0,0,L['blank'],bottom=False)
            elif z_<.25: tube(o,(x,y+.5,z),(x,y+2.4,z),1,1,'cream',8);bx(o,(x,y+.25,z),(1.4,.5,1.4),'dgray',rot,bottom=False)
            else: bx(o,(x,y+.7,z),(rnd.choice((1.2,2.4,3.4)),1.3,1),'steel',rot,0,0,L['metal'],bottom=False)
            q=q.difference(Point(x,z).buffer(3))
print(stat)
# ---- 看板 ----
cells=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cells.json')))
glowx=np.zeros((2,256,3))
def board(o,c,n,t,w,h,cell,d=.35,both=False,glow=150,crop=True,anim=0):
    # c=中心(x,y,z) n=表の向き t=右向き
    x,y,a,b=cells[cell]['r'];
    if crop:
        ar=w/h;ca=a/b
        if ar<ca*.62: k=a*(1-ar/(ca*.62));x+=k/2;a-=k
        elif ar>ca*1.25: k=b*(1-(ca*1.25)/ar);y+=k/2;b-=k
    u0,u1,v0,v1=(x+2)/ATW,(x+a-2)/ATW,(y+2)/ATH,(y+b-2)/ATH;N=np.array([n[0],0,n[1]]);S=np.array([t[0],0,t[1]]);U=np.array([0,1,0]);C=np.array(c,float)
    at=(c[0],c[2]);f=lambda s,u,q:tuple(C+S*s*w/2+U*u*h/2+N*q*d/2)
    quad(o,1,[f(-1,-1,1),f(1,-1,1),f(1,1,1),f(-1,1,1)],[(u0,v1),(u1,v1),(u1,v0),(u0,v0)],(glow,anim,0,0),at)
    if both: quad(o,1,[f(1,-1,-1),f(-1,-1,-1),f(-1,1,-1),f(1,1,-1)],[(u0,v1),(u1,v1),(u1,v0),(u0,v0)],(glow,anim,0,0),at)
    else: quad(o,1,[f(1,-1,-1),f(-1,-1,-1),f(-1,1,-1),f(1,1,-1)],[sw(11)]*4,(0,0,0,0),at)
    for p in([f(1,-1,1),f(1,-1,-1),f(1,1,-1),f(1,1,1)],[f(-1,-1,-1),f(-1,-1,1),f(-1,1,1),f(-1,1,-1)],[f(-1,1,1),f(1,1,1),f(1,1,-1),f(-1,1,-1)],[f(-1,-1,-1),f(1,-1,-1),f(1,-1,1),f(-1,-1,1)]):
        quad(o,1,p,[sw(cells[cell].get('e',11))]*4,(glow//3,anim,0,0),at)
    if abs(c[2])<34:
        k=int((c[0]-X0)/(X1-X0)*256);s_=0 if c[2]<0 else 1
        for j in range(-6,7):
            if 0<=k+j<256: glowx[s_,k+j]+=np.array(cells[cell]['c'])*math.exp(-(j/(1.5+w/6))**2)*w*h/60
used=set();ns=collections.Counter()
Vc=[k for k in cells if k[0]=='V'];Sc=[k for k in cells if k[0]=='S' and k!='SW'];Wc=[k for k in cells if k[0]=='W'];Hc=[k for k in cells if k[0]=='H']
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'heroes.py')).read())
bag={}
def pick(k,L_):
    if not bag.get(k): bag[k]=L_[:];rnd.shuffle(bag[k])
    return bag[k].pop()
for f in fronts:
    if (f['o']['id'],round(f['n'][0]),round(f['n'][1])) in used: continue
    p=Point(*f['m']);dp=p.distance(busy);ds=p.distance(soe);dc=math.hypot(f['m'][0]*.6,f['m'][1])
    sc=max(1.2-dp/14,1-ds/16,1.15 if f['riv'] else 0,.35-dc/900)*(1.15-dc/520)*(1 if f['com'] else .55)
    if rnd.random()>sc: continue
    o=f['o'];m,n,t=f['m'],f['n'],f['t'];y0=f['y0'];H_=f['y1']-y0;w_=f['w'];top=f['y1']-.6;lo=y0+f['fh']+.2
    N3=lambda s,y,q:(m[0]+t[0]*s+n[0]*q,y,m[1]+t[1]*s+n[1]*q)
    # 袖看板
    if not f['riv'] and top-lo>3:
        near_=lively(m[0]+n[0]*2,m[1]+n[1]*2);cnt=1+(rnd.random()<near_*.9)+(w_>9 and rnd.random()<near_*.7);side_=[w_/2-.4,-(w_/2-.4),0][:cnt] if rnd.random()<.5 else [-(w_/2-.4),w_/2-.4,0][:cnt]
        for s in side_:
            y=lo+rnd.uniform(0,.8);lim_=min(top,lo+rnd.uniform(6,10+7*near_))
            while lim_-y>2.6:
                ww=rnd.uniform(.85,1.45);hs=min(lim_-y,ww*rnd.uniform(3.4,4.6))
                if hs<2.4: break
                board(o,N3(s,y+hs/2,.35+ww/2),t,-n,ww,hs,pick('V',Vc),.28,True,170,anim=rnd.choice((0,0,0,1)));ns['v']+=1;y+=hs+.15
                if rnd.random()>.35+.5*near_: break
    # 壁の看板
    if w_>3.4 and top-lo>2.4 and rnd.random()<(.95 if f['riv'] else .75*sc+.2):
        y=lo+.2;c=0;W_=min(w_*.88,16)
        lim=top if f['riv'] else min(top,lo+rnd.choice((3,5,9,12)))
        while y<lim-1.8 and c<4:
            r=W_/(lim-y)
            if r>1.55 or (rnd.random()<.4 and W_>5): a=2.0;k=pick('W',Wc)
            elif r>.75 or W_>7: a=1.0;k=pick('S',Sc)
            else: a=.62;k=pick('S',Sc)
            if W_>9 and rnd.random()<.6: a=2.0;k=pick('H',Hc)
            h_=min(W_/a,lim-y);
            if h_<1.4: break
            board(o,N3(0,y+h_/2,.3),n,t,W_,h_,k,.35,glow=130);y+=h_+rnd.uniform(.3,1.4);c+=1;ns['w']+=1
            if not f['riv'] and rnd.random()<.55: break
    # 屋上の看板
    if H_>16 and w_>7 and rnd.random()<(.35 if f['riv'] or abs(f['m'][0]+88)<30 else .12):
        W_=min(w_*.8,13);h_=W_/2;board(o,N3(0,f['y1']+.8+h_/2,-1.2),n,t,W_,h_,pick('H',Hc),.6,glow=150);ns['r']+=1
        for s in(-.35,.35): bx(o,N3(W_*s,f['y1']+.4,-1.2),(.2,1.0,.2),'dgray')
print('signs',ns)
# ---- アーケード ----
for i in ARC:
    b=B[i];fp=b['fp'];q=shapely.minimum_rotated_rectangle(fp);c=np.array(q.exterior.coords)
    e=[c[1]-c[0],c[2]-c[1]];ax=e[0] if np.hypot(*e[0])>np.hypot(*e[1]) else e[1];ax/=np.hypot(*ax)
    if ax[1]<0: ax=-ax
    z0,z1=fp.bounds[1],fp.bounds[3];n=max(1,round((z1-z0)/12));top=b['h'];
    for k in range(n):
        za,zb=max(z0,Z0)+(z1-max(z0,Z0))*k/n,max(z0,Z0)+(z1-max(z0,Z0))*(k+1)/n
        def span(z):
            l=fp.intersection(LineString([(-400,z),(500,z)]));return l.bounds[0],l.bounds[2]
        def sp2(z):
            a,b_=span(min(max(z,z0+.3),z1-.3));m=(a+b_)/2;hw=min((b_-a)/2,5.2);return m-hw,m+hw
        (a0,a1),(b0,b1)=sp2(za+.2),sp2(zb-.2)
        if a1-a0>9.5 or b1-b0>9.5:
            pass
        cx,cz=(a0+a1+b0+b1)/4,(za+zb)/2;y=ground(cx,cz)
        o=obj('arcade',round(cx,2),round(y,2),round(cz,2),top,[[a0,za],[a1,za],[b1,zb],[b0,zb]])
        o['fp']=[[round(float(p),2) for p in q] for q in o['fp']];K=6;hw=top-1.6
        P=[]
        for z,(l,r) in((za,(a0,a1)),(zb,(b0,b1))): P.append([(l+(r-l)*(1-math.cos(math.pi*j/K))/2,y+hw+1.6*math.sin(math.pi*j/K),z) for j in range(K+1)])
        for j in range(K):
            f=[P[0][j],P[1][j],P[1][j+1],P[0][j+1]]
            uv=[(0,j/K),((zb-za)/6,j/K),((zb-za)/6,(j+1)/K),(0,(j+1)/K)];quad(o,0,f[::-1] if False else f,uv,(L['arcade'],0,0,0));quad(o,0,f[::-1],uv[::-1],(L['arcade'],0,0,0))
        for l,z in((a0,za),(a1,za)): bx(o,(l,y+hw/2,z),(.22,hw,.22),'cream',bottom=False)
        if k%2==0: board(o,((a0+a1)/2,y+hw-.7,za+.1),(0,-1),(-1,0),min(5,a1-a0-1),1.5,'W%d'%(k//2%12),.25,True,170)
    # 入口の飾り
# ---- 高速道路 ----
hw=[g for r,g in seg if r['class']=='motorway' and g.intersects(AREA)]
nh=0
pierblk=unary_union([bu.buffer(1),corr,river]);seen=[]
hl=shapely.line_merge(unary_union([g.intersection(AREA) for g in hw]))
for l in sorted(getattr(hl,'geoms',[hl]),key=lambda l:-l.length):
    if l.length<12: continue
    l=shapely.simplify(l,.3);n=max(1,round(l.length/28));N=12
    if any(l.buffer(2).intersection(s_).area>.7*l.buffer(2).area for s_ in seen): continue
    seen.append(l.buffer(5))
    for k in range(n):
        q=[l.interpolate((k+j/4)/n,normalized=True) for j in range(5)];m=q[2];W_=9.2;y=ground(m.x,m.y)
        D=11.0
        o=obj('highway',round(m.x,2),round(y,2),round(m.y,2),D+1.2);dirs=[]
        for j in range(5):
            a,b_=l.interpolate(max(0,(k+j/4)/n*l.length-1)),l.interpolate(min(l.length,(k+j/4)/n*l.length+1));d=np.array([b_.x-a.x,b_.y-a.y]);dirs.append(d/np.hypot(*d))
        e=[[(p.x-d[1]*s_*W_/2,p.y+d[0]*s_*W_/2) for p,d in zip(q,dirs)] for s_ in(-1,1)]
        o['fp']=[[round(x,2),round(z,2)] for x,z in e[0]+e[1][::-1]]
        yf=lambda p:ground(*p)+D
        for j in range(4):
            a,b_,c,d=e[0][j],e[0][j+1],e[1][j+1],e[1][j]     # 左前 左奥 右奥 右前
            def F(ps,ys,layer,us=8): quad(o,0,[(p[0],yf(p)+y_,p[1]) for p,y_ in zip(ps,ys)],[(p[0]/us,p[1]/us) for p in ps] if len(set(ys))==1 else [(0,ys[0]/3),(2,ys[1]/3),(2,ys[2]/3),(0,ys[3]/3)],(layer,0,0,0))
            F([d,c,b_,a],[0]*4,L['asphalt']);F([a,b_,c,d],[-1.4]*4,L['quay'])
            F([a,b_,b_,a],[-1.4,-1.4,1,1],L['quay']);F([c,d,d,c],[-1.4,-1.4,1,1],L['quay']);F([b_,a,a,b_],[0,0,1,1],L['quay']);F([d,c,c,d],[0,0,1,1],L['quay'])
        d=dirs[0];p=q[0]
        if not pierblk.contains(p):
            r=math.atan2(-(d[0]),-d[1]);g_=ground(p.x,p.y);bx(o,(p.x,g_+4.4,p.y),(2.4,9.2,2),'gray',r,0,0,L['quay'],bottom=False);bx(o,(p.x,g_+9.0,p.y),(8,1.4,2.2),'gray',r,0,0,L['quay'])
        nh+=1
print('highway',nh)
# ---- 並木、灯り、提灯 ----
def tree_(x,z,s=1):
    y=ground(x,z);g=rnd.uniform(.75,1.1);o=obj('tree',round(x,2),round(y,2),round(z,2),round(8*s,1),[[x-.4,z-.4],[x+.4,z-.4],[x+.4,z+.4],[x-.4,z+.4]],(g,g,g*.85));o['fp']=[[round(a,2) for a in q] for q in o['fp']]
    tube(o,(x,y,z),(x,y+3.5*s,z),.2*s,.12*s,'brown',6,cap=False)
    for k,(h,r) in enumerate(((3.6,1.9),(5.3,1.6),(7,1.0))):
        P=[];N=[];I=[];n=7;off=rnd.random()
        V=[]
        for i,(yy,rr) in enumerate(((-1.1,.45),(0,1),(1.3,.05))):
            for j in range(n): a=2*math.pi*(j+off)/n;rr2=rr*r*s*(1+.18*math.sin(j*2.7+k));V.append((x+math.cos(a)*rr2,y+(h+yy*r*.75)*s,z+math.sin(a)*rr2,math.cos(a)*.8,(.6,.35,-.2)[2-i] if i!=1 else .3,math.sin(a)*.8,j/3.5,i*.5,L['leaf'],0,0,0))
        for i in range(2):
            for j in range(n):
                a=i*n+j;b_=i*n+(j+1)%n;I+=[a,a+n,b_,b_,a+n,b_+n]
        emit(o,0,V,I)
nt=0;okw=walk.buffer(-.4).difference(unary_union([g.buffer(4) for g in crs]+[Polygon()]))
for x in(-106.5,-69.5):
    for z in np.arange(Z0+6,Z1-5,9):
        if okw.contains(Point(x,z)) and not approach.contains(Point(x,z)): tree_(x,z,rnd.uniform(.9,1.15));nt+=1
def lamp(x,z,y,h=6,col='dgray'):
    o=obj('lamp',round(x,2),round(y,2),round(z,2),h);tube(o,(x,y,z),(x,y+h,z),.09,.06,col,6,cap=False);bx(o,(x,y+h,z),(.9,.14,.3),'lamp',0,200)
for x in(-105.6,-70.4):
    for z in np.arange(Z0+10,Z1-5,27):
        if okw.contains(Point(x,z)): lamp(x,z,ground(x,z),8)
nl=0
lz=shapely.prepared.prep(lowz.buffer(-.2));bs=shapely.prepared.prep(brg.buffer(1))
for off in(.9,):
    for p in geoms(river.buffer(off,join_style=2)):
        r=p.exterior;t=0
        while t<r.length:
            q=r.interpolate(t)
            if lz.contains(q) and not bs.contains(q):
                if int(t/2.2)%6==0: tube(None,(q.x,LOW,q.y),(q.x,LOW+3.1,q.y),.05,.05,'dgray',5,cap=False)
                ball(None,(q.x,LOW+2.75-.16*math.sin(math.pi*((t/2.2)%6)/6),q.y),.21,'red' if int(t/2.2)%2 else 'lamp',5,3,(1,1.25,1),glow=210);nl+=1
            t+=2.2
print('trees',nt,'lanterns',nl)
# ---- 書き出し ----
chunks=[];vb=bytearray();ib=bytearray();rng=collections.defaultdict(list)
for key in sorted(tris):
    cur=[];items=sorted(tris[key],key=lambda q:q[0])
    parts=[];nv=0
    for it in items:
        if nv+len(it[1])>65000: parts.append(cur);cur=[];nv=0
        cur.append(it);nv+=len(it[1])
    parts.append(cur)
    for part in parts:
        ci=len(chunks);dt=np.dtype([('p','<i2',4),('n','i1',4),('uv','<i2',2),('a','u1',4)])
        n=sum(len(q[1]) for q in part);A=np.zeros(n,dt);ix=[];k=0;mn=np.full(3,1e9);mx=-mn
        flat=np.array([v for q in part for v in q[1]]);ids=np.concatenate([np.full(len(q[1]),q[0]) for q in part])
        A['p'][:,:3]=np.round(flat[:,:3]*50);A['p'][:,3]=ids;A['n'][:,:3]=np.round(flat[:,3:6]/np.maximum(np.linalg.norm(flat[:,3:6],axis=1,keepdims=True),1e-6)*127)
        A['uv']=np.clip(np.round(flat[:,6:8]*(256 if key[2]==0 else 32767)),-32768,32767);A['a']=flat[:,8:12]
        # 同じ頂点をまとめる
        for _,V,I in part: ix+= [k+j for j in I];k+=len(V)
        un,inv=np.unique(A,return_inverse=True);o1=np.array(ix)
        first=np.full(len(un),1<<30);np.minimum.at(first,inv.ravel(),np.arange(n));order=np.argsort(first);rank=np.empty_like(order);rank[order]=np.arange(len(order))
        A=un[order];ix=rank[inv.ravel()[o1]]
        # 部品ごとの範囲
        s_=0;last=None
        for i_,V,I in part:
            if i_!=last: rng[i_].append([ci,s_,0]);last=i_
            rng[i_][-1][2]+=len(I);s_+=len(I)
        chunks.append(dict(mat=key[2],v=len(vb),nv=len(A),i=len(ib),ni=len(ix),min=[round(float(q),1) for q in flat[:,:3].min(0)],max=[round(float(q),1) for q in flat[:,:3].max(0)]))
        vb+=A.tobytes();ib+=ix.astype('<u2').tobytes()
        if len(ib)%4: ib+=b'\0\0'
# 地面の高さ（2m ます。0.02m きざみ）と種類
st=2;nx=int((X1-X0)/st)+1;nz=int((Z1-Z0)/st)+1
Gd=np.zeros((nz,nx),'<i2');Gb=np.zeros((nz,nx),'<i2');Gt=np.zeros((nz,nx),'u1')
xx,zz=np.meshgrid(X0+np.arange(nx)*st,Z0+np.arange(nz)*st)
C=lambda g:shapely.contains_xy(g,xx,zz)
Gd[:]=np.round(np.vectorize(ground)(xx.astype(float),zz.astype(float))*50);Gt[C(asph)]=1;Gt[C(walk)]=2;Gt[C(pedz)]=3
m=C(corr.buffer(.6));Gd[m]=round(UP*50);Gt[m]=4;m=C(lowz.buffer(.01));Gd[m]=round(LOW*50);Gt[m]=4;m=C(river);Gd[m]=round(WATER*50);Gt[m]=5
Gb[:]=Gd
for g,fy in bdeck:
    m=C(g)
    for i,j in zip(*np.where(m)): Gb[i,j]=round(fy(xx[i,j],zz[i,j])*50)
wv=[];wi=[]
for v,t in water:
    k=len(wv)//2;wv+=[round(float(q),2) for q in v.ravel()]
    for a,b_,c in t:
        A,B_,C_=v[a],v[b_],v[c]
        if (B_[0]-A[0])*(C_[1]-A[1])-(B_[1]-A[1])*(C_[0]-A[0])>0: b_,c=c,b_
        wi+=[int(k+a),int(k+b_),int(k+c)]
glowx=np.clip(glowx/ max(np.percentile(glowx.max(2),92),1e-6),0,1)
for o in objs: 
    o['r']=rng[o['id']];o['tint']=[round(q,3) for q in o['tint']]
    for k in('_i',): o.pop(k,None)
    if o['tint']==[1,1,1]: del o['tint']
bins=[bytes(vb),bytes(ib),Gd.tobytes(),Gb.tobytes(),Gt.tobytes()]
off=[0]
for q in bins: off.append(off[-1]+len(q)+(-len(q)%4))
import gzip
with open(OUT+'/town.bin.gz','wb') as f: f.write(gzip.compress(b''.join(q+b'\0'*(-len(q)%4) for q in bins),9,mtime=0))
def cl(o): return {k:v for k,v in o.items() if v is not None}
json.dump(dict(name='doutonbori',version=sys.argv[3] if len(sys.argv)>3 else 'dev',origin=dict(lat=LAT0,lon=LON0),bounds=[X0,Z0,X1,Z1],water=dict(y=WATER,v=wv,i=wi,glow=np.round(glowx*255).astype(int).reshape(-1).tolist()),
  ground=dict(step=st,nx=nx,nz=nz,x0=X0,z0=Z0),off=off,chunks=chunks,objects=[cl(o) for o in objs]),open(OUT+'/town.json','w'),ensure_ascii=False,separators=(',',':'),default=float)
print('objects',collections.Counter(o['kind'] for o in objs),'chunks',len(chunks),'tris',sum(c['ni'] for c in chunks)//3,'verts',sum(c['nv'] for c in chunks),'bin',off[-1],'json',os.path.getsize(OUT+'/town.json'))

for k,v in TALLY.most_common(28): print(v,k)
