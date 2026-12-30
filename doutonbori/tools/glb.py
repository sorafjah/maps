# town/ のデータから、建物1軒＝1ノードのふつうの GLB を作る（Blender などで使う用）。 python3 glb.py <town> <出力.glb>
import json,gzip,struct,sys,io,numpy as np
from PIL import Image
D,OUT=sys.argv[1:3];MERGE=len(sys.argv)>3;M=json.load(open(D+'/town.json'));buf=gzip.open(D+'/town.bin.gz').read();oV,oI=M['off'][:2]
dt=np.dtype([('p','<i2',3),('id','<u2'),('n','i1',4),('uv','<i2',2),('a','u1',4)])
C=[]
for c in M['chunks']:
    A=np.frombuffer(buf,dt,c['nv'],oV+c['v']);I=np.frombuffer(buf,'<u2',c['ni'],oI+c['i']).reshape(-1,3)
    F=np.concatenate([A['p']*.02,A['n'][:,:3]/127,A['uv']/(256. if c['mat']==0 else 32767.)],1).astype('f4');C.append((c['mat'],F,A['a'],I,A['id']))
tri={}  # id -> {材質: [三角×3×8]}
def add(i,k,T): tri.setdefault(i,{}).setdefault(k,[]).append(T)
def clip(T,v,keep):  # vU.y で切る
    o=[]
    for t in T:
        q=[]
        for a,b in zip(t,np.roll(t,-1,0)):
            ia=(a[7]<v)==keep;ib=(b[7]<v)==keep
            if ia:q.append(a)
            if ia!=ib:q.append(a+(b-a)*((v-a[7])/(b[7]-a[7])))
        for j in range(1,len(q)-1):o.append([q[0],q[j],q[j+1]])
    return np.array(o,'f4').reshape(-1,3,8)
