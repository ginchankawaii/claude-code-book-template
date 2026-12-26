"""OP曲を合成する(外部音源・サンプル不使用)。BPM160 / 60小節 = 90秒。"""
import numpy as np, sys, re
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR=48000; E=0.1875; BAR=8*E; N=int(90*SR); rng=np.random.default_rng(7)
def hz(n):
    if isinstance(n,(int,np.integer)): return 440*2**((n-69)/12)
    m=re.match(r'([A-G])([#b]?)(\d)',n); return hz('C D EF G A B'.index(m[1])+(m[2]=='#')-(m[2]=='b')+12*(int(m[3])+1))
def filt(x,f,k='low',o=2): return sosfilt(butter(o,np.array(f)/(SR/2),k,output='sos'),x)
class Tr:
    def __init__(s): s.b=np.zeros((2,N+SR*4))
    def add(s,x,t,g=1,pan=0):
        i=int(t*SR); L=np.cos((pan+1)*np.pi/4)*1.414; R=np.sin((pan+1)*np.pi/4)*1.414
        if x.ndim==1: x=np.stack([x*L,x*R])
        j=min(i+x.shape[1],s.b.shape[1]); s.b[:,i:j]+=g*x[:,:j-i]
def env(n,a,d,s,r,hold):
    t=np.arange(n)/SR; e=np.minimum(t/a,1)*(s+(1-s)*np.exp(-np.maximum(t-a,0)/d)); return e*np.clip(1-(t-hold)/r,0,1)
def saw(ph): return 2*(ph%1)-1
def lead(f,dur,f0=None,bright=5200):
    n=int((dur+.12)*SR); t=np.arange(n)/SR
    vib=1+.0058*np.sin(2*np.pi*5.6*t)*np.clip((t-.16)/.2,0,1)
    fr=f*vib*(1 if f0 is None else (f0/f)**np.exp(-t/.018)); ph=np.cumsum(fr)/SR
    x=np.stack([sum(saw(ph*(1+d*q)+k*.31) for k,d in enumerate([-.0045,0,.004])) for q in(1,-1.2)])/3
    x+=.35*np.sin(2*np.pi*ph)+.2*np.sign(np.sin(2*np.pi*ph))
    return filt(x,bright)*env(n,.008,.35,.72,.1,dur)
def flute(f,dur):
    n=int((dur+.15)*SR);t=np.arange(n)/SR;ph=2*np.pi*np.cumsum(f*(1+.005*np.sin(2*np.pi*5.2*t)*np.clip((t-.15)/.2,0,1)))/SR
    return (np.sin(ph)+.32*np.sin(2*ph)+.14*np.sin(3*ph)+.05*filt(rng.standard_normal(n),[f*.9,min(f*4,9000)],'band'))*env(n,.03,.4,.75,.12,dur)
def piano(f,dur,v=1):
    n=int((dur+.5)*SR);t=np.arange(n)/SR;x=np.zeros(n)
    for k in range(1,11):
        fk=f*k*np.sqrt(1+.0004*k*k)
        if fk<16000: x+=np.sin(2*np.pi*fk*t+k)*np.exp(-t*(1.1+.55*k)*(f/330)**.4)/k**(1.25+.35*(1-v))
    x[:600]+=filt(rng.standard_normal(600),3000)*.08*np.linspace(1,0,600); return x*env(n,.002,9,1,.4,dur)*v
def bell(f,dur=1.6):
    n=int(dur*SR);t=np.arange(n)/SR; return np.sin(2*np.pi*f*t+1.6*np.exp(-t*5)*np.sin(2*np.pi*f*3.5*t))*np.exp(-t*3.2)*np.minimum(t/.002,1)
def pad(notes,dur,cut=2600):
    n=int((dur+.35)*SR);t=np.arange(n)/SR;x=np.zeros((2,n))
    for m in notes:
        for d in(-.006,-.002,.003,.007):
            p=rng.random(); q=saw(hz(m)*(1+d)*t+p); x[0]+=q*(1 if d<0 else .4); x[1]+=q*(1 if d>0 else .4)
    return filt(x,cut)*env(n,.09,1,.9,.3,dur)/len(notes)/3
