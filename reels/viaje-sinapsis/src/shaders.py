COMMON='''
float h31(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
 mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
// lineas de buril: separacion constante en pantalla (px), grosor segun cobertura
float eng(float c,float cov,float px){
 float g=length(vec2(dFdx(c),dFdy(c)))+1e-9; float l=log2(px*g); float k=floor(l),f=l-k; float P=exp2(k);
 float de=abs(fract(c/(2.*P)+.5)-.5)*2.*P/g, dо=abs(fract(c/(2.*P))-.5)*2.*P/g; float sp=P/g;
 return clamp(max(cov*sp*(1.+f)*.5-de,cov*sp*(1.-f)*.5-dо)+.5,0.,1.)*step(.004,cov);}
'''.replace('dо','dq')
MESH_V='''#version 330
in vec3 p; in vec3 n; in vec3 a; // s,path,ang
in mat4 M; in vec4 tint; in vec4 fx; // fx: frente senal, ancho, brillo, tono
uniform mat4 VP; uniform vec3 eye;
out vec3 wp; out vec3 lp; out vec3 wn; out vec3 at; out vec4 tn; out vec4 fz;
void main(){ vec4 w=M*vec4(p,1.); wp=w.xyz; lp=p; wn=mat3(M)*n; at=a; at.xy*=length(M[0].xyz); tn=tint; fz=fx; gl_Position=VP*w; }'''
MESH_F='''#version 330
in vec3 wp; in vec3 lp; in vec3 wn; in vec3 at; in vec4 tn; in vec4 fz;
uniform vec3 eye,Ld,fogc,sigc; uniform vec2 fog; uniform float px,wedge,dark,nf,pxs; uniform int mode; uniform mat3 V3;
layout(location=0) out vec4 o; layout(location=1) out vec4 g;
'''+COMMON+'''
void main(){
 if((mode==1||mode==8) && abs(at.z)<wedge) discard;
 float ds_=1.; vec3 n=normalize(wn), v=normalize(eye-wp); float dist=length(eye-wp);
 if(nf>.01 && mode==0){ float k=smoothstep(nf*.38,nf,dist); if(k<1.){ ds_=-1.; vec2 s=mat2(.8,-.6,.6,.8)*gl_FragCoord.xy/(9.*pxs); if(length(fract(s)-.5)>k*.75) discard; } }
 bool back=dot(n,v)<0.; if(back) n=-n;
 float lam=dot(n,Ld)*.5+.5; float nv=max(dot(n,v),0.);
 float nz=vn(wp*1.7/ max(.15,dist*.09));
 float dk=pow(1.-lam,1.25)*1.25+ (1.-nv)*.28 + fz.w + (nz-.5)*.22;
 if((mode==1||mode==8)&&back) dk+=.18;
 float cov=smoothstep(.24,1.05,dk)*.80;
 float c1=at.x; if(mode==4) c1=lp.y*1.; 
 float wob=vn(wp*3./max(.15,dist*.09));
 float ink=eng(c1+wob*fwidth(c1)*3.,cov,px);
 float cv2=smoothstep(.72,1.25,dk)*.62;
 ink=max(ink,eng(dot(wp,vec3(.62,.55,.56)),cv2,px*.95));
 vec3 base=mix(vec3(.90,.90,.89),tn.rgb,tn.a); base*=mix(1.04,.80,smoothstep(.1,1.1,dk));
 vec3 inkc=mix(vec3(.055,.055,.075),tn.rgb*.18,tn.a*.7);
 if(mode==2){ // vesiculas: puntos dorados (neurotransmisor) dentro
   vec3 q=V3*normalize(wn); float d=1.; for(int i=0;i<7;i++){float t=float(i)*2.4; float r=i==0?0.:(.48); d=min(d,length(q.xy-r*vec2(cos(float(i)*1.0472),sin(float(i)*1.0472))));}
   float w=fwidth(q.x)+.01; float m=smoothstep(.17+w,.17-w,d); base=mix(base,vec3(.93,.66,.16),m*.95); ink*=1.-m*.8;}
 if(mode==6){ float u=lp.x*15.; float k=floor(u),fr=fract(u); float yy=lp.y/.22; float sgn=mod(k,2.)*2.-1.; float cr=smoothstep(.36,.26,abs(fr-.5))*step(-.5,yy*sgn); float inn=smoothstep(.42,.50,nv)*step(abs(lp.x),.56);
   base=mix(base,mix(vec3(.52,.33,.24),vec3(.99,.90,.78),cr),inn); float ed=smoothstep(.10,.0,abs(abs(fr-.5)-.31))*step(-.5,yy*sgn)*inn; ink=max(ink*(1.-inn*.7),ed*.85);}
 if(mode==8){ ink=max(ink,eng(at.x+wob*fwidth(at.x)*3.,.17,px)); }
 if(mode==3){ ink*=.0; float st=step(vn(vec3(gl_FragCoord.xy*.45,1.)),.18); base=vec3(.965,.955,.93)-st*.32; }
 vec3 col=mix(base,inkc,ink);
 float e=0.; 
 if(fz.y>0.){ float d=at.y-fz.x; e=exp(-d*d/(fz.y*fz.y))*fz.z; if(d<0.) e=max(e,fz.z*.38*exp(d/(fz.y*3.5))); }
 if(mode==5) e=fz.z;
 col=mix(col,mix(sigc*1.05,inkc,ink*.72),clamp(e,0.,1.)*.86);
 float f=clamp((dist-fog.x)/(fog.y-fog.x),0.,1.); f=1.-(1.-f)*(1.-f); 
 col=mix(col,fogc,f)*dark; e*=(1.-f*.85);
 o=vec4(col,e*dark); g=vec4(n*(1.-f)*dark,dist*ds_);
}'''
IMG_V='''#version 330
in vec2 q; uniform mat4 VP; uniform sampler2D hm; uniform vec2 sz; uniform float amp; out vec2 uv; out vec2 w;
void main(){ uv=q; float h=texture(hm,q).r; w=q; vec3 p=vec3((q-vec2(HX,HY))*sz*vec2(1,-1),h*amp); w=p.xy; gl_Position=VP*vec4(p,1.);}'''
IMG_F='''#version 330
in vec2 uv; in vec2 w; uniform sampler2D tx,rad,hm; uniform float d,t,px,glow; uniform vec2 ts;
layout(location=0) out vec4 o; layout(location=1) out vec4 g;
'''+COMMON+'''
vec4 cub(vec2 u){ vec2 x=u*ts-.5,f=fract(x); x-=f; vec2 w0=(1.-f)*(1.-f)*(1.-f)/6.,w1=(4.-6.*f*f+3.*f*f*f)/6.,w3=f*f*f/6.,w2=1.-w0-w1-w3;
 vec2 g0=w0+w1,g1=w2+w3,h0=x-.5+w1/g0+ .0,h1=x+1.5+w3/g1; h0=(h0)/ts;h1=(h1)/ts;
 return (textureLod(tx,h0,0.)*g0.x+textureLod(tx,vec2(h1.x,h0.y),0.)*g1.x)*g0.y+(textureLod(tx,vec2(h0.x,h1.y),0.)*g0.x+textureLod(tx,h1,0.)*g1.x)*g1.y; }
void main(){
 float a=atan(w.y,w.x), r=length(w); float R=texture(rad,vec2(a/6.2831853+.5,.5)).r;
 if(r<R) discard;
 float mag=fwidth(uv.x)*ts.x; vec3 c;
 if(any(lessThan(uv,vec2(0)))||any(greaterThan(uv,vec2(1)))) c=texture(tx,clamp(uv,vec2(.001),vec2(.999))).rgb; else c=mag>.8?texture(tx,uv).rgb:cub(uv).rgb;
 float l=dot(c,vec3(.3,.59,.11)); float sat=max(c.r,max(c.g,c.b))-min(c.r,min(c.g,c.b));
 float sh=smoothstep(.5,.06,mag)*(1.-smoothstep(.1,.25,sat)); float aw=clamp(mag*.55,.05,.4);
 c=mix(c,mix(vec3(.045,.045,.06),vec3(.80,.80,.80),smoothstep(.42-aw,.42+aw,l)),sh);
 // detalle grabado que aparece al acercarse: trazos radiales que se hunden en el surco
 float near=smoothstep(26.,7.,d); float sd=(r-R)/max(d,.05);
 float up=.5+.5*dot(normalize(w),normalize(vec2(-.5,.8)));
 float tone=exp(-sd*9.)*(.6+.7*up)+exp(-sd*3.2)*.42*up*(.4+1.2*vn(vec3(a*4.,2.,log(r)*2.)));
 float n1=vn(vec3(w*5./max(d,.2),3.));
 float ph=a*12.+.35*sin(a*5.)+log(max(r,.01))*1.6; 
 float ink=eng(ph,clamp((tone-.17+.22*(n1-.5))*1.15,0.,.94),px*1.15);
 float ink2=eng(log(max(r-R*.55,.01))*9.+n1*.4,clamp((tone-.62)*1.2,0.,.6),px*1.3);
 vec3 cn=mix(vec3(.80),vec3(.90),smoothstep(.05,.5,sd)*.4); cn=mix(cn,vec3(.045,.045,.06),max(ink,ink2));
 float keep=near*smoothstep(1.5,.55,sd*1.); c=mix(c,min(c,cn),near); c=mix(c,cn,near*smoothstep(9.,3.,d));
 // resplandor dorado que invita a entrar
 float gl=glow*exp(-max(r-R,0.)/(.9+d*.018)); 
 o=vec4(c,gl*.8); g=vec4(0,0,0,9999.);
}'''
BB_V='''#version 330
in vec2 q; in vec4 c; in vec4 e1; in vec4 e2; in vec4 r; // centro+fade, eje x, eje y, rect atlas
uniform mat4 VP; uniform vec3 eye; out vec2 uv; out float ds; out float fd; out vec2 qq;
void main(){ vec3 p=c.xyz+e1.xyz*q.x+e2.xyz*q.y; uv=mix(r.xy,r.zw,q*vec2(.5,-.5)+.5); fd=c.w; qq=q; ds=length(eye-p); gl_Position=VP*vec4(p,1.);}'''
BB_F='''#version 330
in vec2 uv; in float ds; in float fd; in vec2 qq; uniform sampler2D tx; uniform vec2 fog; uniform vec3 fogc; uniform float dark;
layout(location=0) out vec4 o; layout(location=1) out vec4 g;
void main(){ vec4 c=texture(tx,uv); if(c.a<.5) discard; float f=clamp((ds-fog.x)/(fog.y-fog.x),0.,1.); f=1.-(1.-f)*(1.-f);
 o=vec4(mix(mix(fogc,c.rgb/c.a,fd),fogc,f)*dark,0); g=vec4(0,0,0,ds);}'''
