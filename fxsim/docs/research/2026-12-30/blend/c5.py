"""C5: the daily port (P-wide), lengths n/24 days, K sleeves on one shared balance, 1995-01..2014-12, s=1."""
import math, time, numpy as np, pandas as pd
from scripts import research_daily_port as DP
import sleeves as S
t0 = time.time(); V = DP.variants()["P-wide"]; a0 = DP.prepare(DP.FLOAT_START); close = pd.Series(a0["c"])
i0, i1 = DP.idx(a0, "1995-01-01"), DP.idx(a0, "2015-01-01")
D = lambda n: int(math.floor(n/24 + 0.5))
_m = {}
def ma(d):
    if d not in _m: _m[d] = close.rolling(d).mean().to_numpy(float)
    return _m[d]
def port(a, days, i0, i1, *, risk=0.04, swap=True, spread=0.8, s=1.0, bal0=500_000.0, ann=252.0, shift=0.0):
    """DP.sim's long path (P-wide, gap rule on) for K sleeves of one balance."""
    K = len(days); o, l, c, co, at, dd = a["o"], a["l"], a["c"], a["co"], a["atr"], a["days"]; hs = spread*DP.PIP/2.0
    cL = (a["diff"] + shift - 0.005) if swap else np.zeros(a["n"]); m = [ma(d) for d in days]
    lev = [np.where(np.isnan(x) | ~(at > 0), 5.0, 1.0 + 4.0*np.clip((c - x)/(V["kramp"]*at), 0.0, 1.0)) for x in m]
    bal = float(bal0); u = [0]*K; e = [0.0]*K; st = [0.0]*K; tr = 0; eq = np.empty(i1-i0); lv = np.empty(i1-i0)
    for k, i in enumerate(range(i0, i1)):
        p = c[i]; av = at[i] if not math.isnan(at[i]) else DP.PIP*10
        for j in range(K):
            if u[j]:
                if co[i]:
                    if p <= st[j]: bal += u[j]*(p - hs - e[j]); u[j] = 0; tr += 1
                elif l[i] <= st[j]: bal += u[j]*((o[i] if o[i] <= st[j] else st[j]) - hs - e[j]); u[j] = 0; tr += 1
        up = [bool(p > x[i]) for x in m]; was = [bool(x) for x in u]
        for j in range(K):
            if was[j] and not up[j]: bal += u[j]*(p - hs - e[j]); u[j] = 0; tr += 1
        for j in range(K):
            if not was[j] and up[j]:
                sd = max(av*V["kstop"], DP.PIP*5); L = float(lev[j][i])
                x = min(int(s*bal*risk/K/sd), int(s*L*bal/K/p)) if (K != 1 or s != 1.0) else min(int(bal*risk/sd), int(L*bal/p))
                if x > 0: u[j], e[j], st[j] = x, p + hs, p + hs - sd
        U = sum(u)
        if U and cL[i] and i < i1-1: bal += U*p*cL[i]*dd[i]/365.0
        eq[k] = bal + sum(u[j]*(p - e[j]) for j in range(K) if u[j]); lv[k] = U*p/eq[k]
    for j in range(K):
        if u[j]: bal += u[j]*(c[i1-1] - hs - e[j]); tr += 1
    t = a["t"]; r = DP.stats(eq, t[i0], t[i1-1], bal, tr, bal0, 0, None, t.iloc[i0:i1], ann); r["lev"] = lv
    return r
# reproduce the record with the untouched script, then K=1 vs DP.sim
ref = DP.sim(a0, "L", V, i0, i1); print(f"record (DP.sim L P-wide SMA100, risk 0.04, swap on): {ref['cagr']:.2f}/{ref['mdd']:.1f}/{ref['sharpe']:.3f} trades {ref['trades']} (on record 4.05/51.5/0.340)")
ok = True
for d, rk, sw in ((100, .04, True), (100, .024, True), (83, .04, True), (117, .024, False), (92, .04, False)):
    b = dict(a0); b["sma"] = ma(d); r = DP.sim(b, "L", V, i0, i1, risk=rk, swap=sw); q = port(a0, [d], i0, i1, risk=rk, swap=sw)
    same = abs(r["final"]-q["final"]) < 1e-6 and r["trades"] == q["trades"] and np.array_equal(r["eq"], q["eq"]); ok &= same
    print(f"  K=1 port d={d} risk {rk} swap {sw}: DP.sim {r['final']:.4f} mine {q['final']:.4f} trades {r['trades']}/{q['trades']} eq identical {np.array_equal(r['eq'], q['eq'])} -> {'OK' if same else 'MISMATCH'}")
print("PORT K=1 ALL OK" if ok else "PORT MISMATCH")
print("days: baseline", [D(n) for n in S.BASE], "| E3", [[D(n) for n in S.E3(c)] for c in S.CENT], "| E5", [[D(n) for n in S.E5(c)] for c in S.CENT])
if __name__ == "__main__":
    for rk in (0.04, 0.024):
        for sw in (True, False):
            tb = {"base": [port(a0, [D(n)], i0, i1, risk=rk, swap=sw) for n in S.BASE], "E3": [port(a0, [D(n) for n in S.E3(c)], i0, i1, risk=rk, swap=sw) for c in S.CENT], "E5": [port(a0, [D(n) for n in S.E5(c)], i0, i1, risk=rk, swap=sw) for c in S.CENT]}
            print(f"\n1995-01..2014-12, P-wide, risk {rk}, swap {'on' if sw else 'off'}")
            for k, rs in tb.items():
                f = lambda q: np.array([x[q] for x in rs]); v = ""
                if k != "base":
                    b = tb["base"]; ds = f("sharpe").mean()-np.mean([x["sharpe"] for x in b]); dm = f("mdd").mean()-np.mean([x["mdd"] for x in b])
                    v = f" | Sharpe {ds:+.4f} (need >= 0), DD {dm:+.2f} (need <= +3) -> {'PASS' if ds >= 0 and dm <= 3 else 'FAIL'}"
                print(f"  {k:5s} mean CAGR {f('cagr').mean():6.3f} (sd {f('cagr').std():.2f}, {f('cagr').min():.2f}..{f('cagr').max():.2f}) mean DD {f('mdd').mean():6.2f} (worst {f('mdd').max():.1f}) mean Sharpe {f('sharpe').mean():.4f} trades {f('trades').mean():.0f} lev max {max(x['lev'].max() for x in rs):.2f}{v}")
                print("        CAGR " + " ".join(f"{x:.2f}" for x in f("cagr")) + " | DD " + " ".join(f"{x:.1f}" for x in f("mdd")) + " | Sharpe " + " ".join(f"{x:.3f}" for x in f("sharpe")))
    print("sec", round(time.time()-t0, 1))
