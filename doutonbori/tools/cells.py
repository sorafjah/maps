# 看板の画像（4096×2048）のます割り。色 c は川に映る光に使う
import json,colorsys
c={}
def add(k,x,y,w,h,col,e=11): c[k]=dict(r=[x,y,w,h],c=[int(col[i:i+2],16)/255 for i in(1,3,5)],e=e)
add('T0',0,0,1024,2048,'#4ab8ff',5+1)
V='#ff4030 #ffb020 #fff0d0 #30c070 #ff60a0 #4090ff #ff7020 #ffe040 #e02030 #60d0ff #c060ff #ffffff #ff5040 #ffd070 #40d0b0 #ff80c0 #f04020 #fff080 #5080ff #ff9040 #e04080 #a0e040 #ff3030 #ffe0b0'.split()
for i in range(24): add(f'V{i}',1024+i*128,0,128,512,V[i])
S='#ffb040 #ff5060 #60c0ff #ffe060 #ff80b0 #60d090'.split()
for i in range(6): add(f'S{i}',1024+i*512,512,512,512,S[i])
W='#ff4030 #ffd040 #ffffff #40b0ff #ff70a0 #60d070 #ff8030 #b070ff #fff0c0 #f03040 #40d0d0 #ffb050'.split()
for i in range(12): add(f'W{i}',1024+(i%6)*512,1024+(i//6)*256,512,256,W[i])
add('H0',1024,1536,1024,512,'#ff7050');add('H1',2048,1536,1024,512,'#50a0ff')
add('H2',3072,1536,768,256,'#ffd050');add('H3',3072,1792,768,256,'#ff60a0')
for i in range(1): add('M0',3840,1536,256,256,'#ffffff')
json.dump(c,open(__file__.replace('cells.py','cells.json'),'w'))
