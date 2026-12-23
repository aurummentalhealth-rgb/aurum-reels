"""Viaje a la sinapsis: render 3D con acabado de grabado antiguo.
uso: python render.py --t 0.5,3,8 --s .5 --out /tmp/p   (cuadros sueltos)
     python render.py --range 0,120 --out DIR           (cuadros de video)"""
import numpy as np, moderngl, cv2, sys, argparse, os
import geom as G, shaders as S
ap=argparse.ArgumentParser(); ap.add_argument('--t'); ap.add_argument('--range'); ap.add_argument('--s',type=float,default=1.); ap.add_argument('--ss',type=float,default=1.5); ap.add_argument('--out',default='/tmp/p'); ar=ap.parse_args()
FPS=30; DUR=16.; W,H=int(1080*ar.s),int(1920*ar.s); RW,RH=int(W*ar.ss),int(H*ar.ss); PXS=RH/1920
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/')
ctx=moderngl.create_context(standalone=True,backend='egl',require=330)
ss=lambda a,b,x: (lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
lerp=lambda a,b,u:a+(b-a)*u
nrm=lambda v:np.asarray(v,float)/np.linalg.norm(v)
# ------------------------------------------------------------ constantes de escena
IW,IH=2280/15,2464/15; HXY=(974/2280,1341/2464); D0=IH*0+1.0
FOV=np.radians(50); TF=np.tan(FOV/2)
C0=np.array([3.,-6.,-66.]); K=.25           # punto de contacto y escala de la sinapsis
SP=np.array([-4.5,3.5,-38.]); SQ=np.array([15.,-17.,-74.])  # somas pre y post
rad=np.load(A+'rad.npy')
# ------------------------------------------------------------ programas
prog=lambda v,f:ctx.program(vertex_shader=v,fragment_shader=f)
def setu(p,**k):
    for n,v in k.items():
        if n in p: p[n].value=tuple(np.asarray(v,float).ravel()) if np.ndim(v) else v
        
def setm(p,n,m):
    if n in p: p[n].write(np.asarray(m,'f4').T.tobytes())
Pm=prog(S.MESH_V,S.MESH_F); Pi=prog(S.IMG_V.replace('HX',str(HXY[0])).replace('HY',str(HXY[1])),S.IMG_F); Pb=prog(S.BB_V,S.BB_F); Pbg=prog(S.FS_V,S.BG_F); Pp=prog(S.FS_V,S.POST_F); Pbl=prog(S.FS_V,S.BLUR_F)
class Mesh:
    def __init__(s,m,maxi=1):
        s.vb=ctx.buffer(m[0].astype('f4').tobytes()); s.ib=ctx.buffer(m[1].astype('i4').tobytes()); s.inst=ctx.buffer(reserve=96*maxi,dynamic=True)
        s.va=ctx.vertex_array(Pm,[(s.vb,'3f 3f 3f','p','n','a'),(s.inst,'16f 4f 4f/i','M','tint','fx')],s.ib)
    def draw(s,inst,mode=0,wedge=0.):
        inst=np.asarray(inst,'f4').reshape(-1,24); 
        if not len(inst): return
        s.inst.orphan(max(s.inst.size,inst.nbytes)); s.inst.write(inst.tobytes()); Pm['mode'].value=mode; Pm['wedge'].value=wedge; s.va.render(instances=len(inst))
def inst(pos=(0,0,0),sc=1.,rot=None,tint=(1,1,1,0),fx=(0,0,0,0)):
    M=np.eye(4); R=np.eye(3) if rot is None else rot; M[:3,:3]=R*np.asarray(sc); M[:3,3]=pos; return np.concatenate([M.T.ravel(),tint,fx])
def roty(a,tilt=0.,az=0.):
    c,s=np.cos(a),np.sin(a); Y=np.array([[c,0,s],[0,1,0],[-s,0,c]]); c,s=np.cos(tilt),np.sin(tilt); X=np.array([[1,0,0],[0,c,-s],[0,s,c]]); c,s=np.cos(az),np.sin(az); Z=np.array([[c,-s,0],[s,c,0],[0,0,1]]); return Z@X@Y
# ------------------------------------------------------------ bosque de neuronas
neur=[Mesh(G.neuron(11+i,axon=False),60) for i in range(5)]
rng=np.random.default_rng(6); BL=(.62,.78,.92,.72); DB=(.16,.27,.52,.85); N0=(1,1,1,0)
forest=[]
FP=[(-15,-6,-34),(13,9,-40),(-19,14,-56),(20,-4,-56),(-13,-20,-54),(9,17,-66),(-24,-8,-76),(27,14,-84),(-7,13,-88),(4,-27,-84),(-16,-28,-98),(-30,18,-104),(16,2,-104),(34,-14,-104),(-8,-4,-116),(24,28,-116),(2,30,-126),(-34,-24,-126),(20,-30,-130),(-20,8,-140),(38,6,-146),(6,-10,-150),(-26,30,-80),(24,34,-92),(-40,2,-112),(42,-34,-128),(-14,44,-118),(12,-46,-116),(-46,30,-150),(-4,-34,-160),(30,40,-160),(-7,7,-78),(-10,-13,-72)]
for i,p in enumerate(FP): forest.append(dict(m=1+i%4,p=np.array(p,float),r=roty(rng.uniform(0,6.28),rng.normal()*.25,rng.normal()*.35),t=[N0,N0,BL,N0,DB,N0,N0][i%7],ph=rng.uniform(0,3)))
# axon presinaptico: del soma P al boton
RP=roty(.6,.1,.25); a0=SP+RP@np.array([0,-2.3,0]); top=C0+K*np.array([0,3.4,0])
axP=G.smooth_path([a0,a0+[.3,-2,-2.5],[-3.6,-2.6,-46],[-1.2,-1.2,-53],[1.6,-2.8,-59.5],[2.9,-3.6,-63.5],top+[.02,.75,.25],top],260)
sP=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(axP,axis=0),axis=1))]); LP=sP[-1]
rP=K*.30*(1+.25*np.exp(-((sP%5-2.5)/.35)**2)*(sP<LP-3))+.22*np.exp(-sP/.9)
axM=Mesh(G.tube(axP,rP,0,22,.05,np.random.default_rng(3)))
# dendrita postsinaptica: pasa bajo el contacto y llega al soma Q
RQ=roty(2.2,-.1,-.3); j=C0+K*np.array([0,-3.05,0])
dq=G.smooth_path([j+[-13,1.5,-1.5],j+[-7,.8,.6],j+[-2.6,.12,-.1],j,j+[2.4,-.35,-.1],j+[6,-3.4,-2],SQ+RQ@np.array([-.6,.4,.4])],300)
sQ=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(dq,axis=0),axis=1))]); iJ=np.argmin(np.linalg.norm(dq-j,axis=1)); LQ=sQ[-1]
rQ=K*lerp(.75,1.05,np.clip(sQ/LQ,0,1))*(1+.05*G.noise1(np.random.default_rng(8),300,24))+1.1*np.exp(-(LQ-sQ)/1.1)
q=G.tube(dq,rQ,0,26,.05,np.random.default_rng(4)); q[0][:,7]=np.abs(q[0][:,7]-sQ[iJ])+K*3.05
ms=[q]; r2=np.random.default_rng(9); T=np.gradient(dq,axis=0)
for _ in range(150):
    i=r2.integers(6,290)
    if abs(sQ[i]-sQ[iJ])<1.15: continue
    d=nrm(np.cross(T[i],r2.normal(size=3))); v=G.spine(dq[i]+d*rQ[i]*.8,d,.21,abs(sQ[i]-sQ[iJ])+.7,r2); ms.append(v)
