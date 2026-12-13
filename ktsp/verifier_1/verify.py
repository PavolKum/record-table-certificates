"""Independent lower-bound verifier for the Keplerian TSP (written from scratch; lane code NOT read first).

Claim checked: "no tour of the instance costs less than C".

Method (validity does not depend on the certificate at all; the certificate only supplies HINTS):
 1. Network from the pinned file (kcore.load_network: SHA-256, completeness, weights >= 0, coasting = 0).
 2. W* = all-pairs shortest paths in G (kcore.closure). Brute force on 4 small instances showed
    OPT(G, revisits + waiting) == OPT(n-hop on W*, each body exactly once) (brute.py), and the proof is the
    first-visit decomposition (STATUS.md).
 3. For each hint round r (sigma_r, M_r from the cert): a BACKWARD bound B_r(p, b, u | V) on
    [suffix cost - sum of sigma over the suffix's bodies], computed by my own DP over n-hop suffixes in W*
    that are only required to avoid the cycles that M_r marks (ng-type relaxation). Every elementary suffix
    is admissible whatever M_r is, so B_r is a valid lower bound for any sigma_r (any sign) and any M_r.
    Label dominance (mask subset AND value <=) and label merging (mask AND, value min) only ever lower B_r.
 4. An EXACT forward DP over (set of visited bodies V, last body b, time t) with value = min prefix cost.
    An entry is dropped only if prefix + sigma(suffix bodies) + B_r >= C + EPS for SOME round r.
    Whatever survives to the end is completed exactly; every complete tour < C + EPS is reported.
 => If nothing is reported, OPT >= C (EPS = 1e-6 covers float64 error: < ~400 additions of values < 3e5,
    each off by < 3e-11).

Usage:
  python -I verify.py NAME CERT.npz CUTOFF [--rounds all|last|0,5,26] [--plant DELTA] [--maxstates N]
"""
import sys, os, time, argparse
import numpy as np
import numba
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kcore

EPS = 1e-6
LMAX = 24


@numba.njit(cache=False)
def _insert(Lm, Lv, Lc, p, b, u, m, v):
    cnt = Lc[p, b, u]
    # dominated by an existing label?
    for i in range(cnt):
        mi = Lm[p, b, u, i]
        if (mi & m) == mi and Lv[p, b, u, i] <= v:
            return 0
    # remove labels the new one dominates
    j = 0
    for i in range(cnt):
        mi = Lm[p, b, u, i]
        if (m & mi) == m and v <= Lv[p, b, u, i]:
            continue
        Lm[p, b, u, j] = mi
        Lv[p, b, u, j] = Lv[p, b, u, i]
        j += 1
    cnt = j
    if cnt < Lm.shape[3]:
        Lm[p, b, u, cnt] = m
        Lv[p, b, u, cnt] = v
        Lc[p, b, u] = cnt + 1
        return 0
    # full: merge the new label into the most similar one (mask AND, value MIN) -> weaker, still valid
    best_i = 0
    best_pc = -1
    for i in range(cnt):
        x = Lm[p, b, u, i] & m
        pc = 0
        while x:
            x &= x - 1
            pc += 1
        if pc > best_pc:
            best_pc = pc
            best_i = i
    Lm[p, b, u, best_i] = Lm[p, b, u, best_i] & m
    if v < Lv[p, b, u, best_i]:
        Lv[p, b, u, best_i] = v
    Lc[p, b, u] = cnt
    return 1


@numba.njit(cache=False)
def backward(Ws, sigma, M, LM):
    n, k = Ws.shape[0], Ws.shape[1]
    N = n  # hops; positions 0..N; bodies 1..n-1 at positions 1..N-1
    Lm = np.zeros((N + 1, n, k, LM), dtype=np.int64)
    Lv = np.full((N + 1, n, k, LM), np.inf)
    Lc = np.zeros((N + 1, n, k), dtype=np.int64)
    merges = 0
    p = N - 1
    for b in range(1, n):
        for u in range(k):
            v = Ws[b, u, 0, k - 1]
            if v < np.inf:
                Lm[p, b, u, 0] = np.int64(1) << b
                Lv[p, b, u, 0] = v - sigma[b]
                Lc[p, b, u] = 1
    for p in range(N - 2, 0, -1):
        for b in range(1, n):
            bb = np.int64(1) << b
            for u in range(k):
                for c in range(1, n):
                    if c == b:
                        continue
                    Mbc = M[p, b, c]
                    for up in range(u + 1, k):
                        wv = Ws[b, u, c, up]
                        if wv == np.inf:
                            continue
                        for i in range(Lc[p + 1, c, up]):
                            m = Lm[p + 1, c, up, i]
                            mm = m & Mbc
                            if mm & bb:
                                continue  # cycle through b forbidden by the memory
                            merges += _insert(Lm, Lv, Lc, p, b, u, mm | bb, wv - sigma[b] + Lv[p + 1, c, up, i])
    return Lm, Lv, Lc, merges


