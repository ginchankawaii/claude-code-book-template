"""C6 and the operating point: 0.01-lot steps at 280k / 1M / 3M, s=1 and the C1 s. Oracle loop (rounding delays entries).
Lost entry (I16) = entry of the unrounded run (same s, same start balance) whose size truncates to 0 lots."""
import sys, json, time, numpy as np
from multiprocessing import Pool
import sleeves as S
MJ = json.load(open(f"{S.OUT}/blend_main.json"))
SS = {"base": 1.0, "E3": MJ["E3"]["s"], "E5": MJ["E5"]["s"]}; MK = {"base": S.E1, "E3": S.E3, "E5": S.E5}
def regime_end(n, i):                                   # first bar whose previous close is not above the SMA
    m = S.sma(n); k = i
    while k < S.N and S.CL[k-1] > m[k-1]: k += 1
    return k
def job(a):
    nm, c, b0, s = a; L = MK[nm](c)
    r = S.oracle(L, 5, b0, 1000, s=s, keep=True); q = S.oracle(L, 5, b0, 1, s=s, keep=True)
    ent = {}
    for x in r["log"]: ent.setdefault(x["n"], []).append(x["i"])
    lost = later = 0; lp = 0.0; keep = []
    for x in q["log"]:
        rr = (x["units"]//1000)*1000; keep.append(rr/x["units"])
        if rr == 0:
            lost += 1; lp += x["pnl"]/x["bal"]*100; e = regime_end(x["n"], x["i"])
            later += any(x["i"] <= z < e for z in ent.get(x["n"], []))
    lots = np.array([x["units"] for x in r["log"]])/1e5 if r["log"] else np.array([0.])
    return a, dict(cagr=r["cagr"], mdd=r["mdd"], sharpe=r["sharpe"], ent=r["entries"], ucagr=q["cagr"], umdd=q["mdd"], uent=q["entries"], lost=lost, later=later, lostpnl=lp,
                   kept=float(np.mean(keep)), kept_w=float(sum((x["units"]//1000)*1000 for x in q["log"])/sum(x["units"] for x in q["log"])), one=float(np.mean(lots <= 0.0101)), maxlot=float(lots.max()), g=float(r["gross"].mean()), ug=float(q["gross"].mean()), gmax=float(r["gross"].max()))
if __name__ == "__main__":
    names = sys.argv[1].split(","); t0 = time.time(); J = []
    for nm in names:
        for b0 in (280_000.0, 1_000_000.0, 3_000_000.0):
            for s in ([1.0] if nm == "base" else [1.0, SS[nm]]):
                J += [(nm, c, b0, s) for c in (S.BASE if nm == "base" else S.CENT)]
    with Pool(2) as P: R = P.map(job, J, chunksize=1)
    out = {}
    for a, d in R: out.setdefault((a[0], a[2], a[3]), []).append(d)
    for (nm, b0, s), rows in out.items():
        f = lambda q: np.array([x[q] for x in rows])
        print(f"{nm:4s} start {b0:>9,.0f} s={s:.4f}: mean CAGR {f('cagr').mean():6.3f} (min {f('cagr').min():.2f} max {f('cagr').max():.2f} sd {f('cagr').std():.2f}) DD {f('mdd').mean():.2f} (worst {f('mdd').max():.1f}) Sharpe {f('sharpe').mean():.3f} | unrounded CAGR {f('ucagr').mean():.3f} DD {f('umdd').mean():.2f} | entries {f('ent').mean():.0f} vs {f('uent').mean():.0f} unrounded; "
              f"size 0 at entry {f('lost').mean():.0f} ({f('lost').sum()/f('uent').sum()*100:.0f}%), of which entered later in the same up-regime {f('later').sum()/max(1,f('lost').sum())*100:.0f}%, never {100-f('later').sum()/max(1,f('lost').sum())*100:.0f}%; lost entries' own P&L (sum of % of balance) {f('lostpnl').mean():+.1f} | size kept {f('kept_w').mean()*100:.0f}% of the units | 0.01-lot tickets {f('one').mean()*100:.0f}% | mean leverage {f('g').mean():.2f} vs {f('ug').mean():.2f}", flush=True)
        print("       CAGR " + " ".join(f"{x:.2f}" for x in f("cagr")) + " | DD " + " ".join(f"{x:.1f}" for x in f("mdd")))
    json.dump({f"{k[0]}|{int(k[1])}|{k[2]:.4f}": v for k, v in out.items()}, open(f"{S.OUT}/blend_c6_{'_'.join(names)}.json", "w"))
    print("sec", round(time.time()-t0, 1))
