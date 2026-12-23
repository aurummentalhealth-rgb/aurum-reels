"""Sonido sintetizado y sincronizado con la imagen."""
import numpy as np, wave
from scipy.signal import fftconvolve, butter, sosfilt
SR=48000; D=16.; N=int(SR*D); t=np.arange(N)/SR; r=np.random.default_rng(1); dry=np.zeros((N,2)); wet=np.zeros((N,2))
f=lambda m:440*2**((m-69)/12)
def add(x,t0,g=1.,pan=0.,rev=.4):
    i=int(t0*SR); x=x[:max(0,N-i)]; a=(pan+1)*np.pi/4; s=np.c_[x*np.cos(a),x*np.sin(a)]*g; dry[i:i+len(x)]+=s*(1-rev*.5); wet[i:i+len(x)]+=s*rev
def bell(m,d=2.,b=1.):
    u=np.arange(int(d*SR))/SR; w=2*np.pi*f(m); return (np.sin(w*u)*np.exp(-u*3/d*1.4)+.45*b*np.sin(w*2.756*u)*np.exp(-u*9/d)+.2*b*np.sin(w*5.4*u)*np.exp(-u*18/d))*np.minimum(1,u*400)
def pad(ms,t0,t1,g,a=1.2,re=1.5,br=900):
    n=int((t1-t0+re)*SR); u=np.arange(n)/SR; e=np.minimum(1,u/a)*np.clip((t1-t0+re-u)/re,0,1); e=e*e*(3-2*e)
    for ch in (0,1):
        x=sum(sum(np.sin(2*np.pi*f(m)*k*(1+dt)*u+r.uniform(0,6))/k**1.6 for k in range(1,7)) for m in ms for dt in (-.0022,.0017)); x=sosfilt(butter(2,br,fs=SR,output='sos'),x)*e*g/len(ms); i=int(t0*SR); m_=min(n,N-i); dry[i:i+m_,ch]+=x[:m_]*.6; wet[i:i+m_,ch]+=x[:m_]*.6
def noise(t0,t1,g,fq,q=.5,env=None,pan=0,rev=.4):
    n=int((t1-t0)*SR); u=np.linspace(0,1,n); x=r.normal(size=n); lo=hi=0.; o=np.zeros(n); F=2*np.sin(np.pi*np.minimum(fq(u),9000)/SR)
    for i in range(n):
        lo+=F[i]*hi; h=x[i]-lo-q*hi; hi+=F[i]*h; o[i]=hi
    add(o*env(u),t0,g,pan,rev)
hump=lambda c,w:(lambda u:np.exp(-((u-c)/w)**2)*np.minimum(1,(1-u)*12))
# armonia: la menor suspendida -> fa -> do abierto al final
pad([45,52,59,64],0,4.0,.16); pad([41,48,55,60,64],4.1,8.6,.17,.8); pad([38,45,53,57,64],8.6,11.0,.17,.8); pad([41,48,57,60,67],11.0,12.9,.20,.5); pad([36,48,55,64,67,71],12.9,14.6,.24,.7,1.4,1500)
for a,m in ((0,33),(4.15,29),(8.6,26),(11,29),(12.9,24)):
    u=np.arange(int(3.6*SR))/SR; add(np.sin(2*np.pi*f(m)*u)*np.minimum(1,u*4)*np.exp(-u*.7),a,.20,0,.1)
for k,m in enumerate([76,83,81,88]): add(bell(m,2.4),.15+k*.42,.05,(-.4,.4)[k%2],.8)
# caida hacia el surco y entrada
noise(1.3,4.6,.30,lambda u:180+3800*u**2.6,.45,hump(.86,.24)); noise(3.7,5.6,.16,lambda u:2600*(1-u)**2+160,.5,hump(.25,.22),0,.7)
def thump(t0,g,f0=95):
    u=np.arange(int(.9*SR))/SR; add(np.sin(2*np.pi*(38*u+(f0-38)*(1-np.exp(-u*16))/16))*np.exp(-u*5)*np.minimum(1,u*500),t0,g,0,.35)
thump(4.05,.55); thump(9.12,.30); thump(11.25,.38); thump(12.55,.34)
# impulso que viaja por el axon
for k,x in enumerate(np.arange(5.0,9.0,.25)): add(bell([69,72,76,79,81,84][(k*2)%6]+(12 if k%4==3 else 0),.9,.6),x,.055+.003*k,.6*np.sin(k*1.3),.65)
noise(8.4,9.8,.10,lambda u:900+4200*u,.25,hump(.55,.25))
# fusion de vesiculas y apertura de receptores
FT=[10.55,10.15,9.85,10.0,10.35,10.75]
for k,x in enumerate(sorted(FT)):
    u=np.arange(int(.22*SR))/SR; add(np.sin(2*np.pi*(260*u+420*u*u*3))*np.exp(-u*22)*np.minimum(1,u*600),x,.30,FT.index(x)*.24-.6,.4)
    add(bell([72,76,79,83,84,88][k],1.6),x+.05,.075,FT.index(x)*.24-.6,.7); add(bell([84,88,91,95,96,100][k],1.2,.5),x+.62,.045,.5-FT.index(x)*.2,.85)
noise(11.0,13.1,.13,lambda u:500+2600*np.sin(np.pi*u),.4,hump(.7,.22))
for k in range(17): add(bell([72,76,79,83,84,88,91,95][int(r.integers(8))],1.8,.6),13.0+k*.16,.042*(1-k/24),r.uniform(-.8,.8),.85)
u=np.arange(int(3.2*SR))/SR; ir=np.stack([r.normal(size=len(u)),r.normal(size=len(u))],1)*np.exp(-u*2.1)[:,None]; ir=sosfilt(butter(2,[250,6500],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))
mix=dry+.55*np.stack([fftconvolve(wet[:,c],ir[:,c])[:N] for c in (0,1)],1)
mix=sosfilt(butter(2,28,'high',fs=SR,output='sos'),mix,axis=0)*np.clip((D-t)/1.1,0,1)[:,None]**1.3; mix=np.tanh(mix/np.abs(mix).max()*1.6)*.8
w=wave.open('../exports/sonido.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype('<i2').tobytes())
