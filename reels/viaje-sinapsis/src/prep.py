"""Prepara texturas: imagen ampliada, relieve, contorno del surco, recortes de flores."""
import cv2, numpy as np
from scipy import ndimage as nd
A='../assets/'
a=cv2.imread('/tmp/sc/x4.png').astype('f4'); H,W=a.shape[:2]
o=cv2.resize(cv2.imread('/root/.claude/uploads/a9c76667-aba9-5f72-9d61-95ad2e510560/a917a5a3-image.jpg'),(W,H),interpolation=cv2.INTER_LANCZOS4).astype('f4')
# rostro: conservar la trama de puntos original
m=np.zeros((H,W),'f4'); cv2.fillPoly(m,[np.array([[1330,1420],[1560,1330],[1760,1260],[2280,1260],[2280,2464],[1130,2464],[1000,1900],[1150,1600]])],1); m=cv2.GaussianBlur(m,(0,0),25)[...,None]
f=o+.9*(o-cv2.GaussianBlur(o,(0,0),3)); a=a*(1-m)+(.2*a+.8*f)*m
CX,CY=974,1341
poly=np.array([[340,272],[455,365],[572,462],[470,467],[405,485],[325,532],[285,540],[232,507],[300,485],[352,445],[362,395],[345,330]],'f4')/4+[870,1240]
a=a.clip(0,255); cv2.fillPoly(a,[poly.astype(int)],(12,10,10)); cv2.imwrite(A+'base.png',a)
# radio del borde en funcion del angulo (unidad = 15 px)
q=(poly-[CX,CY])/15*[1,-1]; N=1024; R=np.zeros(N)
for i in range(N):
    t=(i+.5)/N*2*np.pi-np.pi; d=np.array([np.cos(t),np.sin(t)]); best=0
    for k in range(len(q)):
        p,e=q[k],q[(k+1)%len(q)]-q[k]; M=np.array([d,-e]).T
        if abs(np.linalg.det(M))<1e-9: continue
        r,u=np.linalg.solve(M,p)
        if r>0 and -1e-6<=u<=1+1e-6: best=max(best,r)
    R[i]=best
R=nd.gaussian_filter1d(np.maximum(R,.55),5,mode='wrap'); np.save(A+'rad.npy',R.astype('f4')); print('R',R.min(),R.max())
# relieve
g=cv2.cvtColor(a.astype('u1'),cv2.COLOR_BGR2GRAY); hsv=cv2.cvtColor(a.astype('u1'),cv2.COLOR_BGR2HSV)
s=cv2.resize(g,(W//4,H//4),interpolation=cv2.INTER_AREA); 
br=np.zeros(s.shape,'u1'); cv2.ellipse(br,(225,318),(235,125),8,0,360,1,-1)
sul=(cv2.GaussianBlur(s,(0,0),1.6)<95); D=nd.distance_transform_edt(~sul); hb=np.sqrt(np.clip(D/16,0,1)); hb=cv2.GaussianBlur(hb.astype('f4'),(0,0),1.5)*cv2.GaussianBlur(br.astype('f4'),(0,0),5)
sat=cv2.resize(hsv[...,1],(W//4,H//4),interpolation=cv2.INTER_AREA); fl=cv2.GaussianBlur((cv2.GaussianBlur(sat,(0,0),3)>45).astype('f4'),(0,0),5)
bg=cv2.GaussianBlur((np.abs(cv2.GaussianBlur(s,(0,0),4).astype('f4')-204)<5).astype('f4'),(0,0),4)
yy,xx=np.mgrid[:s.shape[0],:s.shape[1]]; head=1-bg
dome=np.sqrt(np.clip(1-((xx-225)/300)**2-((yy-330)/280)**2,0,1))
h=(.45*dome*head+.32*hb+.75*fl*(1-br*.6)); r=np.hypot(xx-CX/4,yy-CY/4); h=(h-h[int(CY/4),int(CX/4)])*np.clip((r-3)/22,0,1)
np.save(A+'hm.npy',cv2.GaussianBlur(h.astype('f4'),(0,0),1.6)); print(h.min(),h.max())
# recortes de flores (zonas limpias sobre gris)
def cut(x0,y0,x1,y1,ell,name):
    c=a[y0*4:y1*4,x0*4:x1*4]; hh,ww=c.shape[:2]
    df=np.abs(c-204).max(2); k=(cv2.GaussianBlur(df,(0,0),1.5)>13).astype('u1')
    e=np.zeros((hh,ww),'u1'); cv2.fillPoly(e,[((np.array(ell)-[x0,y0])*4).astype(int)],1); k&=e
    n,l,st,_=cv2.connectedComponentsWithStats(k); k=(l==1+st[1:,4].argmax()).astype('u1'); k=nd.binary_fill_holes(k).astype('f4')
    al=cv2.GaussianBlur(k,(0,0),1.6); al=np.clip((al-.5)*1.6+.3,0,1); out=np.dstack([c*1.0,al*255]).clip(0,255).astype('u1'); cv2.imwrite(A+name+'.png',out); return out
cut(436,74,520,156,[(438,76),(520,76),(520,152),(470,154),(436,140)],'capullo')
cut(478,208,546,290,[(489,212),(500,209),(546,212),(546,290),(500,288),(484,268),(485,240)],'boton')
cut(24,66,166,178,[(26,70),(166,68),(163,132),(156,143),(140,148),(118,150),(100,157),(80,156),(62,150),(44,148),(30,138)],'peonia')
cut(150,68,320,228,[(156,76),(320,70),(318,137),(290,141),(262,141),(235,146),(205,147),(178,146),(158,138)],'azul')
