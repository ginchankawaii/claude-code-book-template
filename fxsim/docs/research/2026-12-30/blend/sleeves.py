"""Multi-sleeve closed-bar replay for the preregistered length-blend study (E3, E5).
  oracle()    direct bar-by-bar K-sleeve loop, one shared balance; K=1 must equal rp.replay bit for bit.
  trades()    one pass per length: the size-independent trade list (valid only without lot rounding).
  account()   re-sizes K trade lists on one shared balance (fast path); must equal oracle() without rounding.
Run from fxsim/ (about 2 min each):
  PYTHONPATH=docs/product/ai_value/design:. python docs/research/2026-12-30/blend/main.py
  the same with c5.py; then c6.py base,E3,E5 (it reads the s that main.py wrote to $BLEND_OUT, default the temp folder)."""
import math, os, tempfile, numpy as np, pandas as pd
import rp
from scripts import research_harness as H
from scripts import monitor_envelope as M

OUT = os.environ.get("BLEND_OUT", tempfile.gettempdir())
A = M._arrays()
CL, HI, LO, OP, ATR, T, SEC = (A[k] for k in ("cl", "hi", "lo", "op", "atr", "t", "sec"))
N = len(CL); W = H.WARMUP
YRS = (pd.Timestamp(T[-1]) - pd.Timestamp(T[W])).days / 365.25
HS0 = 0.8 * 0.01 / 2
RISK, CAP, FLOOR, STOP = 0.024, 5.0, 1.0, 1.5
HOURS = np.concatenate([[1.0], np.diff(SEC) / 3600.0])         # calendar hours since the previous bar
_sma = {}
def sma(n):
    if n not in _sma: _sma[n] = H.sma(n, A["src"])
    return _sma[n]
def ramp(price, ma, atr):
    if math.isnan(ma) or not atr > 0: return CAP
    return FLOOR + (CAP - FLOOR) * min(max((price - ma) / (STOP * atr), 0.0), 1.0)
def looks(phase): return [(phase + m) / 60.0 for m in range(0, 60, 10)]

def stats(eq, final, bal0, yrs=YRS):
    pk = np.maximum.accumulate(eq); mdd = float(np.max((pk - eq) / pk) * 100)
    r = np.diff(eq) / eq[:-1]
    sh = float(r.mean() / r.std(ddof=1) * math.sqrt(252 * 24)) if r.std() > 0 else 0.0
    return dict(cagr=((final / bal0) ** (1 / yrs) - 1) * 100, mdd=mdd, sharpe=sh)

