exec(open('dem.py').read().split('xs=np.arange')[0])
xs=np.arange(-1100,1221,10);zs=np.arange(-1060,1021,10);H=np.zeros((len(zs),len(xs)))
for i,zz in enumerate(zs):
    for j,xx in enumerate(xs):
        tx,ty=tile(z,LON0+xx/91560,LAT0-zz/110940);px=int(tx*256);py=int(ty*256);H[i,j]=get(px//256,py//256)[py%256,px%256]
np.save('dem2.npy',H);print(np.isnan(H).mean(),np.nanmin(H),np.nanmax(H))
for i in range(0,len(zs),16): print(zs[i],' '.join(' nan' if np.isnan(v) else f'{v:4.1f}' for v in H[i,::12]))