deM=Mesh(G.merge(ms))
# ------------------------------------------------------------ sinapsis (unidades locales, y hacia arriba)
def org(p):
    p=np.asarray(p,float); x,y,z=p[...,0],p[...,1],p[...,2]; o=p.copy(); w=np.clip(np.abs(y-.02)/.5,0,1)
    o[...,0]=x*(1+w*.05*np.sin(2.1*y+1)+w*.05*np.sin(3*z+y))+w*.05*np.sin(1.7*y); o[...,2]=z*(1+w*.05*np.sin(2.7*x+2*y)); o[...,1]=y+w*.045*np.sin(2.3*x+1.2*z)*np.clip(2.6-np.abs(y),0,1); return o
def orgm(m):
    v,f=m; v=v.copy(); e=1e-3; p=v[:,:3]; t1=np.cross(v[:,3:6],[.31,.77,.55]); t1/=np.linalg.norm(t1,axis=1)[:,None]; t2=np.cross(v[:,3:6],t1); P=org(p)
    n=np.cross(org(p+e*t1)-P,org(p+e*t2)-P); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12; v[:,:3]=P; v[:,3:6]=n; return v.astype('f4'),f
TH=.055
pre=G.spline2([(.30,3.45),(.30,2.9),(.36,2.45),(.72,2.05),(1.10,1.55),(1.20,1.02),(1.10,.50),(.98,.29),(.86,.215),(.6,.21),(.3,.21),(-.004,.21)],150)
post=G.spline2([(-.004,-.10),(.3,-.10),(.6,-.105),(.82,-.12),(.96,-.21),(1.02,-.45),(.90,-.86),(.55,-1.22),(.31,-1.6),(.28,-2.0),(.36,-2.45),(.62,-2.8),(.9,-3.05)],150)
def off(pr,d):
    t=np.gradient(pr,axis=0); n=np.c_[-t[:,1],t[:,0]]; n/=np.linalg.norm(n,axis=1)[:,None]; o=pr-n*d; return o