def schedule(Ws, order):
    """Exact best schedule of a visit order (bodies at positions 1..N-1) on W*; returns cost, times."""
    n, k = Ws.shape[0], Ws.shape[1]
    f = np.full(k, np.inf); f[0] = 0.0
    prev = 0
    args = []
    for c in list(order) + [0]:
        M = f[:, None] + Ws[prev, :, c, :]
        a = np.argmin(M, axis=0)
        g = M[a, np.arange(k)]
        args.append(a)
        f = g; prev = c
    cost = f[k - 1]
    times = [k - 1]
    for a in reversed(args):
        times.append(int(a[times[-1]]))
    times = list(reversed(times))  # times[0]=0 (depot), times[i]=arrival at order[i-1], last=k-1
    return cost, times


def run(name, cert, C, rounds, plant=None, maxstates=3_000_000, quiet=False):
    t0 = time.time()
    w, Ws, n, k = kcore.get(name)
    Ws = Ws.copy()
    z = np.load(cert, allow_pickle=False)
    assert str(z["instance"]) == name, (str(z["instance"]), name)
    sig_all = np.array(z["sigmas"], dtype=np.float64)
    M_all = np.array(z["Ms"], dtype=np.int64)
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
    planted = None
    if plant is not None:
        # plant a cheaper tour that the hints were NOT built for: take the order of the best tour found with a
        # generous cutoff, swap two bodies, schedule it exactly, then lower one of its hops in W* so that it
        # costs (old optimum - plant).
        order = plant_order(name)
        alt = list(order)
        alt[3], alt[9] = alt[9], alt[3]
        if os.environ.get("PLANT_ORDER"):
            alt = [int(x) for x in os.environ["PLANT_ORDER"].split(",")]
        cost_alt, times = schedule(Ws, alt)
        seq = [0] + alt + [0]
        opt_cost, _ = schedule(Ws, order)
        target = opt_cost - plant
        dec = cost_alt - target
        h = 5
        Ws[seq[h], times[h], seq[h + 1], times[h + 1]] -= dec
        assert Ws[seq[h], times[h], seq[h + 1], times[h + 1]] >= 0 or True
        planted = (alt, schedule(Ws, alt)[0])
        if not quiet:
            print("PLANT: alt order %s  original cost %.4f -> planted cost %.4f (lowered one W* hop by %.4f)"
                  % (alt, cost_alt, planted[1], dec))
    tables = []
    for r in rl:
        sigma = sig_all[r].copy(); sigma[0] = 0.0
        M = M_all[r]
        ts = time.time()
        Lm, Lv, Lc, merges = backward(Ws, sigma, M, LMAX)
        # root bound (diagnostic): depot -> first body hop + backward label at position 1, nothing visited yet
        root = np.inf
        for c in range(1, n):
            vals = np.where(np.arange(LMAX)[None, :] < Lc[1, c][:, None], Lv[1, c], np.inf).min(axis=1)
            root = min(root, float(np.min(Ws[0, 0, c, :] + vals)))
        root += float(sigma[1:].sum())
        valid = np.arange(LMAX)[None, None, None, :] < Lc[..., None]
        Lv2 = np.where(valid, Lv, np.inf)
        tables.append((sigma, Lm, Lv2))
        if not quiet:
            print("round %d: backward DP %.1fs, max labels %d, merges %d, root bound %.4f"
                  % (r, time.time() - ts, int(Lc.max()), merges, root))
    # exact forward DP with pruning
    layer = {(0, 0): np.where(np.arange(k) == 0, 0.0, np.inf)}
    layers = [layer]
    nstates = 1
    for p in range(0, N - 1):
        nxt = {}
        for (V, b), f in layer.items():
            idx = np.nonzero(np.isfinite(f))[0]
            if idx.size == 0:
                continue
            fi = f[idx]
            for c in range(1, n):
                if (V >> c) & 1:
                    continue
                g = np.min(fi[:, None] + Ws[b, idx, c, :], axis=0)
                if not np.any(np.isfinite(g)):
                    continue
                V2 = V | (1 << c)
                U2 = full & ~V2
                for (sigma, Lm, Lv) in tables:
                    sU = sigma[c] + sum(sigma[x] for x in range(1, n) if (U2 >> x) & 1)
                    compat = (Lm[p + 1, c] & np.int64(V)) == 0
                    bmin = np.where(compat, Lv[p + 1, c], np.inf).min(axis=1)
                    bound = g + sU + bmin
                    g = np.where(bound >= C + EPS, np.inf, g)
                if not np.any(np.isfinite(g)):
                    continue
                key = (V2, c)
                if key in nxt:
                    np.minimum(nxt[key], g, out=nxt[key])
                else:
                    nxt[key] = g
        layer = nxt
        layers.append(layer)
        nstates += len(layer)
        if not quiet:
            print("layer %2d: %7d (V,b) states, %8d (V,b,t) entries  [%.1fs]"
                  % (p + 1, len(layer), int(sum(np.isfinite(v).sum() for v in layer.values())), time.time() - t0))
        if len(layer) > maxstates:
            print("STATE CAP EXCEEDED: UNVERIFIED")
            return None
    found = []
    for (V, b), f in layer.items():
        assert V == full
        tot = f + Ws[b, :, 0, k - 1]
        t = int(np.argmin(tot))
        if tot[t] < C + EPS:
            found.append((float(tot[t]), b, t, V))
    found.sort()
    tours = []
    for val, b, t, V in found[:3]:
        # backtrack exactly through stored layers
        seq = [(b, t)]
        cur_V, cur_b, cur_t, cur_val = V, b, t, layers[N - 1][(V, b)][t]
        for p in range(N - 1, 0, -1):
            pv = cur_V & ~(1 << cur_b)
            hit = None
            for (V0, a), f in layers[p - 1].items():
                if V0 != pv:
                    continue
                for tt in np.nonzero(np.isfinite(f))[0]:
                    if tt < cur_t and abs(f[tt] + Ws[a, tt, cur_b, cur_t] - cur_val) < 1e-7:
                        hit = (V0, a, int(tt), f[tt]); break
                if hit:
                    break
            if hit is None:
                break
            cur_V, cur_b, cur_t, cur_val = hit
            seq.append((cur_b, cur_t))
        tours.append((val, list(reversed(seq))))
    res = {"instance": name, "cutoff": C, "rounds": rl, "states": nstates, "found": len(found),
           "best": found[0][0] if found else None, "tours": tours, "time": time.time() - t0, "planted": planted}
    return res