def guitar(root,dur,mute=False):
    n=int((dur+.06)*SR);x=np.zeros(n)
    for m,g in((root,1),(root+7,.8),(root+12,.6)):
        p=int(SR/hz(m));buf=filt(rng.uniform(-1,1,p),6500);reps=n//p+2;y=np.empty(reps*p);b=buf
        for i in range(reps): y[i*p:(i+1)*p]=b; b=(.5 if not mute else .487)*(b+np.roll(b,1))
        x+=g*y[:n]
    x=np.tanh(x*(7 if not mute else 5)); x=filt(filt(x,110,'high'),4200,'low',3)
    return x*env(n,.002,2 if not mute else .07,.8 if not mute else 0,.05,dur)
def bass(f,dur):
    n=int((dur+.03)*SR);t=np.arange(n)/SR;x=filt(saw(f*t)+.5*np.sign(np.sin(2*np.pi*f*t)),900)+.9*np.sin(2*np.pi*f*t)
    return np.tanh(x*1.2)*env(n,.004,.25,.7,.03,dur)
def kick():
    t=np.arange(int(.32*SR))/SR;return np.sin(2*np.pi*(48*t+ 5.2*(1-np.exp(-t*32))))*np.exp(-t*11)+.25*filt(rng.standard_normal(len(t)),4000,'high')*np.exp(-t*300)
def snare(g=1):
    t=np.arange(int(.28*SR))/SR;return (.65*np.sin(2*np.pi*(185*t+1.2*(1-np.exp(-t*50))))*np.exp(-t*22)+.75*filt(rng.standard_normal(len(t)),[1200,11000],'band')*np.exp(-t*17))*g
def hat(o=False):
    t=np.arange(int((.3 if o else .06)*SR))/SR;return filt(rng.standard_normal(len(t)),7500,'high')*np.exp(-t*(13 if o else 75))
def crash():
    n=int(2.4*SR);t=np.arange(n)/SR;return filt(rng.standard_normal((2,n)),3800,'high')*np.exp(-t*2.1)
def tom(f):
    t=np.arange(int(.35*SR))/SR;return np.sin(2*np.pi*(f*t+2*(1-np.exp(-t*25))))*np.exp(-t*9)
def riser(d,up=True):
    n=int(d*SR);t=np.linspace(0,1,n);x=rng.standard_normal((2,n));y=np.zeros_like(x);B=24
    for i in range(B):
        c=300*2**(5*(i+.5)/B); w=np.exp(-((t*B-i)/1.6)**2); y+=filt(x,[c*.8,min(c*1.6,20000)],'band')*w
    return y*t**1.8
C={'D':(38,[62,66,69]),'A/C#':(37,[61,64,69]),'Bm':(35,[62,66,71]),'F#m':(42,[61,66,69]),'G':(43,[62,67,71]),'D/F#':(42,[62,66,69]),'Em':(40,[64,67,71]),'A':(45,[61,64,69]),
   'Bm/A':(33,[62,66,71]),'Bb':(46,[62,65,70]),'C':(48,[64,67,72]),'Asus':(45,[62,64,69]),'Dadd9':(38,[64,66,69,74]),'Gadd9':(43,[62,67,69,71])}
CH=('Dadd9 A/C# Bm G D A/C# G A '          # イントロ
    'D A/C# Bm F#m G D/F# Em A D A/C# Bm F#m G A Bm A ' # A
    'Bm Bm/A G D/F# Em F#m G Asus '       # B
    'G A F#m Bm G A D D G A F#m Bm Em A Bm Bm/A G A Bb C ' # サビ
    'D A/C# G A G A D D').split(); assert len(CH)==60
def seq(txt): # "音:8分音符数"
    out=[];p=0
    for w in txt.split():
        n,l=w.split(':');l=float(l)
        if n!='R':out.append((p,n,l))
        p+=l
    assert p%8==0,(p,txt); return out