prei,posti=off(pre,TH),off(post,TH)
def shell(p): return Mesh(orgm(G.revolve(p,110)))
def shelli(p): return Mesh(orgm(G.revolve(p,110,True)))
Mpre,Mprei,Mpost,Mposti=shell(pre),shelli(prei),shell(post),shelli(posti)
class Cut:   # caras del corte: tira entre perfil externo e interno, a angulo +-w
    def __init__(s,a,b): s.a,s.b=a,b; s.m=None
    def draw(s,w,I):
        ms=[]
        for sg in (-1,1):
            c,si=np.sin(sg*w),np.cos(sg*w); n=len(s.a); V=np.zeros((n,2,9)); 
            for k,pr in enumerate((s.a,s.b)): V[:,k,0]=pr[:,0]*c; V[:,k,1]=pr[:,1]; V[:,k,2]=pr[:,0]*si; V[:,k,6]=pr[:,1]
            V[...,:3]=org(V[...,:3]); V[...,3:6]=[c*.0-sg*.0,0,1]; ms.append((V.reshape(-1,9),G.grid_faces(n,2)))
        m=G.merge(ms)
        if s.m is None: s.m=Mesh(m)
        else: s.m.vb.write(m[0].tobytes())
        s.m.draw(I,3)
Cpre,Cpost=Cut(pre,prei),Cut(post,posti)
sph=Mesh(G.sphere(16),900); sph_lo=Mesh(G.sphere(8),900)
# mitocondrias: capsula con crestas
def mito():
    x=np.linspace(-1,1,60); r=.36*np.sqrt(np.clip(1-np.abs(x)**3.2,0,1))*(1+.035*np.sin(x*34)); P=np.c_[x*.62,.06*np.sin(x*2.4),0*x]; return Mesh(G.tube(P,np.maximum(r*.62,.004),0,30),4)
mit=mito()
tub=Mesh(G.merge([orgm(G.tube(np.c_[np.linspace(x,x*2.2,20),np.linspace(3.4,1.75,20),np.full(20,z)],np.full(20,.022),0,8)) for x,z in [(-.12,-.05),(.0,-.12),(.13,-.02),(.06,.08),(-.07,.1)]]))
fa=np.random.default_rng(5); fl_=[]
for i in range(13):
    x=fa.uniform(-.62,.62); z=fa.uniform(-.45,.02); e_=np.array([x*.18,-1.75,z*.2-.02]); m_=np.array([x*.92+fa.normal()*.05,fa.uniform(-.75,-.5),z]); fl_.append(orgm(G.tube(G.smooth_path([[x,-.17,z],m_,[x*.42,-1.2,z*.5],e_,[e_[0],-2.5,e_[2]]],50),np.full(50,.012),0,6)))
for i in range(9):
    x=fa.uniform(-.6,.6); y=fa.uniform(-.75,-.35); fl_.append(orgm(G.tube(G.smooth_path([[x,y,-.3],[x+.12,y-.1,-.22],[x+fa.uniform(.2,.35),y+fa.uniform(-.15,.1),-.28]],20),np.full(20,.010),0,6)))
act=Mesh(G.merge(fl_)); PS=[(x+fa.normal()*.012,-.10-TH-.028-abs(fa.normal())*.022,z) for z in (.05,-.12,-.3) for x in np.linspace(-.72,.72,27)]
# vesiculas
rv=np.random.default_rng(21); ves=[]; VR=.105
while len(ves)<74:
    y=rv.uniform(.36,1.75); rm=np.interp(y,prei[::-1,1],prei[::-1,0])-.15; a=rv.uniform(0,6.28); r=rm*np.sqrt(rv.uniform()); p=np.array([r*np.sin(a),y,r*np.cos(a)*.8-.12])
    if p[2]>.30 or np.linalg.norm((p-[-.42,1.42,-.25])/[.62,.36,.4])<1.1 or np.linalg.norm((p-[.55,1.2,-.4])/[.5,.5,.4])<1.: continue
    if all(np.linalg.norm(p-q)>.215 for q in ves): ves.append(p)
ves=np.array(ves)
DX=np.array([-.62,-.37,-.12,.13,.38,.63]); DZ=np.array([.10,-.12,.12,-.05,.10,-.12]); FT=np.array([10.55,10.15,9.85,10.0,10.35,10.75])   # vesiculas ancladas, instante de fusion
# receptores: rosetas de 5 petalos en la membrana postsinaptica
RX=[(x+.08*(k%2),z) for k,z in enumerate([.14,-.12,-.38]) for x in np.linspace(-.66,.60,7)]
# neurotransmisores
rt=np.random.default_rng(33); TR=[]
for i in range(6):
    for _ in range(26):
        tx,tz=RX[np.argmin([abs(x-DX[i]-rt.normal()*.17)+abs(z-DZ[i]-rt.normal()*.16) for x,z in RX])]
        TR.append((DX[i],DZ[i],FT[i]+rt.uniform(0,.38),tx+rt.normal()*.02,tz+rt.normal()*.02,rt.uniform(.5,1.0),rt.uniform(0,6.28),rt.uniform(.03,.09)))
