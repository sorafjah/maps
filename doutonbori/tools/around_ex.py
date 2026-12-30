# まわりの町（外側）の建物と道を PLATEAU から取り出す
import glob,sys,lxml.etree as E,numpy as np,pickle,collections
from multiprocessing import Pool
from shapely.geometry import Polygon,box
N={'b':'http://www.opengis.net/citygml/building/2.0','g':'http://www.opengis.net/gml','t':'http://www.opengis.net/citygml/transportation/2.0'}
LAT0,LON0=34.66905,135.50130
A=box(-345,-300,465,262);O=box(-1045,-1000,1165,962)
def ring(e):
    v=np.array(list(map(float,e.text.split()))).reshape(-1,3);return np.stack([(v[:,1]-LON0)*91560,v[:,2],(LAT0-v[:,0])*110940],1)[:-1]
def run(f):
    out=[]
    if 'bldg' in f:
        for _,b in E.iterparse(f,tag='{%s}Building'%N['b'],huge_tree=True):
            p=b.find('b:lod0FootPrint',N)
            if p is None: p=b.find('b:lod0RoofEdge',N)
            if p is not None:
                r=ring(p.find('.//g:exterior//g:posList',N));P=Polygon(r[:,[0,2]]).buffer(0);c=P.representative_point()
                if O.contains(c) and not A.contains(c):
                    ys=[ring(q)[:,1] for q in b.iterfind('b:lod1Solid//g:exterior//g:posList',N)]
                    if ys:
                        ys=np.concatenate(ys);mh=b.find('b:measuredHeight',N);u=b.find('b:usage',N)
                        out.append((P,float(ys.min()),float(ys.max()),u is not None and u.text or None))
            b.clear()
    else:
        for r in E.parse(f,E.XMLParser(huge_tree=True)).getroot().iterfind('.//t:Road',N):
            for p in r.iterfind('.//g:Polygon',N):
                x=ring(p.find('g:exterior//g:posList',N));h=[ring(i)[:,[0,2]] for i in p.iterfind('g:interior//g:posList',N)]
                P=Polygon(x[:,[0,2]],h).buffer(0)
                if P.intersects(O): out.append(P.intersection(O))
    return f,out
if __name__=='__main__':
    fs=sorted(glob.glob('gml/*.gml'),key=lambda f:'tran' in f)
    with Pool(4) as p: R=p.map(run,fs,chunksize=1)
    B=[b for f,o in R if 'bldg' in f for b in o];T=[t for f,o in R if 'tran' in f for t in o]
    pickle.dump((B,T),open('ex2.pkl','wb'));h=np.array([b[2]-b[1] for b in B]);a=np.array([b[0].area for b in B])
    print(len(B),len(T),np.percentile(h,[5,25,50,75,95,100]),np.percentile(a,[5,25,50,75,95]),((h>12)|(a>150)).sum())
