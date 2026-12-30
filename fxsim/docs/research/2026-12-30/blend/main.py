"""PREREG main run: baseline, E3, E5; s=1 and the same-drawdown s; C1-C4 and C7. Closed-bar phase 5, spread 0.8, no rounding."""
import json, sys, time, numpy as np, pandas as pd, sleeves as S
t0 = time.time(); B0 = 1_000_000.0
tt = pd.to_datetime(S.T[S.W:]); I20 = int(np.searchsorted(tt.values, np.datetime64("2021-01-01T00:00:00")))    # first bar of 2021
def table(name, sets, **kw):
    rows = [S.account(L, bal0=B0, full=True, **kw) for L in sets]
    return dict(name=name, sets=sets, r=rows, cagr=np.array([x["cagr"] for x in rows]), mdd=np.array([x["mdd"] for x in rows]),
                sh=np.array([x["sharpe"] for x in rows]), tr=np.array([x["trades"] for x in rows]))
def line(tb):
    return f"mean CAGR {tb['cagr'].mean():.3f} (min {tb['cagr'].min():.2f} max {tb['cagr'].max():.2f} sd {tb['cagr'].std():.3f}) | mean maxDD {tb['mdd'].mean():.3f} (worst {tb['mdd'].max():.2f}) | mean Sharpe {tb['sh'].mean():.3f} | trades {tb['tr'].mean():.0f}"
def show(tb, cent):
    print(f"\n[{tb['name']}]  {line(tb)}")
    for c, r in zip(cent, tb["r"]):
        g = r["gross"]; print(f"   n={c}: CAGR {r['cagr']:6.2f}  maxDD {r['mdd']:5.2f}  Sharpe {r['sharpe']:.3f}  trades {r['trades']:4d}  final x{r['final']/B0:.3f}  | leverage (notional/equity): mean {g.mean():.2f} max {g.max():.2f} time>5x {np.mean(g>5)*100:.1f}%")
def meanDD(sets, s, **kw): return float(np.mean([S.account(L, bal0=B0, s=s, **kw)["mdd"] for L in sets]))
def solve(sets, target, verbose=False, **kw):
    """I12: 0.01 grid from 0.50, first upward crossing of the target, then bisection."""
    prev = meanDD(sets, 0.50, **kw); lo = 0.50; grid = [(0.50, prev)]; k = 51
    while k <= 400:
        s = k/100; d = meanDD(sets, s, **kw); grid.append((s, d))
        if prev < target <= d: break
        prev, lo = d, s; k += 1
    a, b = lo, k/100
    for _ in range(30):
        m = (a+b)/2
        if meanDD(sets, m, **kw) < target: a = m
        else: b = m
    return b, grid
def split(tb):
    """I6: CAGR of 2015-20 and of 2021-26 on the one continuous curve (mark to market at the last bar of 2020)."""
    y1 = (tt[I20-1]-tt[0]).days/365.25; y2 = (tt[-1]-tt[I20-1]).days/365.25
    a = np.array([((r["eq"][I20-1]/B0)**(1/y1)-1)*100 for r in tb["r"]]); b = np.array([((r["final"]/r["eq"][I20-1])**(1/y2)-1)*100 for r in tb["r"]])
    return a, b
def restart(sets, s, **kw):
    out = []
    for i0, i1 in ((S.W, S.W+I20), (S.W+I20, S.N)):
        rs = [S.account(L, bal0=B0, s=s, i0=i0, i1=i1, **kw) for L in sets]
        out.append((np.array([r["cagr"] for r in rs]), np.array([r["mdd"] for r in rs])))
    return out