TR=np.array(TR)
# tunel del surco
def tunnel():
    n,m=90,180; a=np.linspace(-np.pi,np.pi,m+1); z=np.linspace(0,1,n)**1.5*17; R0=np.interp(a,(np.arange(1024)+.5)/1024*2*np.pi-np.pi,rad,period=2*np.pi); g=np.random.default_rng(2)
    V=np.zeros((n,m+1,9)); ph=g.uniform(0,6.28,8)
    for i,zz in enumerate(z):
        u=ss(0,7,zz); rr=lerp(R0,1.5+.30*zz,u)*(1+u*(.13*np.sin(3*a+ph[0]+zz*.35)+.09*np.sin(5*a+ph[1]-zz*.5)+.06*np.sin(9*a+ph[2]+zz*.9))+.10*np.sin(zz*2.1)*u)
        V[i,:,0]=rr*np.cos(a); V[i,:,1]=rr*np.sin(a); V[i,:,2]=-zz; V[i,:,6]=zz*1.2+.5*np.sin(3*a+zz*.4); V[i,:,8]=a
    du=np.gradient(V[...,:3],axis=0); dv=np.gradient(V[...,:3],axis=1); dv[:,0]=dv[:,-1]=(dv[:,0]+dv[:,-1])/2; nn=np.cross(du,dv); nn/=np.linalg.norm(nn,axis=2)[...,None]+1e-9; V[...,3:6]=nn; V[...,7]=1e3
    return Mesh((V.reshape(-1,9).astype('f4'),G.grid_faces(n,m+1)))
tun=tunnel()
# plano de la imagen
gx,gy=np.meshgrid(np.linspace(-.6,1.6,520),np.linspace(-1.2,1.35,560)); 
def warp(u,c): return c+np.sign(u-c)*np.abs(u-c)**1.6*(1/ .8**.6)
qv=np.c_[warp(gx.ravel(),HXY[0]),warp(gy.ravel(),HXY[1])].astype('f4'); qi=G.grid_faces(560,520).astype('i4')
vai=ctx.vertex_array(Pi,[(ctx.buffer(qv.tobytes()),'2f','q')],ctx.buffer(qi.tobytes()))
def tex(im,mip=True,f=None):
    t=ctx.texture((im.shape[1],im.shape[0]),im.shape[2] if im.ndim>2 else 1,im.tobytes(),dtype='f4' if im.dtype==np.float32 else 'f1',alignment=1)
    if mip: t.build_mipmaps(); t.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR); t.anisotropy=4
    t.repeat_x=t.repeat_y=False; return t
tx=tex(cv2.imread(A+'base.png')[:,:,::-1].copy()); hm=tex(np.load(A+'hm.npy'),False); radt=tex(rad[None].astype('f4'),False); radt.repeat_x=True
# flores
at=np.zeros((1024,2048,4),'f4'); FL={}; x=8
for n in ['capullo','boton','peonia','azul']:
    c=cv2.imread(A+n+'.png',-1).astype('f4')/255; c=c[:,:,[2,1,0,3]]; c[...,:3]*=c[...,3:]; h,w=c.shape[:2]; at[8:8+h,x:x+w]=c; FL[n]=(x/2048,8/1024,(x+w)/2048,(8+h)/1024,w/h); x+=w+16
# petalos dibujados
for k,col in enumerate([(.66,.80,.93),(.40,.62,.86),(.17,.29,.58)]):
    yy,xx=np.mgrid[0:200,0:120]; u=(xx-60)/52; v=(yy-100)/92; wd=np.sqrt(np.clip(1-v**2,0,1))*(.62+.38*np.clip(v+.4,0,1)); al=np.clip((wd-np.abs(u))*26,0,1)*(np.abs(v)<1); vein=np.abs(np.sin((np.abs(u)*3.2+v*2.2)*6))<.13
    c=np.array(col)*(1.12-.35*np.abs(u)[...,None]-.12*v[...,None]); c=np.where((vein&(np.abs(u)<wd*.9))[...,None],c*.62,c); c=np.where((np.abs(u)<.03)[...,None],c*.5,c); c=np.where(((wd-np.abs(u))<.085)[...,None],np.array([.07,.08,.14]),c)
    at[700:900,8+k*140:128+k*140]=np.dstack([c.clip(0,1)*al[...,None],al]); FL['p%d'%k]=((8+k*140)/2048,700/1024,(128+k*140)/2048,900/1024,.6)
atl=tex((at*255).clip(0,255).astype('u1'))
bbI=ctx.buffer(reserve=64*200,dynamic=True); bbQ=ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1],'f4').tobytes())
vab=ctx.vertex_array(Pb,[(bbQ,'2f','q'),(bbI,'4f 4f 4f 4f/i','c','e1','e2','r')])
fsq=lambda p:ctx.vertex_array(p,[(bbQ,'2f','q')])
vbg,vpo,vbl=fsq(Pbg),fsq(Pp),fsq(Pbl)
# ------------------------------------------------------------ buffers
ct=ctx.texture((RW,RH),4,dtype='f2'); gt=ctx.texture((RW,RH),4,dtype='f4'); gt.filter=(moderngl.NEAREST,moderngl.NEAREST); fb=ctx.framebuffer([ct,gt],ctx.depth_renderbuffer((RW,RH)))
bw,bh=RW//4,RH//4; Bt=[ctx.texture((bw,bh),4,dtype='f2') for _ in range(4)]; Bf=[ctx.framebuffer([b]) for b in Bt]
for b in Bt+[ct,gt]: b.repeat_x=b.repeat_y=False
ot=ctx.texture((RW,RH),3); of=ctx.framebuffer([ot])
# ------------------------------------------------------------ camara
def cr(keys,t,m0=None):
    tk=np.array([k[0] for k in keys]); V=np.array([k[1] for k in keys],float); i=int(np.clip(np.searchsorted(tk,t)-1,0,len(tk)-2))
    if t<=tk[0]: return V[0]
    if t>=tk[-1]: return V[-1]
    m=lambda k:(V[k+1]-V[k-1])/(tk[k+1]-tk[k-1]) if 0<k<len(tk)-1 else (np.array(m0,float) if k==0 and m0 is not None else np.zeros_like(V[0]))
    h=tk[i+1]-tk[i]; u=(t-tk[i])/h; return (2*u**3-3*u*u+1)*V[i]+(u**3-2*u*u+u)*h*m(i)+(-2*u**3+3*u*u)*V[i+1]+(u**3-u*u)*h*m(i+1)