for mat,F,a,I,ids in C:
    T=F[I];lay=a[I[:,0],0];sp=a[I[:,0],1].astype(int) if mat==0 else None;oi=ids[I[:,0]]
    order=np.argsort(oi,kind='stable');cut=np.flatnonzero(np.diff(oi[order]))+1
    for g in np.split(order,cut):
        i=int(oi[g[0]])
        if mat==1: add(i,'signs',T[g]);continue
        for l in np.unique(lay[g]):
            for s in np.unique(sp[g][lay[g]==l]):
                t=T[g][(lay[g]==l)&(sp[g]==s)].copy()
                def tex(t,l,row=None,base=0):
                    if len(t)==0:return
                    t=t.copy();t[...,6]/=4
                    t[...,7]=-t[...,7]/4 if row is None else (row+1-np.clip(t[...,7]-base,.015,.985))/4
                    add(i,int(l),t)
                if s:
                    two=s>16;k=(s-16 if two else s)-1;top=2 if two else 1
                    a1=clip(t,1,True);tex(a1,13+k//4,k%4,0)
                    if two: k2=(k+5)%12;tex(clip(clip(t,2,True),1,False),13+k2//4,k2%4,1)
                    t=clip(t,top,False)
                tex(t,l)
# ---- GLB ----
bl=bytearray();bv=[];ac=[];nodes=[];meshes=[]
def view(b,target=None):
    while len(bl)%4: bl.append(0)
    bv.append(dict(buffer=0,byteOffset=len(bl),byteLength=len(b),**({'target':target} if target else {})));bl.extend(b);return len(bv)-1
im=Image.open(D+'/facade.webp').convert('RGB');sg=Image.open(D+'/signs.webp').convert('RGB').resize((2048,1024),Image.LANCZOS)
images=[];texs=[];mats=[];mid={}
def jpg(i,q): b=io.BytesIO();i.save(b,'JPEG',quality=q);return b.getvalue()
def material(k):
    if k in mid:return mid[k]
    if k=='water': m=dict(name='water',pbrMetallicRoughness=dict(baseColorFactor=[.05,.14,.12,1],metallicFactor=0,roughnessFactor=.25))
    else:
        t=jpg(sg,86) if k=='signs' else jpg(im.crop((k%6*512,k//6*512,k%6*512+512,k//6*512+512)).resize((512,512) if 13<=k<17 else (256,256),Image.LANCZOS),84)
        images.append(dict(bufferView=view(t),mimeType='image/jpeg'));texs.append(dict(source=len(images)-1,sampler=0))
        m=dict(name='signs' if k=='signs' else 'wall%02d'%k,pbrMetallicRoughness=dict(baseColorTexture=dict(index=len(texs)-1),metallicFactor=0,roughnessFactor=.9))
    mats.append(m);mid[k]=len(mats)-1;return mid[k]
def acc(x,ct,ty,target,mm=False,norm=False):
    d=dict(bufferView=view(x.tobytes(),target),componentType=ct,count=len(x),type=ty)
    if mm:d.update(min=[float(q) for q in x.min(0)],max=[float(q) for q in x.max(0)])
    if norm:d['normalized']=True
    ac.append(d);return len(ac)-1
O={o['id']:o for o in M['objects']};nt=0
def node(name,parts,org,tint,extras=None):
    global nt
    pr=[]
    for k,T in parts.items():
        T=np.concatenate(T).reshape(-1,8) if not isinstance(T,np.ndarray) else T.reshape(-1,8)
        if len(T)==0:continue
        T=T.copy();T[:,:3]-=org;T=np.round(T,4).astype('f4');u,inv=np.unique(T,axis=0,return_inverse=True);inv=inv.ravel()
        n=u[:,3:6]/np.maximum(np.linalg.norm(u[:,3:6],axis=1,keepdims=True),1e-6);at=dict(POSITION=acc(u[:,:3],5126,'VEC3',34962,True),NORMAL=acc(n.astype('f4'),5126,'VEC3',34962),TEXCOORD_0=acc(u[:,6:8],5126,'VEC2',34962))
        if k not in('signs','water') and (k<=9 or k in(12,24)) and tint: at['COLOR_0']=acc(np.tile(np.array([*[min(255,int(q*255)) for q in tint],255],'u1'),(len(u),1)),5121,'VEC4',34962,False,True)
        ix=inv.astype('<u2' if len(u)<65536 else '<u4');pr.append(dict(attributes=at,indices=acc(ix,5123 if len(u)<65536 else 5125,'SCALAR',34963),material=material(k)));nt+=len(ix)//3
    if not pr:return
    meshes.append(dict(name=name,primitives=pr));nodes.append(dict(name=name,mesh=len(meshes)-1,translation=[float(q) for q in org],**({'extras':extras} if extras else {})))
if MERGE:   # 見るだけ用：材質ごとに1つにまとめる
    al={}
    for i in tri:
        tn=O[i].get('tint') if i in O else None
        for k,T in tri[i].items(): al.setdefault(k,[]).append((np.concatenate(T).reshape(-1,8),tn))
    for k,L_ in al.items():
        T=np.concatenate([t for t,_ in L_]);col=np.concatenate([np.tile(np.array(([min(255,int(q*255)) for q in tn] if tn and (k!='signs') and (k<=9 or k in(12,24)) else [255]*3)+[255],'u1'),(len(t),1)) for t,tn in L_])
        A=np.zeros(len(T),[('f','<f4',8),('c','u1',4)]);A['f']=np.round(T,4);A['c']=col;u,inv=np.unique(A,return_inverse=True);f=u['f'].copy();n=f[:,3:6]/np.maximum(np.linalg.norm(f[:,3:6],axis=1,keepdims=True),1e-6)
        meshes.append(dict(primitives=[dict(attributes=dict(POSITION=acc(f[:,:3].copy(),5126,'VEC3',34962,True),NORMAL=acc(n.astype('f4'),5126,'VEC3',34962),TEXCOORD_0=acc(f[:,6:8].copy(),5126,'VEC2',34962),**({} if k=='signs' or not(k<=9 or k in(12,24)) else {'COLOR_0':acc(u['c'].copy(),5121,'VEC4',34962,False,True)})),indices=acc(inv.ravel().astype('<u4'),5125,'SCALAR',34963),material=material(k))]));nodes.append(dict(name=str(k),mesh=len(meshes)-1))
    tri={}
for i in sorted(tri):
    o=O.get(i)
    if not o: node('ground',tri[i],np.zeros(3),None)
    else: node('%s_%04d'%(o['kind'],i),tri[i],np.array([o['x'],o['y'],o['z']],'f4'),o.get('tint'),dict(kind=o['kind'],height=o['h'],**({'floors':o['floors'],'plateau':o['plateau']} if 'plateau' in o else {})))
w=M['water'];v=np.array(w['v'],'f4').reshape(-1,2);p=np.array([[x,w['y'],z,0,1,0,x/8,z/8] for x,z in v],'f4')[np.array(w['i'])];node('water',{'water':[p]},np.zeros(3),None)
J=dict(asset=dict(version='2.0',generator='doutonbori/tools/glb.py',copyright='「3D都市モデル（Project PLATEAU）大阪市（2025年度）」（国土交通省）、「地理院タイル」（国土地理院）を加工して作成 / (c) OpenStreetMap contributors (ODbL)'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,materials=mats,textures=texs,images=images,samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],accessors=ac,bufferViews=bv,buffers=[dict(byteLength=len(bl)+(-len(bl)%4))])
j=json.dumps(J,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*(-len(j)%4);bl+=b'\0'*(-len(bl)%4)
open(OUT,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(j)+8+len(bl))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(bl),0x004E4942)+bl)
print('nodes',len(nodes),'tris',nt,'MB',round((len(j)+len(bl))/1e6,1))
