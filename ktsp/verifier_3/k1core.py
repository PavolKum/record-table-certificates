"""Core for instances with k = n + 1 (asteroids_80_81, asteroids_10_11, jovianmoons_10_11).

Port of ktsp-check-opus/kcore.py load_network (same checks: SHA-256 pin, arc count, completeness, weights >= 0,
coasting arcs exactly (a,t)->(a,t+1) cost 0). Then keeps ONLY one-step transfers:
    W1[p, a, b] = w[a, p, b, p+1]   (a != b), inf on the diagonal.

Why that loses nothing (k = n + 1): a tour must reach all n-1 non-depot bodies and come back to the depot;
by the first-visit decomposition (ktsp-check-opus STATUS) it is an n-hop path on W* with strictly increasing
times 0 = t_0 < t_1 < ... < t_n = k-1 = n, so t_p = p for every p. A shortest path in G from (a,p) to (b,p+1),
b != a, has exactly one arc (every arc advances time by >= 1), so W*[a,p,b,p+1] = w[a,p,b,p+1].
Cache: <this folder>/cache/<name>.W1.npy
"""
import hashlib, io, json, os, sys
import numpy as np

ROOT = os.environ.get("KTSP_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NET = os.path.join(ROOT, "data", "networks")
PINS = os.path.join(ROOT, "check", "pins.json")
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def load_W1(name):
    import pyarrow as pa
    pa.set_cpu_count(2)
    pa.set_io_thread_count(2)
    import pyarrow.csv as pacsv
    path = os.path.join(NET, name + ".ektsp")
    pins = json.load(open(PINS, encoding="utf-8"))
    size, digest = pins[name]
    assert os.path.getsize(path) == size, "size mismatch"
    assert sha256(path) == digest, "sha256 mismatch"
    raw = open(path, "rb").read()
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
    assert k == n + 1, ("this core is only for k = n + 1", n, k)
    body = raw[pos:]
    del raw
    tab = pacsv.read_csv(io.BytesIO(body),
                         read_options=pacsv.ReadOptions(column_names=["a", "t", "b", "u", "dv"], block_size=1 << 24),
                         parse_options=pacsv.ParseOptions(delimiter=" "),
                         convert_options=pacsv.ConvertOptions(column_types={"a": pa.int32(), "t": pa.int32(),
                                                                            "b": pa.int32(), "u": pa.int32(),
                                                                            "dv": pa.float64()}))
    del body
    a = tab["a"].to_numpy(); t = tab["t"].to_numpy(); b = tab["b"].to_numpy(); u = tab["u"].to_numpy()
    dv = tab["dv"].to_numpy()
    del tab
    assert len(a) == m, ("arc count", len(a), m)
    assert a.min() >= 0 and b.min() >= 0 and a.max() < n and b.max() < n
    assert t.min() >= 0 and u.max() < k and np.all(t < u), "non-increasing time arc"
    assert np.all(np.isfinite(dv)) and np.all(dv >= 0.0), "negative or non-finite weight"
    same = a == b
    assert np.all(u[same] == t[same] + 1), "same-body arc longer than one step"
    assert np.all(dv[same] == 0.0), "non-zero coasting arc"
    assert int(same.sum()) == n * (k - 1), "coasting count"
    tr = ~same
    ntr = int(tr.sum())
    assert ntr == n * (n - 1) * k * (k - 1) // 2, "transfer count"
    # completeness + no duplicates: encode (a,t,b,u) as one int64 key and check uniqueness
    key = ((a[tr].astype(np.int64) * k + t[tr]) * n + b[tr]) * k + u[tr]
    assert np.unique(key).size == ntr, "duplicate arcs"
    one = tr & (u == t + 1)
    W1 = np.full((n, n, n), np.inf)
    W1[t[one], a[one], b[one]] = dv[one]
    off = ~np.eye(n, dtype=bool)
    for p in range(n):
        assert np.all(np.isfinite(W1[p][off])), "missing one-step transfer"
    return W1, n, k


def get(name):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, name + ".W1.npy")
    if os.path.exists(f):
        W1 = np.load(f)
        return W1, W1.shape[0], W1.shape[0] + 1
    W1, n, k = load_W1(name)
    np.save(f, W1)
    return W1, n, k


def tour_cost(W1, order):
    """order = bodies at positions 1..n-1; cost with t_p = p, math.fsum."""
    import math
    seq = [0] + list(order) + [0]
    return math.fsum(W1[p, seq[p], seq[p + 1]] for p in range(len(seq) - 1))


if __name__ == "__main__":
    import time
    for name in sys.argv[1:]:
        t0 = time.time()
        W1, n, k = load_W1(name)
        os.makedirs(CACHE, exist_ok=True)
        np.save(os.path.join(CACHE, name + ".W1.npy"), W1)
        print(name, "n", n, "k", k, "W1 extracted, all checks passed, %.1fs" % (time.time() - t0))