T_IN=4.15
dst=1920/(1250/IW)/(2*TF)   # distancia inicial: imagen de 1250 px de ancho
def zoomd(t):  # distancia al surco: exponencial con arranque suave
    u=np.clip(t/T_IN,0,1); e=.045*u+.955*u**2.15; return dst*np.exp(-e*np.log(dst/.9))
hs=np.array([(HXY[0]-.5)*1250+540-540-20,-(1920-1351+HXY[1]*1351-960)-42])*IW/1250  # posicion inicial del surco en pantalla
V1=(zoomd(T_IN)-zoomd(T_IN-.01))/.01*1.
sy=C0
POS=[(4.15,(0,0,.9)),(4.6,(.1,0,-5.5)),(5.15,(.6,.8,-16)),(5.9,(1.6,2.2,-26.5)),(6.8,(1.8,1.2,-37)),(7.7,(1.6,-1.9,-49)),(8.6,(3.2,-4.6,-60.2)),(9.4,tuple(C0+[.13,.12,1.72])),(10.0,tuple(C0+[.06,.07,1.22])),(11.2,tuple(C0+[-.07,.05,.98])),(11.9,tuple(C0+[-.10,.03,1.35])),(12.5,tuple(C0+[-.05,.4,3.6])),(13.3,tuple(C0+[-.2,2.6,17.])),(14.5,(.4,-1.6,-10.)),(16.,(-.4,-1.2,-5.))]
TGT=[(4.15,(0,0,-6)),(4.6,(.2,0,-14)),(5.15,(-.6,1.2,-30)),(5.9,(-2.4,2.0,-38)),(6.8,(-2.0,-1.9,-49)),(7.7,(1.2,-3.0,-60)),(8.6,tuple(C0+[0,.25,0])),(9.4,tuple(C0+[0,.10,0])),(10.0,tuple(C0+[0,.07,0])),(11.2,tuple(C0+[0,.0,0])),(11.9,tuple(C0+[0,-.09,0])),(12.5,tuple(C0+[0,-.1,0])),(13.3,tuple(C0+[.6,-.4,0])),(14.5,(2.6,-5.4,-60)),(16.,(2.6,-5.4,-60))]
def persp(n,f):
    a=W/H; return np.array([[1/(TF*a),0,0,0],[0,1/TF,0,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0]])
def look(e,c,roll):
    z=nrm(e-c); u=np.array([np.sin(roll),np.cos(roll),0]); x=nrm(np.cross(u,z)); y=np.cross(z,x); R=np.stack([x,y,z]); M=np.eye(4); M[:3,:3]=R; M[:3,3]=-R@e; return M,R
# frente de la senal en el axon
def pulseP(t): return np.interp(t,[4.9,6.,7.,8.,9.0,9.45],[0,LP*.30,LP*.62,LP*.86,LP-1.1,LP+.9])
rp=np.random.default_rng(77); PET=[dict(x=rp.uniform(-.62,.62),y=rp.uniform(-.3,1.),z=rp.uniform(.25,.92),v=rp.uniform(.05,.12),dx=rp.uniform(-.06,.09),a=rp.uniform(0,6.28),w=rp.uniform(-1.5,1.5),b=rp.uniform(0,6.28),k=i%3,s=rp.uniform(.011,.021)) for i in range(26)]
def bb(name,p,h,R,rot=0.,flip=1.,fade=1.,tilt=0.):
    r=FL[name]; c,s=np.cos(rot),np.sin(rot); X=(R[0]*c+R[1]*s)*np.cos(tilt)+R[2]*np.sin(tilt); Y=-R[0]*s+R[1]*c; return np.concatenate([p,[fade],X*h*r[4]*flip/2,[0],Y*h/2,[0],r[:4]])