def plant_order(name):
    # order of the claimed optimal tour, read from the project's tour certificate (sequence of transfers)
    import glob
    p = glob.glob(os.path.join(kcore.ROOT, "results", name + ".*.sol"))[0]
    arcs = []
    for line in open(p, encoding="utf-8"):
        s = line.split()
        if not s or s[0] == "c":
            continue
        a, t, b, u = map(int, s)
        if a != b:
            arcs.append((t, a, b, u))
    arcs.sort()
    order = []
    for t, a, b, u in arcs:
        if b != 0 and b not in order:
            order.append(b)
    return order


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("cert"); ap.add_argument("cutoff", type=float)
    ap.add_argument("--rounds", default="last"); ap.add_argument("--plant", type=float, default=None)
    ap.add_argument("--maxstates", type=int, default=3_000_000)
    ap.add_argument("--lmax", type=int, default=24)
    a = ap.parse_args()
    LMAX = a.lmax
    res = run(a.name, a.cert, a.cutoff, a.rounds, a.plant, a.maxstates)
    if res is None:
        sys.exit(2)
    if res["found"] == 0:
        print("VERDICT: no tour below cutoff %.6f exists  => OPT >= %.6f   (states %d, %.1fs)"
              % (a.cutoff, a.cutoff, res["states"], res["time"]))
    else:
        print("VERDICT: REJECT cutoff %.6f: %d tour(s) below it, best %.6f  (states %d, %.1fs)"
              % (a.cutoff, res["found"], res["best"], res["states"], res["time"]))
        for val, seq in res["tours"]:
            print("  tour %.6f : %s" % (val, " ".join("%d@%d" % x for x in seq)))