HOOK=seq('F#5:1 A5:1 D6:2 C#6:1 A5:1 E5:2 | F#5:1 B5:1 D6:2 C#6:1 B5:1 A5:2'.replace('| ',''))
INTRO_Q=seq('F#5:4 E5:2 A5:2 D5:4 C#5:2 E5:2 F#5:4 D5:2 B4:2 D5:6 R:2')
INTRO=seq('F#5:1 A5:1 D6:2 C#6:1 A5:1 F#5:2 E5:1 A5:1 C#6:2 B5:1 A5:1 E5:2 G5:1 B5:1 D6:2 B5:2 A5:1 G5:1 A5:3 B5:1 C#6:2 E6:2')
VERSE=seq('F#4:1 A4:1 D5:2 C#5:1 D5:1 A4:2 E4:1 A4:1 C#5:2 B4:1 A4:1 E4:2 D4:1 F#4:1 B4:2 A4:1 B4:1 D5:2 C#5:4 A4:2 R:2 B4:2 B4:1 A4:1 B4:2 D5:2 A4:3 F#4:1 A4:4 G4:2 A4:1 B4:1 E5:2 D5:2 C#5:6 R:2 '
 'F#4:1 A4:1 D5:2 C#5:1 D5:1 F#5:2 E5:1 C#5:1 A4:2 B4:1 C#5:1 E5:2 D5:1 B4:1 F#4:2 B4:1 C#5:1 D5:2 C#5:3 B4:1 A4:2 R:2 B4:2 D5:2 G5:2 F#5:2 E5:3 D5:1 C#5:2 E5:2 D5:3 C#5:1 B4:4 A4:2 B4:2 C#5:4')
BR=seq('D5:4 C#5:2 D5:2 F#5:6 E5:2 D5:4 B4:2 D5:2 A4:8 G4:2 B4:2 E5:2 D5:2 C#5:4 A4:2 C#5:2 D5:2 E5:2 F#5:2 G5:2 A5:6 R:2')
CHO=seq('F#5:3 G5:1 F#5:2 D5:2 E5:3 F#5:1 E5:2 A4:2 C#5:3 D5:1 C#5:2 A4:2 D5:6 D5:1 E5:1 F#5:2 G5:2 A5:2 B5:2 A5:3 E5:3 F#5:1 G5:1 F#5:6 A5:2 A5:4 A4:1 B4:1 D5:1 E5:1 '
 'F#5:3 G5:1 F#5:2 D5:2 E5:3 F#5:1 E5:2 C#5:2 C#5:2 F#5:2 A5:2 C#6:2 B5:5 A5:1 F#5:2 G5:3 F#5:1 G5:2 B5:2 A5:3 G5:1 F#5:2 E5:2 F#5:3 E5:1 D5:4 A4:2 B4:2 D5:2 E5:2 '
 'B5:3 A5:1 G5:2 D5:2 C#6:3 B5:1 A5:2 E5:2 D5:2 F5:2 Bb5:4 C6:4 Bb5:2 C6:2')
OUT=seq('D6:8 C#6:2 A5:2 E5:4 G5:1 B5:1 D6:2 B5:2 G5:2 A5:2 C#6:2 E6:4 D6:3 B5:1 G5:2 B5:2 C#6:3 A5:1 E5:2 C#6:2 D6:8 R:8')
mel,ld,keys,pd,gt,bs,dr,kb,fx=[Tr() for _ in range(9)]
def play(tr,sq,bar,fn,g,pan=0,oct=0):
    prev=None
    for p,n,l in sq:
        f=hz(n)*2**oct; tr.add(fn(f,l*E*.96),bar*BAR+p*E,g,pan)
