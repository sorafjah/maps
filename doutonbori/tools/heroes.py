# 川沿いと道頓堀通りの目玉（すべて架空の店・絵）。build.py の中で読み込む
def near(x,z,nz,wmin=5,nx=0):
    c=[f for f in fronts if f['n'][1]*nz+f['n'][0]*nx>.8 and f['w']>=wmin and (f['o']['id'],round(f['n'][0]),round(f['n'][1])) not in used]
    f=min(c,key=lambda f:math.hypot(f['m'][0]-x,(f['m'][1]-z)*1.5));used.add((f['o']['id'],round(f['n'][0]),round(f['n'][1])));return f
def loc(f):
    m,n,t=f['m'],f['n'],f['t'];r=math.atan2(-t[1],t[0]);g=ground(m[0]+n[0]*3,m[1]+n[1]*3) if not f['riv'] else f['y0']
    return (lambda s,y,q:(m[0]+t[0]*s+n[0]*q,g+y,m[1]+t[1]*s+n[1]*q)),r
def signs_on(f,y,cells_,wr=.9):
    P,r=loc(f)
    for k,a in cells_:
        W_=min(f['w']*wr,18);h=W_/a
        if y+h>f['y1']-f['y0']+1.5: break
        board(f['o'],P(0,y+h/2,.35),f['n'],f['t'],W_,h,k,.4,glow=150);y+=h+.5
# 1) 戎橋の南西：空を泳ぐクジラの大看板（川に向く）
c=[f for f in fronts if f['n'][1]<-.8 and f['riv'] and -48<f['m'][0]<-8 and f['w']>5];print('候補',[(round(f['m'][0]),round(f['w'],1),round(f['y1']-f['y0'])) for f in c])
f=max(c,key=lambda f:min(f['w']/.5,f['y1']-f['y0']-2)-abs(f['m'][0]+14)*.12);used.add((f['o']['id'],round(f['n'][0]),round(f['n'][1])));P,r=loc(f);o=f['o'];h=min(26,f['y1']-f['y0']-1,f['w']*1.12/.5);W_=h*.5
board(o,P(0,4.6+h/2,.6),f['n'],f['t'],W_,h,'T0',.7,glow=215,crop=False)
print('hero whale',f['m'],W_,h,f['w'],f['y1']-f['y0'])
# となり
f=near(-28,14,-1,4);signs_on(f,5,[('S2',1),('W3',2),('H1',2)])
# 2) 戎橋の北西・北東・南東の角
for x,z,nz,c in((-20,-16,1,[('H1',2),('S0',1),('W0',2)]),(20,-16,1,[('H0',2),('S4',1),('W4',2)]),(20,14,-1,[('S1',1),('H0',2),('W1',2)]),(36,14,-1,[('H1',2),('S3',1),('W6',2)])):
    f=near(x,z,nz,6);signs_on(f,4.8,c)
# 3) 大きな楕円の観覧車（川の北側、実際の建物の位置。形は簡略、飾りの像は付けない）
f=near(131,-16,1,6);P,r=loc(f);o=f['o'];top=75-3;R1=30;cx=0;cy=top-R1-1;rx=9.5
K=36;pt=lambda a,q,s=1:P(cx+math.cos(a)*rx*s,cy+math.sin(a)*R1*(1 if s==1 else .93),q)
for q in(.9,3.0):
    for i in range(K): tube(o,pt(2*math.pi*i/K,q),pt(2*math.pi*(i+1)/K,q),.42,.42,'yellow',6,glow=170,cap=False)