BG_F='''#version 330
in vec2 uv; uniform mat4 iVP; uniform vec3 eye,fogc; uniform float dark,wash,asp; uniform vec2 res;
layout(location=0) out vec4 o; layout(location=1) out vec4 g;
'''+COMMON+'''
void main(){ vec4 w=iVP*vec4(uv*2.-1.,1,1); vec3 d=normalize(w.xyz/w.w-eye);
 float n=vn(d*3.+4.)*.6+vn(d*7.)*.3+vn(d*15.)*.1; vec3 c=fogc; c=mix(c,vec3(.60,.74,.87),wash*smoothstep(.42,.78,n)*.75);
 vec2 q=uv-.5; float vg=smoothstep(.25,.75,length(q*vec2(.8,1.)));
 vec2 s=gl_FragCoord.xy/res.y*230.; s=mat2(.8,-.6,.6,.8)*s; float dt=length(fract(s)-.5); float w1=fwidth(s.x);
 float rad=(vg*.36+wash*.12*smoothstep(.45,.8,n)); c=mix(c,vec3(.12,.13,.18),smoothstep(rad+w1,rad-w1,dt)*smoothstep(.03,.2,rad)*.55);
 o=vec4(c*dark,0); g=vec4(0,0,0,9998.);}'''
FS_V='''#version 330
in vec2 q; out vec2 uv; void main(){uv=q*.5+.5; gl_Position=vec4(q,0,1);}'''
POST_F='''#version 330
in vec2 uv; uniform sampler2D c,g,b1,b2; uniform vec2 res; uniform float ow,vig,flash,t; uniform vec3 sigc; out vec4 o;
'''+COMMON+'''
float edge(vec2 u){ vec2 e=ow/res; vec4 m=texture(g,u),l=texture(g,u-vec2(e.x,0)),r=texture(g,u+vec2(e.x,0)),a=texture(g,u+vec2(0,e.y)),b=texture(g,u-vec2(0,e.y));
 if(min(m.w,min(min(l.w,r.w),min(a.w,b.w)))<0.) return 0.;
 float d=min(m.w,min(min(l.w,r.w),min(a.w,b.w))); float lp=max(abs(l.w+r.w-2.*m.w),abs(a.w+b.w-2.*m.w))/d;
 float s=max(max(length(m.xyz),max(length(l.xyz),length(r.xyz))),max(length(a.xyz),length(b.xyz)));
 float ne=max(length(l.xyz-r.xyz),length(a.xyz-b.xyz)); 
 return clamp(max(smoothstep(.022,.06,lp),smoothstep(.85,1.25,ne)),0.,1.)*smoothstep(.04,.75,s); }
void main(){ vec4 k=texture(c,uv); float E=edge(uv); vec3 col=mix(k.rgb,vec3(.045,.045,.065),E*.93);
 float gl=texture(b1,uv).a, g2=texture(b2,uv).a; 
 vec3 warm=vec3(1.,.73,.27); col=mix(col,col*vec3(1.05,.93,.66)+warm*.20,clamp(g2*1.6,0.,.8)); col=mix(col,warm,clamp(gl*.9,0.,.5)*(1.-E*.6)); col+=vec3(1.,.93,.72)*pow(clamp(gl,0.,1.),2.)*.20;
 vec2 q=uv-.5; col*=1.-vig*smoothstep(.35,.85,length(q*vec2(.75,1.)))*.38;
 float gr=vn(vec3(uv*res/ (res.x/1080.)*.55,7.))*.6+vn(vec3(uv*res/(res.x/1080.)*.16,2.))*.4; col*=.972+.056*gr;
 o=vec4(mix(col,vec3(1.,.97,.9),flash),1);}'''
BLUR_F='''#version 330
in vec2 uv; uniform sampler2D c; uniform vec2 d; out vec4 o; void main(){vec4 s=vec4(0);float w=0.;for(int i=-12;i<=12;i++){float k=exp(-float(i*i)/50.);s+=texture(c,uv+d*float(i))*k;w+=k;}o=s/w;}'''
