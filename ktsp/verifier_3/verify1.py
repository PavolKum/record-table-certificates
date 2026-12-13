"""Port of ktsp-check-opus/verify.py to instances with k = n + 1 (here: asteroids_80_81, n = 80).

Claim checked: "no tour of the instance costs less than C".
Changes against verify.py, and only these:
 1. Hop costs come from k1core.W1[p, a, b] = W*[a, p, b, p+1] (every hop of an n-hop tour lasts exactly one step
    when k = n + 1; see k1core docstring), so the time index u is implicit (u = p).
 2. Body sets are 128-bit: two int64 words (bodies 1..62 in word 0 as bit b, bodies 63..125 in word 1 as bit b-63).
 3. Forward DP stores one value per (V, b) (time is fixed by the layer).
Everything else follows verify.py: backward ng-type DP per hint round (sigma any sign, memory masks M), label
dominance (subset AND value <=) and label merging (AND, MIN) that only lower the bound; exact forward DP over
(visited set, last body) that drops a state only when prefix + sigma(unvisited) + backward bound >= C + EPS.
If nothing survives: OPT >= C.  The certificate only supplies hints; validity does not depend on it.

Usage:
  python -I verify1.py NAME CERT.npz CUTOFF [--rounds last|all|0,3] [--maxstates N] [--lmax L]
"""
import sys, os, time, argparse
import numpy as np
import numba
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k1core

EPS = 1e-6


@numba.njit(cache=False)
def _insert(L0, L1, Lv, Lc, p, b, m0, m1, v):
    cnt = Lc[p, b]
    for i in range(cnt):
        a0 = L0[p, b, i]; a1 = L1[p, b, i]
        if (a0 & m0) == a0 and (a1 & m1) == a1 and Lv[p, b, i] <= v:
            return 0
    j = 0
    for i in range(cnt):
        a0 = L0[p, b, i]; a1 = L1[p, b, i]
        if (m0 & a0) == m0 and (m1 & a1) == m1 and v <= Lv[p, b, i]:
            continue
        L0[p, b, j] = a0; L1[p, b, j] = a1; Lv[p, b, j] = Lv[p, b, i]
        j += 1
    cnt = j
    if cnt < L0.shape[2]:
        L0[p, b, cnt] = m0; L1[p, b, cnt] = m1; Lv[p, b, cnt] = v
        Lc[p, b] = cnt + 1
        return 0
    best_i = 0
    best_pc = -1
    for i in range(cnt):
        pc = 0
        x = L0[p, b, i] & m0
        while x:
            x &= x - 1
            pc += 1
        x = L1[p, b, i] & m1
        while x:
            x &= x - 1
            pc += 1
        if pc > best_pc:
            best_pc = pc
            best_i = i
    L0[p, b, best_i] = L0[p, b, best_i] & m0
    L1[p, b, best_i] = L1[p, b, best_i] & m1
    if v < Lv[p, b, best_i]:
        Lv[p, b, best_i] = v
    Lc[p, b] = cnt
    return 1


@numba.njit(cache=False)
def backward(W1, sigma, M0, M1, LM):
    n = W1.shape[1]
    N = n
    L0 = np.zeros((N + 1, n, LM), dtype=np.int64)
    L1 = np.zeros((N + 1, n, LM), dtype=np.int64)
    Lv = np.full((N + 1, n, LM), np.inf)
    Lc = np.zeros((N + 1, n), dtype=np.int64)
    merges = 0
    p = N - 1
    for b in range(1, n):
        v = W1[N - 1, b, 0]
        if b < 63:
            L0[p, b, 0] = np.int64(1) << b
        else:
            L1[p, b, 0] = np.int64(1) << (b - 63)
        Lv[p, b, 0] = v - sigma[b]
        Lc[p, b] = 1
    for p in range(N - 2, 0, -1):
        for b in range(1, n):
            b0 = np.int64(0); b1 = np.int64(0)
            if b < 63:
                b0 = np.int64(1) << b
            else:
                b1 = np.int64(1) << (b - 63)
            for c in range(1, n):
                if c == b:
                    continue
                wv = W1[p, b, c]
                if wv == np.inf:
                    continue
                X0 = M0[p, b, c]; X1 = M1[p, b, c]
                for i in range(Lc[p + 1, c]):
                    mm0 = L0[p + 1, c, i] & X0
                    mm1 = L1[p + 1, c, i] & X1
                    if (mm0 & b0) != 0 or (mm1 & b1) != 0:
                        continue
                    merges += _insert(L0, L1, Lv, Lc, p, b, mm0 | b0, mm1 | b1, wv - sigma[b] + Lv[p + 1, c, i])
    return L0, L1, Lv, Lc, merges


