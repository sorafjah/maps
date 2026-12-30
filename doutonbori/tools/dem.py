import math,urllib.request,io,numpy as np
from PIL import Image
LAT0,LON0=34.66905,135.50130
def tile(z,lon,lat):
    n=2**z;return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
z=15;C={}
def get(x,y,k='dem5a_png'):
    if (x,y) not in C:
        try: a=np.array(Image.open(io.BytesIO(urllib.request.urlopen(f'https://cyberjapandata.gsi.go.jp/xyz/{k}/{z}/{x}/{y}.png').read())).convert('RGB')).astype(int)
        except Exception as e: print(x,y,e);a=np.full((256,256,3),[128,0,0])
        v=a[...,0]*65536+a[...,1]*256+a[...,2];h=np.where(v<2**23,v*.01,(v-2**24)*.01);h[v==2**23]=np.nan;C[x,y]=h
    return C[x,y]
xs=np.arange(-420,561,5);zs=np.arange(-420,421,5)
H=np.zeros((len(zs),len(xs)))
for i,zz in enumerate(zs):
    for j,xx in enumerate(xs):
        tx,ty=tile(z,LON0+xx/91560,LAT0-zz/110940);px=int(tx*256);py=int(ty*256);H[i,j]=get(px//256,py//256)[py%256,px%256]
np.save('dem.npy',H);print(np.isnan(H).mean(),np.nanmin(H),np.nanmax(H))
for i in range(0,len(zs),8): print(zs[i],' '.join('  nan' if np.isnan(v) else f'{v:5.1f}' for v in H[i,::10]))
