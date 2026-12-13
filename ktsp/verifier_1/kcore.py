"""Independent core for checking the ktsp-neon claim (written from scratch, no lane code read).

- load_network(name): parse the pinned official .ektsp file, check SHA-256 against fleet/ktsp/check/pins.json,
  check completeness (every transfer t<u present for every ordered pair of distinct bodies), weights >= 0,
  coasting arcs all 0. Returns w[a,t,b,u] (float64, inf where no arc; coasting not stored).
- closure(w): W*[a,t,b,u] = shortest-path cost in G from (a,t) to (b,u), coasting free. Plain DAG sweep per
  source, no shortcuts.
Caches go to the session scratchpad (passed in by env KCHECK_CACHE), never to the lane folders.
"""
import hashlib, io, json, os, sys
import numpy as np

ROOT = os.environ.get("KTSP_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NET = os.path.join(ROOT, "data", "networks")
PINS = os.path.join(ROOT, "check", "pins.json")
CACHE = os.environ.get("KCHECK_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def load_network(name, check_sha=True):
    path = os.path.join(NET, name + ".ektsp")
    if check_sha:
        pins = json.load(open(PINS, encoding="utf-8"))
        size, digest = pins[name]
        assert os.path.getsize(path) == size, "size mismatch"
        assert sha256(path) == digest, "sha256 mismatch"
    raw = open(path, "rb").read()
    # header: lines starting with 'c' or 'p'
    pos = 0
    n = k = m = None
    while True:
        end = raw.index(b"\n", pos)
        line = raw[pos:end].strip()
        if line[:1] == b"c":
            pos = end + 1
            continue
        if line[:1] == b"p":
            toks = line.split()
            n, k, m = int(toks[2]), int(toks[3]), int(toks[4])
            pos = end + 1
            continue
        break
    body = raw[pos:]
    import pyarrow.csv as pacsv, pyarrow as pa
    tab = pacsv.read_csv(io.BytesIO(body),
                         read_options=pacsv.ReadOptions(column_names=["a", "t", "b", "u", "dv"], block_size=1 << 24),
                         parse_options=pacsv.ParseOptions(delimiter=" "),
                         convert_options=pacsv.ConvertOptions(column_types={"a": pa.int64(), "t": pa.int64(),
                                                                            "b": pa.int64(), "u": pa.int64(),
                                                                            "dv": pa.float64()}))
    a = tab["a"].to_numpy(); t = tab["t"].to_numpy(); b = tab["b"].to_numpy(); u = tab["u"].to_numpy()
    dv = tab["dv"].to_numpy()
    assert len(a) == m, ("arc count", len(a), m)
    assert a.min() >= 0 and b.min() >= 0 and a.max() < n and b.max() < n
    assert t.min() >= 0 and u.max() < k and np.all(t < u), "non-increasing time arc"
    assert np.all(np.isfinite(dv)) and np.all(dv >= 0.0), "negative or non-finite weight"
    same = a == b
    # same-body arcs must be exactly the coasting arcs (a,t)->(a,t+1), cost 0
    assert np.all(u[same] == t[same] + 1), "same-body arc longer than one step"
    assert np.all(dv[same] == 0.0), "non-zero coasting arc"
    ncoast = int(same.sum())
    assert ncoast == n * (k - 1), ("coasting count", ncoast)
    w = np.full((n, k, n, k), np.inf)
    tr = ~same
    w[a[tr], t[tr], b[tr], u[tr]] = dv[tr]
    ntr = int(tr.sum())
    expect = n * (n - 1) * k * (k - 1) // 2
    assert ntr == expect, ("transfer count", ntr, expect)
    # duplicates would leave fewer finite entries than arcs
    assert int(np.isfinite(w).sum()) == ntr, "duplicate arcs"
    return w, n, k


def _closure_numba():
    import numba

    @numba.njit(cache=False)
    def clo(wT):
        # wT[b, u, c, t] = w[c, t, b, u]  (arc (c,t)->(b,u)); contiguous in t for the inner loop
        n, k = wT.shape[0], wT.shape[1]
        D = np.full((n, k, n, k), np.inf)
        dist = np.empty((n, k))
        for a in range(n):
            for t in range(k):
                for b in range(n):
                    for u in range(k):
                        dist[b, u] = np.inf
                dist[a, t] = 0.0
                for uu in range(t + 1, k):
                    for b in range(n):
                        best = dist[b, uu - 1]  # coast
                        for c in range(n):
                            if c == b:
                                continue
                            for tp in range(t, uu):
                                dc = dist[c, tp]
                                if dc < np.inf:
                                    v = dc + wT[b, uu, c, tp]
                                    if v < best:
                                        best = v
                        dist[b, uu] = best
                for b in range(n):
                    for u in range(k):
                        D[a, t, b, u] = dist[b, u]
        return D
    return clo


def closure(w):
    wT = np.ascontiguousarray(w.transpose(2, 3, 0, 1))
    return _closure_numba()(wT)


def get(name):
    """Return (w, W*, n, k), cached in the scratchpad."""
    os.makedirs(CACHE, exist_ok=True)
    fw = os.path.join(CACHE, name + ".w.npy")
    fs = os.path.join(CACHE, name + ".wstar.npy")
    if os.path.exists(fw) and os.path.exists(fs):
        w = np.load(fw); Ws = np.load(fs)
        return w, Ws, w.shape[0], w.shape[1]
    w, n, k = load_network(name)
    Ws = closure(w)
    np.save(fw, w); np.save(fs, Ws)
    return w, Ws, n, k


if __name__ == "__main__":
    import time
    for name in sys.argv[1:]:
        t0 = time.time()
        w, Ws, n, k = get(name)
        # sanity: closure never above direct arc; diag zero after t
        fin = np.isfinite(w)
        assert np.all(Ws[fin] <= w[fin] + 0.0)
        better = np.sum(Ws[fin] < w[fin] - 1e-9)
        print(name, "n", n, "k", k, "arcs", int(fin.sum()), "closure strictly below direct arc:", int(better),
              "time %.1fs" % (time.time() - t0))