for i in range(K):
    a=2*math.pi*i/K
    if i%2==0:
        tube(o,pt(a,.9),pt(a,3.0),.16,.16,'yellow',5,glow=90,cap=False)
        c=pt(a,1.95);ball(o,c,1.05,['white','red','sky','orange'][i//2%4],8,6,(1,1.15,1),glow=110)
for y in np.arange(cy-R1+5,cy+R1-2,5):
    x=rx*math.sqrt(max(0,1-((y-cy)/R1)**2))-.4;tube(o,P(-x,y,.9),P(x,y,.9),.13,.13,'gold',5,cap=False)
for s in(-1,1): tube(o,P(s*3.4,f['y1']-f['y0']-8,.2),P(s*3.4,cy+R1*.9,.9),.35,.3,'gold',6,cap=False)
signs_on(f,4.6,[('W7',2)],.8)
# ---- 立体の看板 ----
def tanuki(o,P,r,s=1):      # 太鼓をたたくタヌキ
    b=lambda x,y,q,rr,c,sc=(1,1,1),g=60: ball(o,P(x*s,y*s,q*s),rr*s,c,14,10,sc,g,r)
    b(0,2.0,1.6,1.9,'brown',(1,1.05,.85));b(0,1.9,2.35,1.45,'cream',(1,1.05,.75));b(0,4.6,1.7,1.35,'brown',(1.12,.95,.9));b(0,4.3,2.6,.62,'cream',(1.1,.8,.7));b(0,4.5,3.05,.2,'black')
    for q in(-1,1):
        b(q*.95,5.75,1.6,.45,'brown');b(q*.52,4.95,2.6,.42,'black',(1,1.1,.5));b(q*.5,5.0,2.86,.15,'white');b(q*1.7,2.9,2.4,.55,'brown',(.8,1.3,1.2));b(q*1.0,.35,2.2,.6,'brown',(1,.7,1.4))
    tube(o,P(0,1.6*s,3.0*s),P(0,1.6*s,3.9*s),1.15*s,1.15*s,'red',16,60);tube(o,P(0,1.6*s,3.86*s),P(0,1.6*s,3.98*s),1.0*s,1.0*s,'ivory',16,90)
    b(0,5.85,1.7,.85,'dgreen',(1.2,.35,1.1));b(0,6.15,1.7,.4,'dgreen')
def elephant(o,P,r,s=1):    # カレー鍋を持つゾウの顔
    b=lambda x,y,q,rr,c,sc=(1,1,1),g=60: ball(o,P(x*s,y*s,q*s),rr*s,c,14,10,sc,g,r)
    b(0,3.2,1.4,1.9,'sky',(1,1,.8));
    for q in(-1,1): b(q*2.6,3.4,.9,1.6,'sky',(.95,1.1,.25));b(q*2.6,3.4,1.15,1.1,'pink',(.95,1.1,.2));b(q*.75,3.7,2.65,.25,'black');b(q*.7,3.8,2.85,.08,'white')
    pts=[(0,2.9,2.6),(0,2.2,3.4),(0,1.3,3.8),(.3,.5,3.7),(.9,.1,3.6)]
    for i,(a,c) in enumerate(zip(pts,pts[1:])): tube(o,P(*[k*s for k in a]),P(*[k*s for k in c]),(.62-.09*i)*s,(.55-.09*i)*s,'sky',10,60,False);b(*c,.55-.09*i,'sky')
    b(0,5.0,1.4,1.0,'red',(1.3,.5,1.1));b(0,5.6,1.4,.4,'gold')
def udon(o,P,r,s=1):        # 大どんぶり
    n=18
    for i,(y0,y1,r0,r1,c) in enumerate(((0,.3,1.1,1.0,'navy'),(.3,1.3,1.2,2.4,'white'),(1.3,2.2,2.4,2.9,'navy'),(2.2,2.5,2.9,3.0,'white'))): tube(o,P(0,y0*s,2.2*s),P(0,y1*s,2.2*s),r0*s,r1*s,c,n,70,i==0)
    tube(o,P(0,2.2*s,2.2*s),P(0,2.3*s,2.2*s),2.75*s,2.75*s,'gold',n,90)
    for i in range(9): a=i*.7;tube(o,P((-1.9+i*.42)*s,2.42*s,(2.2+1.6*math.cos(a))*s),P((-1.5+i*.4)*s,2.45*s,(2.2-1.5*math.cos(a*.7))*s),.17*s,.17*s,'ivory',6,90)
    ball(o,P(-.9*s,2.5*s,3.0*s),.85*s,'orange',10,6,(1.3,.3,.8),80,r);ball(o,P(.9*s,2.5*s,3.1*s),.7*s,'white',10,6,(1,.4,1),90,r);ball(o,P(.9*s,2.72*s,3.1*s),.36*s,'yellow',8,6,(1,.5,1),90,r)
    for q in(0,.35): tube(o,P((1.2+q)*s,2.4*s,1.8*s),P((3.4+q)*s,6.2*s,2.6*s),.1*s,.16*s,'red',6,70)
    for q in(-.3,0,.3): tube(o,P((1.3+q)*s,2.4*s,2.0*s),P((2.1+q*.4)*s,4.2*s,2.3*s),.13*s,.13*s,'ivory',6,90)
def goldfish(o,P,r,s=1):
    b=lambda x,y,q,rr,c,sc=(1,1,1),g=80: ball(o,P(x*s,y*s,q*s),rr*s,c,14,10,sc,g,r)
    b(0,2.6,1.6,1.7,'red',(1.35,1,.8));b(-.6,2.1,1.9,1.25,'white',(1.2,.8,.75))
    b(-1.6,3.0,2.5,.42,'white');b(-1.75,3.0,2.82,.2,'black');b(-2.25,2.4,2.0,.3,'orange',(.6,.7,1))
    for y,z in((3.6,.7),(2.6,.2),(1.6,.7)): b(3.0,y,1.5,1.0,'orange',(1.2,.42,.14)) 
    b(.2,4.3,1.6,.9,'orange',(1.2,.8,.14));b(.2,1.7,3.0,.6,'orange',(1,.45,.3))
    for x,y,q in((-3.2,3.6,1.8),(-3.5,4.6,1.7),(-2.9,5.3,1.8)): b(x,y,q,.3,'sky')
def onigiri(o,P,r,s=1):
    V=[(-2,0),(2,0),(2.35,.6),(.55,3.7),(-.55,3.7),(-2.35,.6)]
    def pr(V,z0,z1,c,g):
        n=len(V);A=[P(x*s,y*s,z1*s) for x,y in V];D=[P(x*s,y*s,z0*s) for x,y in V];fr=np.array(P(0,0,1))-np.array(P(0,0,0))
        mesh(o,A,[tuple(fr)]*n,[k for i in range(1,n-1) for k in(0,i,i+1)],c,g)
        for i in range(n): j=(i+1)%n;quad(o,1,[D[i],D[j],A[j],A[i]],[sw(SW[c])]*4,(g,0,0,0))
    pr(V,.5,2.2,'white',110);pr([(-.95,-.02),(.95,-.02),(.95,1.5),(-.95,1.5)],.45,2.26,'black',0)
    for q in(-1,1): ball(o,P(q*.6*s,2.3*s,2.25*s),.14*s,'black',8,6);ball(o,P(q*1.05*s,1.95*s,2.22*s),.2*s,'pink',8,6,(1,.7,.3),90,r)
    ball(o,P(0,2.05*s,2.24*s),.16*s,'lred',8,6,(1.3,.6,.4),60,r)
def mug(o,P,r,s=1):         # クリームソーダ
    tube(o,P(0,0,1.8*s),P(0,.3*s,1.8*s),1.0*s,.9*s,'white',14,60);tube(o,P(0,.3*s,1.8*s),P(0,3.6*s,1.8*s),.9*s,1.5*s,'lime',16,150);ball(o,P(0,3.9*s,1.8*s),1.25*s,'white',14,8,(1,.9,1),110);ball(o,P(.4*s,5.1*s,2.1*s),.35*s,'red',10,6,glow=110)
    tube(o,P(-.5*s,3.4*s,1.6*s),P(-1.3*s,6.4*s,1.6*s),.13*s,.13*s,'orange',6,90)
    for q in(-1,1): ball(o,P(q*.4*s,2.4*s,3.1*s),.14*s,'black',8,6)
def star(o,P,r,s=1):        # 笑う星
    V=[]
    for i in range(10): a=math.pi/2+i*math.pi/5;q=2.5 if i%2==0 else 1.35;V.append((math.cos(a)*q,3+math.sin(a)*q))
    fr=np.array(P(0,0,1))-np.array(P(0,0,0));A=[P(x*s,y*s,1.9*s) for x,y in V];D=[P(x*s,y*s,.8*s) for x,y in V];c=P(0,3*s,2.4*s)
    for i in range(10):
        j=(i+1)%10;quad(o,1,[D[i],D[j],A[j],A[i]],[sw(SW['gold'])]*4,(120,0,0,0))
        n=np.cross(np.array(A[j])-np.array(A[i]),np.array(c)-np.array(A[i]));n=n/np.linalg.norm(n);mesh(o,[A[i],A[j],c],[tuple(n)]*3,[0,1,2],'yellow',190)
    for q in(-1,1): ball(o,P(q*.5*s,3.2*s,2.35*s),.17*s,'black',8,6)
    ball(o,P(0,2.6*s,2.35*s),.3*s,'lred',8,6,(1.4,.7,.4),90,r)
FIG=[(tanuki,58,41,-1,'W2',1.25),(udon,-30,30,1,'W8',1.1),(elephant,104,41,-1,'W1',1.2),(goldfish,48,30,1,'W3',1.15),(onigiri,150,41,-1,'W5',1.2),(mug,92,30,1,'W10',1.05),(star,215,41,-1,'W7',1.2),(udon,195,30,1,'W8',1.0),(goldfish,300,41,-1,'W3',1.2),(tanuki,330,30,1,'W2',1.1),(elephant,-45,40,-1,'W1',1.1),(onigiri,250,30,1,'W5',1.0),
     (goldfish,66,-16,1,'W3',1.5),(star,-50,14,-1,'W7',1.6),(mug,100,14,-1,'W10',1.6),(tanuki,170,14,-1,'W2',1.4),(onigiri,220,-16,1,'W5',1.4)]
for fn,x,z,nz,c,s in FIG:
    f=near(x,z,nz,4.5);P,r=loc(f);o=f['o'];H_=f['y1']-f['y0'];s=min(s,f['w']/5.2);y=f['fh']+.3
    s=min(s,1.6);W_=min(f['w']*.92,10)
    board(o,P(0,y+W_/4,.35),f['n'],f['t'],W_,W_/2,c,.45,glow=150);y+=W_/2+.3
    bx(o,P(0,y+.1,1.3),(min(f['w']*.9,6*s),.25,2.6),'dred' if 'dred' in SW else 'red',r)
    fn(o,(lambda P,y:lambda a,b,q:P(a,y+.2+b,q*.8))(P,y),r,s)