play(keys,INTRO_Q,0,lambda f,d:piano(f,d,.8),.5); play(fx,INTRO_Q,0,lambda f,d:bell(f*2),.1,.3)
play(ld,INTRO,4,lead,.33); play(ld,INTRO,4,lead,.12,.3,1)
play(mel,VERSE,8,flute,.36); play(keys,VERSE,8,lambda f,d:piano(f,d,.9),.2,-.2)
play(mel,BR,24,flute,.44); play(ld,[x for x in BR if x[0]>=32],24,lead,.13,.2)
play(ld,CHO,32,lead,.44); play(ld,CHO,32,lambda f,d:lead(f,d,None,3000),.17,-.35,-1); play(mel,CHO,32,flute,.2)
# 3度/5度下のハモリ(後半)
sc=[2,4,6,7,9,11,1]
def harm(sq,lo):
    o=[]
    for p,n,l in sq:
        if p<lo: continue
        m=round(69+12*np.log2(hz(n)/440)); ch=[x%12 for x in C[CH[32+int(p//8)]][1]]
        k=m-3
        while k%12 not in ch: k-=1
        o.append((p,k,l))
    return o
play(ld,harm(CHO,64),32,lead,.17,.4)
play(ld,OUT,52,lead,.36); play(mel,OUT,52,flute,.16)
# 伴奏
for b,ch in enumerate(CH):
    r,v=C[ch]; t=b*BAR; sec='i0' if b<4 else 'i1' if b<8 else 'a' if b<24 else 'b' if b<32 else 'c' if b<52 else 'o'
    full=sec in('i1','c') or (sec=='o' and b<58); last=b>=58
    r0=r-12 if r>43 else r
    if b==59: continue
    pd.add(pad([x for x in v]+([v[0]+12] if full else []),BAR*(2.2 if b==58 else 1),3400 if full else 1700),t,{'i0':.45,'a':.35,'b':.6}.get(sec,.55))
    arp=[v[0],v[1],v[2],v[1]+12,v[0]+12,v[2],v[1],v[2]]
    if b==58:
        for i,m in enumerate([50,57,62,66,69,74,78,81,86]): keys.add(piano(hz(m),4.2,1),t+i*.018,.3)
        gt.add(guitar(38,2.9),t,.16,-.8);gt.add(guitar(38,2.9),t,.16,.8);bs.add(bass(hz(38),2.6),t,.42);kb.add(kick(),t,.9);dr.add(crash(),t,.3);dr.add(snare(),t,.5)
        for i,m in enumerate([86,90,93,98,102,105]): fx.add(bell(hz(m),2.4),t+.75+i*E/2,.1,(-1)**i*.5)
        continue
    for i,m in enumerate(arp): keys.add(piano(hz(m+(12 if sec in('i0','b') else 0)),E*1.6,.75),t+i*E,{'i0':.24,'b':.22,'a':.17}.get(sec,.13),(-1)**i*.4)
    if sec=='a' and b%2: 
        for i in(0,3,6): fx.add(bell(hz(v[i%3]+24),.8),t+i*E,.045,.6)
    if full:
        for pan in(-.85,.85):
            for p,l in((0,3),(3,3),(6,2)): gt.add(guitar(r0 if r0>=38 else r0+12,l*E),t+p*E+rng.uniform(0,.006),.15,pan)
        for i in range(8): bs.add(bass(hz(r0+(12 if i in(3,7) else 0)),E*.9),t+i*E,.42)
    elif sec=='a':
        for i in range(8): gt.add(guitar((r0 if r0>=38 else r0+12),E*.7,True),t+i*E,.17 if b>=16 else .1,.7*(-1)**(i//4))
        for p,l in((0,3),(3,1),(4,3),(7,1)): bs.add(bass(hz(r0),l*E*.85),t+p*E,.36)
    elif sec=='b':
        bs.add(bass(hz(r0),BAR*.95),t,.34)
        for pan in(-.8,.8): gt.add(guitar(r0 if r0>=38 else r0+12,BAR),t,.07,pan)
    # ドラム
    K=lambda p,g=1:kb.add(kick(),t+p*E,.9*g)
    S=lambda p,g=1:dr.add(snare(),t+p*E,.55*g)
    H=lambda p,o=False,g=1:dr.add(hat(o),t+p*E,.17*g,.35)
    if full:
        [K(p) for p in((0,3,4) if b%2 else (0,3,5))]; S(2);S(6);[H(p,p%2==1,1 if p%2==0 else .8) for p in range(8)]
        if b in(4,32,36,40,44,48,52,56): dr.add(crash(),t,.3,0)
        if b%4==3 and b not in(51,): [S(p,.55+.12*i) for i,p in enumerate((6.5,7,7.5))]
        if b in(39,51): [dr.add(tom(f),t+p*E,.5,q) for p,f,q in((4,170,-.4),(5,140,0),(6,110,.3),(7,90,.5))]
    elif sec=='a':
        K(0);K(3 if b%2 else 5,.8);S(2,.8);S(6,.8);[H(p,False,.9 if p%2==0 else .55) for p in range(8)]
        if b>=16:[H(p+.5,False,.35) for p in range(8)]
        if b in(8,16):dr.add(crash(),t,.22)
        if b in(15,23):[S(p,.4+.1*i) for i,p in enumerate((5,6,6.5,7,7.5))]
    elif sec=='b':
        if b<28: K(0,.7); S(4,.4); [H(p,False,.5) for p in(2,6)]
        elif b<30: [K(p,.8) for p in(0,2,4,6)]; S(4,.6)
        elif b==30: [K(p,.8) for p in(0,2,4,6)]; [S(p,.25+.04*p) for p in range(8)]
        else: [S(p/2,.3+.05*p) for p in range(12)]
    if b==3: [dr.add(tom(f),t+p*E,.5,q) for p,f,q in((4,170,-.4),(5,140,0),(6,110,.3),(6.5,110,.3),(7,90,.5),(7.5,90,.5))]
for at,d in((4*BAR,3),(16*BAR,1.5),(32*BAR-2*E,4),(48*BAR,1.5),(52*BAR,2)): fx.add(riser(d),at-d,.16)
def reverb(x,d,pre=.02):
    n=int(d*SR);t=np.arange(n)/SR;ir=filt(rng.standard_normal((2,n)),[250,7000],'band')*np.exp(-t*6.9/d);ir/=np.sqrt((ir**2).sum(1,keepdims=True))
    w=fftconvolve(x,ir,axes=1)[:,:x.shape[1]];return np.roll(w,int(pre*SR),1)
def delay(x,s,fb=.35):
    y=np.zeros_like(x);k=int(s*SR)
    for i in range(1,5):
        z=np.zeros_like(x);z[:,k*i:]=x[:,:-k*i]; y+=(z[::-1] if i%2 else z)*fb**i
    return y
# サイドチェイン
kt=np.max(np.abs(kb.b),0);duck=np.ones(kt.size);e=0;step=240
for i in range(0,kt.size,step): e=max(kt[i:i+step].max(),e*.955); duck[i:i+step]=1-.38*min(e,1)
duck=filt(duck-1,60)+1
L=ld.b+.35*delay(ld.b,E*2); M=mel.b+.4*delay(mel.b,E*2)
mix=L*.9+M+keys.b*1.15+(pd.b*.8+gt.b*.95+bs.b)*duck+dr.b*.85+kb.b*.85+fx.b
mix+=.2*reverb(L+M*1.3+keys.b*1.4+pd.b*.5+fx.b*2,2.0)+.07*reverb(dr.b,.9)
mix=filt(mix[:,:N],28,'high'); 
t=np.arange(N)/SR; mix*=np.clip((90-t)/1.2,0,1)
mix*=np.interp(t,[0,5.9,6,11.9,12,23.9,24,35.9,36,42,47.6,48,90],[.62,.7,.9,.9,.6,.62,.68,.7,.6,.64,.85,1,1])  # 場面ごとの抑揚
mix/=np.percentile(np.abs(mix),99.9); mix=np.tanh(mix*1.05)*.88  # 穏やかなソフトクリップ
if len(sys.argv)>2:
    for nm,b in dict(lead=L,mel=M,keys=keys.b,pad=pd.b,gt=gt.b,bass=bs.b,dr=dr.b,kick=kb.b,fx=fx.b).items(): print(nm,[round(float(np.sqrt((b[:,int(a*SR):int(z*SR)]**2).mean())),3) for a,z in((0,6),(6,12),(12,36),(36,48),(48,78),(78,88))])
wavfile.write(sys.argv[1],SR,(mix.T*32767).astype(np.int16))