def oracle(lengths, phase=5, bal0=1_000_000.0, lot=1, s=1.0, hs=HS0, carry=0.0, keep=False, risk=RISK, i0=None, i1=None):
    """K sleeves, one account. Entry size = min(int(s*risk*bal/K/sd), int(s*lev*bal/K/p)) // lot * lot."""
    K = len(lengths); ma = [sma(n) for n in lengths]; i0 = W if i0 is None else i0; i1 = N if i1 is None else i1
    bal = float(bal0); u = [0]*K; ent = [0.0]*K; stp = [0.0]*K; gate = [-1e18]*K; sbar = [-1]*K
    trades = 0; nent = 0; eq = np.empty(i1 - i0); lk = looks(phase) + [1.0]; log = []; cur = [None]*K
    want = []; pend = [None]*K; gross = np.zeros(i1 - i0)
    cy = carry / (365.0 * 24.0)
    def close(j, fill, when, why):
        nonlocal bal, trades
        pnl = u[j] * (fill - ent[j]); bal += pnl; u[j] = 0; trades += 1; gate[j] = when
        if keep: cur[j].update(exit_sec=when, pnl=pnl, why=why, exit=fill); log.append(cur[j]); cur[j] = None
    for k, i in enumerate(range(i0, i1)):
        o, h, l, c = OP[i], HI[i], LO[i], CL[i]
        av = ATR[i-1] if not math.isnan(ATR[i-1]) else 0.1
        for j in range(K):
            if u[j] and o <= stp[j]: close(j, o - hs, int(SEC[i]), "stop"); sbar[j] = i
        fp = 0.0
        for f in lk:
            if any(u):
                pmin = min(M._path(o, l, h, c, g) for g in [fp, f] + [v for v in (1/3, 2/3) if fp < v < f])
                for j in range(K):
                    if u[j] and pmin <= stp[j]: close(j, stp[j] - hs, int(SEC[i]) + int(f*3600), "stop"); sbar[j] = i
            fp = f
            if f == 1.0: continue
            p = M._path(o, l, h, c, f); now = int(SEC[i]) + int(f*3600)
            for j in range(K):                                            # trend exits
                if u[j] and not math.isnan(ma[j][i-1]) and now - gate[j] >= 900 and not CL[i-1] > ma[j][i-1]:
                    close(j, p - hs, now, "trend")
            for j in range(K):                                            # entries
                m = ma[j][i-1]
                if u[j] or math.isnan(m) or now - gate[j] < 900 or sbar[j] == i or not CL[i-1] > m: continue
                sd = max(av * STOP, 0.05); lv = ramp(CL[i-1], m, av)
                x = min(int(s * risk * bal / K / sd), int(s * lv * bal / K / p)) if s != 1.0 or K != 1 else min(int(bal * risk / sd), int(lv * bal / p))
                raw = x; x = (x // lot) * lot
                if x > 0:
                    if keep: cur[j] = dict(n=lengths[j], entry_sec=now, i=i, lev=lv, bal=bal, units=x, raw=raw, px=p, late=pend[j] is not None)
                    u[j] = x; ent[j] = p + hs; stp[j] = p + hs - sd; gate[j] = now; nent += 1
        U = 0
        for j in range(K): U += u[j]
        if cy and U: bal += U * c * cy * HOURS[i]
        e = bal
        for j in range(K):
            if u[j]: e += u[j] * (c - ent[j])
        eq[k] = e; gross[k] = U * c / e
    for j in range(K):
        if u[j]: close(j, CL[i1-1] - hs, int(SEC[i1-1]) + 3600, "end")
    out = dict(final=bal, trades=trades, entries=nent, eq=eq, log=log, gross=gross)
    y = YRS if (i0 == W and i1 == N) else (pd.Timestamp(T[i1-1]) - pd.Timestamp(T[i0])).days / 365.25
    out.update(stats(eq, bal, bal0, y)); out["years"] = y
    return out

_tl = {}
def trades(n, phase=5, hs=HS0, i0=None, i1=None):
    """Trade list of one length, independent of the size. Rows: entry bar, entry order key, px, sd, lev,
    exit bar, exit order key, fill. Order key = 3*look index + {0 stop, 1 trend exit, 2 entry}; gap stop at the open = -1."""
    i0 = W if i0 is None else i0; i1 = N if i1 is None else i1
    key = (n, phase, hs, i0, i1)
    if key in _tl: return _tl[key]
    ma = sma(n); lk = looks(phase) + [1.0]; rows = []; held = False; gate = -1e18; sbar = -1; cur = None; stp = 0.0
    for i in range(i0, i1):
        m = ma[i-1]
        if not held and (math.isnan(m) or not CL[i-1] > m): continue
        o, h, l, c = OP[i], HI[i], LO[i], CL[i]; av = ATR[i-1] if not math.isnan(ATR[i-1]) else 0.1; up = CL[i-1] > m
        if held and o <= stp: rows.append(cur + (i, -1, o - hs)); held = False; gate = int(SEC[i]); sbar = i
        fp = 0.0
        for q, f in enumerate(lk):
            if held and min(M._path(o, l, h, c, g) for g in [fp, f] + [v for v in (1/3, 2/3) if fp < v < f]) <= stp:
                rows.append(cur + (i, 3*q, stp - hs)); held = False; gate = int(SEC[i]) + int(f*3600); sbar = i
            fp = f
            if f == 1.0: continue
            now = int(SEC[i]) + int(f*3600)
            if now - gate < 900: continue
            if held and not up: rows.append(cur + (i, 3*q+1, M._path(o, l, h, c, f) - hs)); held = False; gate = now
            elif not held and up and sbar != i:
                p = M._path(o, l, h, c, f); sd = max(av * STOP, 0.05); lv = ramp(CL[i-1], m, av)
                cur = (i, 3*q+2, p, sd, lv); stp = p + hs - sd; held = True; gate = now
    if held: rows.append(cur + (i1-1, 999, CL[i1-1] - hs))
    _tl[key] = rows
    return rows

def account(lengths, phase=5, bal0=1_000_000.0, s=1.0, hs=HS0, carry=0.0, risk=RISK, i0=None, i1=None, full=False):
    """Fast path: re-size the K trade lists on one shared balance (lot = 1 unit)."""
    K = len(lengths); i0 = W if i0 is None else i0; i1 = N if i1 is None else i1; n = i1 - i0
    ev = []
    for j, L in enumerate(lengths):
        for r in trades(L, phase, hs, i0, i1):
            ev.append((r[0], r[1], j, 1, r)); ev.append((r[5], r[6], j, 0, r))
    ev.sort(key=lambda e: e[:3])
    bal = float(bal0); cy = carry / (365.0 * 24.0)
    SW = np.concatenate([[0.0], np.cumsum(CL[i0:i1] * HOURS[i0:i1])]) * cy if cy else None      # SW[b] = accrual of bars < b
    U = 0; last = 0; size = [0]*K; dBal = np.zeros(n + 1); lin = np.zeros(n + 1); cst = np.zeros(n + 1)
    for (i, _, j, op_, r) in ev:
        b = i - i0
        if cy:                                                      # swap of the bars closed before bar i
            if U: bal += U * (SW[b] - SW[last])
            last = b
        if op_:
            p, sd, lv = r[2], r[3], r[4]
            x = min(int(s * risk * bal / K / sd), int(s * lv * bal / K / p)) if s != 1.0 or K != 1 else min(int(bal * risk / sd), int(lv * bal / p))
            assert x > 0, "a zero size breaks the fast path"
            size[j] = x; U += x; lin[b] += x; cst[b] += x * (p + hs)
        else:
            x = size[j]
            if r[6] == 999: fin = x * (r[7] - (r[2] + hs)); lastbar = True
            pnl = x * (r[7] - (r[2] + hs)); U -= x; size[j] = 0
            if r[6] == 999:                                         # forced close after the last mark
                if cy: bal += x * CL[i] * cy * HOURS[i]             # the last bar's swap is booked before the close
                bal += pnl; continue
            bal += pnl; dBal[b] += pnl; lin[b] -= x; cst[b] -= x * (r[2] + hs)
    lin = np.cumsum(lin)[:n]; cst = np.cumsum(cst)[:n]
    real = bal0 + np.cumsum(dBal)[:n]
    if cy: real = real + np.cumsum(lin * CL[i0:i1] * HOURS[i0:i1]) * cy
    eq = real + lin * CL[i0:i1] - cst
    y = YRS if (i0 == W and i1 == N) else (pd.Timestamp(T[i1-1]) - pd.Timestamp(T[i0])).days / 365.25
    out = dict(final=bal, eq=eq, trades=len(ev)//2, years=y); out.update(stats(eq, bal, bal0, y))
    if full: out["gross"] = lin * CL[i0:i1] / eq
    return out

BASE = list(range(2000, 2801, 100))
CENT = list(range(2200, 2601, 50))
def E1(n): return [n]
def E3(n): return [n-400, n, n+400]
def E5(n): return [n-400, n-200, n, n+200, n+400]
