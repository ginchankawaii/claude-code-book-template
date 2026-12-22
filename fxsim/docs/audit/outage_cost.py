"""Audit 2026-12-22. Closed-bar live cadence with (1) stop DETECTED only at the next poll, and (2) outages
(MT5 logged out after a reboot): brain and EA act on nothing, the broker stop stays live.
Policies at the end of an outage longer than the signal TTL: FLAT (today: EA closes at login, the rule re-enters
on a newer closed bar) or HOLD (the standing order is still valid)."""
import math, sys, numpy as np, pandas as pd
import rp
from scripts import research_harness as H
from scripts import monitor_envelope as M
A=M._arrays(); RISK,HS=0.024,rp.HS
def replay(n_sma, phase=5.0, detect="actual", pdelay=0., seed=0, dead=None, policy="FLAT", bal0=1e6, lot=1, ttl_h=2):
    cl,hi,lo,op,atr,t,sec=(A[k] for k in ("cl","hi","lo","op","atr","t","sec")); sma=H.sma(n_sma,A["src"]); n=len(cl)
    dead=np.zeros(n,bool) if dead is None else dead
    bal,u,entry,stop=bal0,0,0.,0.; last=-1e18; mark=-1; pend=None; trades=0; eq=np.empty(n-H.WARMUP); ndead=0; cuts=0; late=0; nstop=0
    rg=np.random.default_rng(seed)
    looks=[(phase+m)/60 for m in range(0,60,10)]
    def close(fill):
        nonlocal bal,u,trades
        bal+=u*(fill-entry); u=0; trades+=1
    for k,i in enumerate(range(H.WARMUP,n)):
        o,h,l,c=op[i],hi[i],lo[i],cl[i]; av=atr[i-1] if not math.isnan(atr[i-1]) else .1
        def hit(when_f):      # stop filled inside bar i at fraction when_f
            nonlocal pend,mark,last,nstop
            nstop+=1
            if detect=="actual": mark=(i if rg.random()<pdelay else i-1); last=sec[i]+when_f*3600; pend=None
            else: pend=True
        if u and o<=stop: close(o-HS); hit(0.)
        if not dead[i] and ndead>0:                          # first live bar after an outage
            if ndead>ttl_h and u and policy=="FLAT": close(o-HS); cuts+=1; pend=True
            ndead=0
        if dead[i]: ndead+=1
        fp=0.
        for f in looks+[1.]:
            if u:
                cand=[fp,f]+[v for v in (1/3,2/3) if fp<v<f]
                if min(M._path(o,l,h,c,g) for g in cand)<=stop: close(stop-HS); hit(f)
            fp=f
            if f==1. or math.isnan(sma[i-1]) or dead[i]: continue
            now=sec[i]+f*3600; p=M._path(o,l,h,c,f)
            if pend: mark=i-1; last=now; pend=None                # brain sees an empty book now
            if now-last<900: continue
            up=cl[i-1]>sma[i-1]
            if u and not up: close(p-HS); last=now
            elif not u and up and i-1>mark:
                sd=max(av*1.5,.05); lv=rp.ramp(cl[i-1],sma[i-1],av)
                x=min(int(bal*RISK/sd),int(lv*bal/p)); x=x//lot*lot
                if x>0: u,entry,stop=x,p+HS,p+HS-sd; last=now
        eq[k]=bal+u*(c-entry)
    y=(pd.Timestamp(t[-1])-pd.Timestamp(t[H.WARMUP])).days/365.25; pk=np.maximum.accumulate(eq)
    return dict(cagr=((eq[-1]/bal0)**(1/y)-1)*100, mdd=float(np.max((pk-eq)/pk)*100), trades=trades, cuts=cuts, nstop=nstop, eq=eq, yrs=y)
LENS=list(range(2000,2801,100))

def job(a):
    kind,n,x,s=a
    if kind=="late": r=replay(n,5,pdelay=x,seed=s); return a,r["cagr"],r["mdd"],0
    per,dur,pol=x; nb=len(A["cl"]); rng=np.random.default_rng(s); dead=np.zeros(nb,bool)
    for st in rng.integers(0,nb-dur-1,int(per*11.4)): dead[st:st+dur]=True
    r=replay(n,5,"poll",dead=dead,policy=pol); return a,r["cagr"],r["mdd"],r["cuts"]/r["yrs"]
if __name__=="__main__":
    from multiprocessing import Pool
    J=[("late",n,x,s) for n in LENS for x in (0.,.1,1.) for s in range(1 if x in(0.,1.) else 8)]
    J+=[("out",n,(p,d,pol),s) for n in LENS for p,d in ((8,20),(24,12)) for pol in ("FLAT","HOLD") for s in range(16)]
    with Pool() as P: R=P.map(job,J,chunksize=4)
    D={a:(c,m,k) for a,c,m,k in R}; b={n:D[("late",n,0.,0)] for n in LENS}
    for x,S in ((.1,8),(1.,1)):
        d=np.array([[D[("late",n,x,s)][0]-b[n][0] for n in LENS] for s in range(S)]); print(f"re-entry one bar late after {x*100:.0f}% of stops: mean {d.mean():+.2f}pt (seed sd {d.mean(1).std():.2f}) SMA2400 {d[:,4].mean():+.2f}")
    for p,dd in ((8,20),(24,12)):
        g=lambda pol,j:np.array([[D[("out",n,(p,dd,pol),s)][j]-b[n][j] for n in LENS] for s in range(16)])
        F,Hh=g("FLAT",0),g("HOLD",0); q=Hh.mean(1)-F.mean(1); cu=np.mean([D[("out",n,(p,dd,"FLAT"),s)][2] for n in LENS for s in range(16)])
        print(f"{p}/yr x {dd}h, cuts {cu:.1f}/yr: FLAT {F.mean():+.2f}pt dd {g('FLAT',1).mean():+.1f} | HOLD {Hh.mean():+.2f}pt dd {g('HOLD',1).mean():+.1f} | HOLD-FLAT {q.mean():+.2f} sd {q.std():.2f} better {np.mean(q>0)*100:.0f}% | SMA2400 FLAT {F[:,4].mean():+.2f} HOLD {Hh[:,4].mean():+.2f}")