def run(name, cert, C, rounds, maxstates=200_000, lmax=64, quiet=False, W1=None):
    t0 = time.time()
    if W1 is None:
        W1, n, k = k1core.get(name)
    n = W1.shape[1]
    z = np.load(cert, allow_pickle=False)
    assert str(z["instance"]) == name, (str(z["instance"]), name)
    sig_all = np.array(z["sigmas"], dtype=np.float64)
    M0_all = np.array(z["M0"], dtype=np.int64)
    M1_all = np.array(z["M1"], dtype=np.int64)
    R = sig_all.shape[0]
    if rounds == "all":
        rl = list(range(R))
    elif rounds == "last":
        rl = [R - 1]
    else:
        rl = [int(x) for x in rounds.split(",")]
    N = n
    full = 0
    for b in range(1, n):
        full |= 1 << b
    tables = []
    root_best = -np.inf
    for r in rl:
        sigma = sig_all[r].copy(); sigma[0] = 0.0
        ts = time.time()
        L0, L1, Lv, Lc, merges = backward(W1, sigma, M0_all[r], M1_all[r], lmax)
        root = np.inf
        for c in range(1, n):
            vals = Lv[1, c, :Lc[1, c]]
            if vals.size:
                root = min(root, float(W1[0, 0, c] + vals.min()))
        root += float(sigma[1:].sum())
        root_best = max(root_best, root)
        valid = np.arange(lmax)[None, None, :] < Lc[..., None]
        Lv2 = np.where(valid, Lv, np.inf)
        tables.append((sigma, L0, L1, Lv2))
        if not quiet:
            print("round %d: backward DP %.1fs, max labels %d, merges %d, root bound %.4f"
                  % (r, time.time() - ts, int(Lc.max()), merges, root))
    layer = {0: {0: 0.0}}  # layer[V][b] -> prefix cost  (V as python int)
    layers = [layer]
    nstates = 1
    for p in range(0, N - 1):
        nxt = {}
        cnt = 0
        for V, d in layer.items():
            for b, f in d.items():
                for c in range(1, n):
                    if (V >> c) & 1:
                        continue
                    g = f + W1[p, b, c]
                    V2 = V | (1 << c)
                    U2 = full & ~V2
                    v0 = np.int64(V & ((1 << 63) - 1)); v1 = np.int64(V >> 63)
                    dead = False
                    for (sigma, L0, L1, Lv) in tables:
                        sU = sigma[c] + sum(sigma[x] for x in range(1, n) if (U2 >> x) & 1)
                        compat = ((L0[p + 1, c] & v0) == 0) & ((L1[p + 1, c] & v1) == 0)
                        bmin = np.where(compat, Lv[p + 1, c], np.inf).min()
                        if g + sU + bmin >= C + EPS:
                            dead = True
                            break
                    if dead:
                        continue
                    dd = nxt.setdefault(V2, {})
                    if c not in dd or g < dd[c]:
                        if c not in dd:
                            cnt += 1
                        dd[c] = g
        layer = nxt
        layers.append(layer)
        nstates += cnt
        if not quiet:
            print("layer %2d: %7d (V,b) states  [%.1fs]" % (p + 1, cnt, time.time() - t0))
        if cnt > maxstates:
            print("STATE CAP EXCEEDED: UNVERIFIED")
            return None
        if cnt == 0:
            break
    found = []
    if len(layers) == N:
        for V, d in layers[N - 1].items():
            assert V == full
            for b, f in d.items():
                tot = f + W1[N - 1, b, 0]
                if tot < C + EPS:
                    found.append((float(tot), b, V))
    found.sort()
    return {"instance": name, "cutoff": C, "rounds": rl, "states": nstates, "found": len(found),
            "best": found[0][0] if found else None, "time": time.time() - t0, "root": root_best}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("cert"); ap.add_argument("cutoff", type=float)
    ap.add_argument("--rounds", default="last")
    ap.add_argument("--maxstates", type=int, default=200_000)
    ap.add_argument("--lmax", type=int, default=64)
    a = ap.parse_args()
    res = run(a.name, a.cert, a.cutoff, a.rounds, a.maxstates, a.lmax)
    if res is None:
        sys.exit(2)
    if res["found"] == 0:
        print("VERDICT: no tour below cutoff %.6f exists  => OPT >= %.6f   (states %d, %.1fs)"
              % (a.cutoff, a.cutoff, res["states"], res["time"]))
    else:
        print("VERDICT: REJECT cutoff %.6f: %d tour(s) below it, best %.6f  (states %d, %.1fs)"
              % (a.cutoff, res["found"], res["best"], res["states"], res["time"]))
        sys.exit(1)