if __name__ == "__main__":
    bsets = [S.E1(n) for n in S.BASE]; cands = {"E3": [S.E3(n) for n in S.CENT], "E5": [S.E5(n) for n in S.CENT]}
    print("years", round(S.YRS, 3), "bars", S.N-S.W, tt[0], tt[-1], "| 2021 starts at", tt[I20])
    base = table("BASELINE nine singles s=1", bsets); show(base, S.BASE); bs = split(base); bre = restart(bsets, 1.0)
    base7 = table("BASELINE + swap 1.6%", bsets, carry=0.016); print("\n[BASELINE + swap 1.6%] ", line(base7))
    print(f"   baseline split: 2015-20 mean {bs[0].mean():.3f}  2021-26 mean {bs[1].mean():.3f} | restarts: {bre[0][0].mean():.3f} (DD {bre[0][1].mean():.2f}) / {bre[1][0].mean():.3f} (DD {bre[1][1].mean():.2f})")
    res = dict(base=dict(cagr=base["cagr"].tolist(), mdd=base["mdd"].tolist(), sharpe=base["sh"].tolist(), trades=base["tr"].tolist()))
    for nm, sets in cands.items():
        c1 = table(f"{nm} s=1", sets); show(c1, S.CENT)
        s, grid = solve(sets, base["mdd"].mean()); cs = table(f"{nm} s*={s:.4f}", sets, s=s); show(cs, S.CENT)
        near = [g for g in grid if abs(g[1]-base["mdd"].mean()) <= 0.3]; print(f"   s*={s:.5f}: mean DD {cs['mdd'].mean():.4f} vs baseline {base['mdd'].mean():.4f}; DD(s) grid tail: " + " ".join(f"{a:.2f}:{d:.2f}" for a, d in grid[-6:]))
        lo, _ = solve(sets, base["mdd"].mean()-0.3); hi, _ = solve(sets, base["mdd"].mean()+0.3)
        print(f"   band ends: s={lo:.4f} -> CAGR {table('', sets, s=lo)['cagr'].mean():.3f}; s={hi:.4f} -> CAGR {table('', sets, s=hi)['cagr'].mean():.3f}")
        d1 = cs["cagr"].mean()-base["cagr"].mean(); r2 = cs["cagr"].std()/base["cagr"].std(); r2b = c1["cagr"].std()/base["cagr"].std()
        print(f"   C1 margin at the same DD line: {d1:+.3f} pt (need >= +1.0) -> {'PASS' if d1 >= 1.0 else 'FAIL'}   [s=1 margin {c1['cagr'].mean()-base['cagr'].mean():+.3f}]")
        print(f"   C2 std ratio at s*: {r2:.3f} (need <= 0.60) -> {'PASS' if r2 <= 0.6 else 'FAIL'}   [s=1: {r2b:.3f}]")
        ok3 = cs["cagr"].min() >= base["cagr"].min() and cs["mdd"].max() <= base["mdd"].max()+1
        print(f"   C3 min CAGR {cs['cagr'].min():.3f} vs {base['cagr'].min():.3f}; worst DD {cs['mdd'].max():.3f} vs {base['mdd'].max():.3f}+1 -> {'PASS' if ok3 else 'FAIL'}")
        sp = split(cs); re_ = restart(sets, s); d4 = (sp[0].mean()-bs[0].mean(), sp[1].mean()-bs[1].mean())
        print(f"   C4 split curve: 2015-20 {sp[0].mean():.3f} vs {bs[0].mean():.3f} ({d4[0]:+.3f}); 2021-26 {sp[1].mean():.3f} vs {bs[1].mean():.3f} ({d4[1]:+.3f}); need both >= -0.5 -> {'PASS' if min(d4) >= -0.5 else 'FAIL'}")
        print(f"      restarts: {re_[0][0].mean():.3f} vs {bre[0][0].mean():.3f} ({re_[0][0].mean()-bre[0][0].mean():+.3f}, DD {re_[0][1].mean():.2f} vs {bre[0][1].mean():.2f}); {re_[1][0].mean():.3f} vs {bre[1][0].mean():.3f} ({re_[1][0].mean()-bre[1][0].mean():+.3f}, DD {re_[1][1].mean():.2f} vs {bre[1][1].mean():.2f})")
        s7, _ = solve(sets, base7["mdd"].mean(), carry=0.016); c7 = table("", sets, s=s7, carry=0.016); c7b = table("", sets, s=s, carry=0.016)
        print(f"   C7 swap 1.6%: s={s7:.4f} (DD {c7['mdd'].mean():.3f} vs {base7['mdd'].mean():.3f}): CAGR {c7['cagr'].mean():.3f} vs {base7['cagr'].mean():.3f} = {c7['cagr'].mean()-base7['cagr'].mean():+.3f} (need >= +1.0) -> {'PASS' if c7['cagr'].mean()-base7['cagr'].mean() >= 1.0 else 'FAIL'}  [at C1's s: {c7b['cagr'].mean()-base7['cagr'].mean():+.3f}, DD {c7b['mdd'].mean():.3f}]", flush=True)
        res[nm] = dict(s=s, s7=s7, c1=c1["cagr"].tolist(), d1=c1["mdd"].tolist(), sh1=c1["sh"].tolist(), tr=c1["tr"].tolist(), cs=cs["cagr"].tolist(), ds=cs["mdd"].tolist(), shs=cs["sh"].tolist())
    json.dump(res, open(f"{S.OUT}/blend_main.json", "w"))
    print("\nsec", round(time.time()-t0, 1))