# flores colgadas en el bosque: (nombre, posicion, alto, giro, t aparicion)
FLW=[('peonia',SP+[-.6,2.2,1.9],4.6,.1,0),('capullo',SP+[2.3,2.9,1.2],2.7,-.5,0),('azul',SP+[-2.6,-.4,2.0],4.0,.25,13.5),('azul',np.array([11.8,8.,-38]),5.6,.2,-1),('boton',np.array([-13.5,-3.6,-33]),3.4,.7,-1),('peonia',np.array([-18,15,-54.]),6.5,-.3,0),('azul',np.array([-12,-18.6,-52.]),5.6,.1,0),('capullo',np.array([20.8,-1.5,-54]),4.2,.2,0),('peonia',np.array([9.6,18.4,-64]),6,.4,0),
 ('peonia',SQ+[.6,1.9,2.],6.4,-.15,13.5),('azul',SQ+[-3.0,-.8,2.1],5.4,.35,13.7),('capullo',SQ+[4.2,4.0,1.4],4.2,-.3,13.85),('boton',C0+[-7.2,-.3,1.2],3.2,.5,13.8),('capullo',C0+[2.6,2.2,.8],3.0,-.2,14.0),('azul',np.array([-22,-7,-74.]),6,.2,0),('peonia',np.array([-7,13.5,-86.]),6.5,.2,0),('boton',np.array([14.7,3.4,-102]),5,-.6,0),('peonia',np.array([5,-25.,-82]),6.,.3,0)]
SIG=np.array([1.,.70,.20]); PAPER=np.array([.80,.80,.80])
def frame(t):
    img=t<T_IN+.6
    if t<T_IN:
        d=zoomd(t); k=(d-.9)/(dst-.9); e=np.array([0,0,d]); hsx=-hs*k; e[:2]=hsx*1.; sway=.35*np.sin(t*1.3)*min(1,d/60); R=np.eye(3); roll=.10*ss(1.6,4.1,t); c,s=np.cos(roll),np.sin(roll)
        # desplazar la camara sin girarla mantiene el surco en su sitio
        R=np.array([[c,s,0],[-s,c,0],[0,0,1.]]); V=np.eye(4); V[:3,:3]=R; V[:3,3]=-R@e
    else:
        d=0; p=cr(POS,t,(0,0,V1)); q=cr(TGT,t); q=q+0; roll=-.10+.10*ss(4.1,5.6,t)+.16*np.sin((t-5.2)*1.1)*ss(5.2,5.8,t)*(1-ss(8.2,9.3,t)); e=p; e=e+K*np.array([.05*np.sin(t*.9),.035*np.sin(t*1.3),0])*ss(9,9.6,t); V,R=look(e,q,roll)
    d=max(d,float(e[2])) if t>=T_IN and e[2]>0 else d; dc=np.linalg.norm(e-C0); near=.02 if t<8 else np.clip(dc*.12,.02,.4)
    if t<3: near=max(.05,d*.2)
    P=persp(near,900.); VP=P@V
    # atmosfera
    fogs=[(0,(20,120)),(4.6,(18,95)),(6,(14,88)),(8.2,(9,70)),(9.3,(2.6,26)),(11.8,(2.6,26)),(12.6,(7,60)),(13.4,(18,95)),(14.5,(40,150)),(16,(46,165))]; fog=cr(fogs,t)
    dark=1.; 
    if t<T_IN+.0: dark=1-ss(4.5,26,d)
    dark=max(dark,0) if t<T_IN else 1.
    wash=lerp(.35,.95,ss(7.5,9.5,t))*lerp(1,.6,ss(12.2,13.6,t))
    Ld=nrm(R.T@np.array([-.55,.72,.55]))
    fb.use(); ctx.viewport=(0,0,RW,RH); ctx.clear(0,0,0,0); ctx.disable(moderngl.DEPTH_TEST)
    setm(Pbg,'iVP',np.linalg.inv(VP)); setu(Pbg,eye=e,fogc=PAPER,dark=dark,wash=wash,res=(RW,RH)); vbg.render(moderngl.TRIANGLE_STRIP)
    ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.CULL_FACE)
    setm(Pm,'VP',VP); setu(Pm,eye=e,Ld=Ld,fogc=PAPER,sigc=SIG,fog=fog,px=8.2*PXS,dark=dark,nf=(5.5*ss(4.4,5.,t)*(1-ss(7.6,8.4,t))+5*ss(13.2,13.6,t)),pxs=PXS); Pm['V3'].write((R).astype('f4').T.tobytes()) if 'V3' in Pm else None
    vis=lambda p,r:(V[:3,:3]@p+V[:3,3])[2]<r
    inside=t>8.7 and t<12.7
    if d<60:
        if t<5.6: 
            Pm['dark'].value=float(dark*lerp(.45,1.,ss(3.7,4.7,t))); tun.draw([inst(tint=(.74,.80,.88,.35),fx=(0,0,0,.18))]); Pm['dark'].value=float(dark)
        fire=ss(12.4,12.8,t)
        by=[[] for _ in neur]
        for i_,f in enumerate(forest):
            if t>12.45 and i_ in (0,1,4,31,32): continue
            if not vis(f['p'],26): continue
            fr=((t-12.6-f['ph']*.28)*17)%42 if t>12.6+f['ph']*.28 else ((t*13+f['ph']*30)%75); by[f['m']].append(inst(f['p'],1,f['r'],f['t'],(fr,1.5,.95 if t>12.4 else .7,0)))
        # neuronas P y Q
        by[0].append(inst(SP,1,RP,N0,((t-4.2)*22 if t<8 else ((t-12.65)*17)%30,1.8,.0 if t<4 else .7*(1-ss(6,7.5,t))+ss(12.65,12.8,t),0)))
        by[1].append(inst(SQ,1,RQ,BL,(((t-13.15)*14)%30,1.8,1. if t>13.15 else 0,0)))
        for m,I in zip(neur,by): m.draw(I)
        fp=pulseP(t); re=(t-12.55)/2.1
        w=.55 if t<8.3 else lerp(.55,.3,ss(8.3,9,t)); br=1. 
        if t>12.5: fp=((t-12.75)*24)%(LP*.8) if t>12.75 else -9; w=1.3; br=1.15
        axM.draw([inst(tint=(1,1,1,0),fx=(fp,w,br if t>4.9 else 0,-.34))])
        qf=(t-11.3)*1.6*K*3 if t<12.5 else ((t-12.5)*13+.9)%27; deM.draw([inst(tint=BL,fx=(qf,.5 if t<12.5 else 1.3,(.55 if t<12.5 else 1.) if t>11.1 else 0,0))])
        # ---------------- sinapsis
        if t>5.2:
            I=lambda tint=(1,1,1,0),fx=(0,0,0,0):inst(C0,K,None,tint,fx)
            wd=1.36*ss(8.75,9.75,t)*(1-ss(12.35,12.95,t)); pf=(t-9.05)*7*K; pw=.42*K*1.4; pb=(1. if t>9.05 else 0)*(1-ss(9.7,10.3,t))
            pg=(t-10.75)*2.2*K; qb=.72 if t>10.75 else 0
            Mpre.draw([I((.62,.78,.92,.30),(pf,pw,pb,0))],1,wd); Mpost.draw([I(BL,(pg,.5*K,qb,0))],1,wd)
            if wd>.01:
                Mprei.draw([I((.86,.91,.96,.6),(pf,pw,pb*.8,-.05))],8,wd); Mposti.draw([I((.70,.82,.93,.6),(pg,.5*K,qb,.0))],8,wd)
                Cpre.draw(wd,[I()]); Cpost.draw(wd,[I()])
            if t>8.4 and t<13:
                W2=lambda p:C0+K*org(np.asarray(p,float)); j=lambda k:.012*np.array([np.sin(t*2.1+k),np.cos(t*1.7+k*2),np.sin(t*1.9+k*3)])
                mit.draw(mode=6,inst=[inst(W2([-.42,1.42,-.30]),K*.86,roty(0,0,.45),(.95,.80,.62,.55),(0,0,0,.0)),inst(W2([.56,1.22,-.42]),K*.74,roty(.3,0,-1.0),(.95,.80,.62,.55),(0,0,0,0))]); tub.draw([I((.35,.48,.72,.8))]); act.draw([I((.30,.44,.70,.75),(pg,.5*K,qb,0))]); sph_lo.draw([inst(W2(p_),K*np.array([.03,.022,.03]),None,(.12,.18,.36,.9)) for p_ in PS])
                vi=[]
                adv=ss(9.6,11.5,t)
                for k,p in enumerate(ves):
                    q=p+j(k)+np.array([0,-.05*adv,0]); vi.append(inst(W2(q),K*VR*(.92+.16*((k*37%10)/10)),None,[(.60,.77,.93,.85),(.42,.62,.86,.85),(.72,.84,.95,.85)][k%3],(0,0,0,-.05)))
                ti=[]
                for k in range(6):
                    f=(t-FT[k])/.42; y0=.21+TH+VR*1.02; come=ss(FT[k]-.75,FT[k]-.12,t); y=lerp(y0+.17,y0,come); s_=VR*1.12
                    if f<1:
                        u=np.clip(f,0,1); sx=s_*(1+.75*u); sy_=s_*(1-.86*u); vi.append(inst(W2([DX[k],y-(s_*.55+.03)*u,DZ[k]]),K*np.array([sx,sy_,sx]),None,lerp(np.array([.60,.77,.93,.85]),np.array([1.,.86,.5,.9]),u),(0,0,.0,-.05)))
                    r=(t-FT[k]-1.0)/.8    # reposicion: otra vesicula baja
                    if r>0: vi.append(inst(W2([DX[k],lerp(y0+.3,y0+.03,ss(0,1,r)),DZ[k]]),K*VR*ss(0,.5,r),None,(.60,.77,.93,.85),(0,0,0,-.05)))
                sph.draw(vi,2)
                # transmisores
                for (x,z,t0,xx,zz,du,ph,am) in TR:
                    u=(t-t0)/du
                    if u<=0: continue
                    v=ss(0,1,u); y=lerp(.21,-.015,v**.85); y+=.012*np.sin(t*9+ph)*(u<1); a=am*np.sin(np.pi*np.clip(u,0,1)); fd=1-ss(1.5,2.6,u*du)
                    if fd<.02: continue
                    ti.append(inst(W2([lerp(x,xx,v)+a*np.cos(ph+t*3),y,lerp(z,zz,v)+a*np.sin(ph+t*3)]),K*.027*fd*min(1,u*8),None,(1.,.74,.20,1),(0,0,.95,-.2)))
                sph_lo.draw(ti,5)
                # receptores: petalos que se abren
                ri=[]
                for n,(x,z) in enumerate(RX):
                    hit=min([tt[2]+tt[5] for tt in TR if abs(tt[3]-x)<.1 and abs(tt[4]-z)<.1]+[99]); op=ss(hit-.05,hit+.3,t); sw=1+.25*np.sin(np.clip((t-hit)/.5,0,1)*np.pi)
                    for q_ in range(5):
                        a=q_*1.2566+n; tl=lerp(.12,.95,op); c,s=np.cos(a),np.sin(a); up=np.array([c*np.sin(tl),np.cos(tl),s*np.sin(tl)]); sd=np.array([-s,0,c]); th=np.cross(sd,up); Rr=np.stack([sd,up,th],1)*np.array([.040,.088,.019])*sw
                        ri.append(inst(W2([x+c*.024,-.10,z+s*.024])+K*up*.066,K,Rr,lerp(np.array([.25,.42,.74,.9]),np.array([.55,.78,.97,.9]),op),(0,0,0,-.1)))
                sph_lo.draw(ri,0)
    # flores
    B=[]
    if t>4.2:
        for n,p,h,ro,ta in FLW:
            g=(1. if t<12.5 else 0) if ta==-1 else 1. if ta==0 else (lambda u:0 if u<=0 else 1+2.2*(u-1)**3+1.2*(u-1)**2 if u<1 else 1)((t-ta)/.8)
            if g<=0 or inside and np.linalg.norm(p-C0)<14 or not vis(p,-1.): continue
            B.append(bb(n,p,h*g,R,ro+.05*np.sin(t*1.2+h*3)))
    # petalos sueltos en pantalla (a distancia proporcional, siempre a escala)
    amt=1-ss(2.4,3.4,t)+ss(12.9,13.8,t)
    if amt>0:
        base=d*.55 if t<T_IN else 9.
        for q_ in PET:
            z=base*(.7+.9*q_['z']); hh=z*TF; yy=1.25-((q_['y']+t*q_['v']*1.6)%1.35)*2; ex=1+2.5*max(0,(t-1.4))**2*.35 if t<T_IN else 1
            p=e+R.T@np.array([(q_['x']+q_['dx']*t)*hh*1.15*ex,yy*hh*ex,-z]); B.append(bb('p%d'%q_['k'],p,q_['s']*z*2.3*(amt if t>5 else 1),R,q_['a']+q_['w']*t,1.,1.,q_['b']+t*1.1))
    if img and d>.02:
        setm(Pi,'VP',VP); setu(Pi,sz=(IW,IH),amp=lerp(7.,3.6,ss(60,14,d)),d=max(d,.05),t=t,px=8.5*PXS,ts=(2280,2464),glow=float(.75*ss(.9,2.2,t)*(1-ss(3.1,3.9,t))*(.75+.25*np.sin(t*7)))); tx.use(0);radt.use(1);hm.use(2); Pi['tx'].value=0;Pi['rad'].value=1;Pi['hm'].value=2; vai.render()
    if B:
        B=np.array(B,'f4'); bbI.orphan(max(bbI.size,B.nbytes)); bbI.write(B.tobytes()); setm(Pb,'VP',VP); setu(Pb,eye=e,fogc=PAPER,fog=fog if t>T_IN else (1e4,2e4),dark=dark if t>T_IN else 1.); atl.use(0); Pb['tx'].value=0; vab.render(moderngl.TRIANGLE_STRIP,instances=len(B))
    # brillo y acabado
    ctx.disable(moderngl.DEPTH_TEST); ct.build_mipmaps(max_level=2); ct.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR)
    def blur(src,i,sc):
        src.use(0); Pbl['c'].value=0; Bf[i].use(); Pbl['d'].value=(sc/bw,0); vbl.render(moderngl.TRIANGLE_STRIP); Bt[i].use(0); Bf[i+1].use(); Pbl['d'].value=(0,sc/bh); vbl.render(moderngl.TRIANGLE_STRIP)
    blur(ct,0,.55*PXS); blur(Bt[1],2,2.6*PXS)
    of.use(); ct.use(0);gt.use(1);Bt[1].use(2);Bt[3].use(3); Pp['c'].value=0;Pp['g'].value=1;Pp['b1'].value=2;Pp['b2'].value=3
    setu(Pp,res=(RW,RH),ow=1.55*PXS,vig=lerp(.25,1.,ss(3.2,5,t)),flash=float(.0),t=t); vpo.render(moderngl.TRIANGLE_STRIP)
    im=np.frombuffer(of.read(components=3),'u1').reshape(RH,RW,3)[::-1]
    return cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA) if ar.ss!=1 else im
if __name__=='__main__':
    os.makedirs(ar.out,exist_ok=True)
    if ar.t:
        for t in ar.t.split(','): cv2.imwrite(f'{ar.out}/t{float(t):05.2f}.png',frame(float(t))[:,:,::-1])
    else:
        a,b=map(int,ar.range.split(','))
        for i in range(a,min(b,int(DUR*FPS))):
            f=f'{ar.out}/{i:04d}.jpg'
            if not os.path.exists(f): cv2.imwrite(f,frame(i/FPS)[:,:,::-1],[1,97])
