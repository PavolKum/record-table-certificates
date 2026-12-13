"""Checker for LOWER-BOUND certificates (Lagrangian multipliers) on Keplerian TSP time-expanded networks.

Usage:  python -I check_lb.py <certificate.lb>
Prints ONE JSON line {"valid": bool, "value": number|null, "instance": str, "detail": str}; exit 0 if valid.
"value" is the lower bound the checker computes itself; anything the certificate says about its bound is ignored.

Certificate format (text):
    c instance asteroids_20_161
    c mode cycle2                 <- "plain" or "cycle2"
    lambda <body> <value>         <- one line per body 1..n-1 (missing bodies get 0); value finite, >= 0

Why the number is a lower bound (mode cycle2). A feasible tour is a path (0,0)->(0,k-1) that enters every body
at least once. Call an entry into body b an IMMEDIATE RETURN if the body visited just before was reached from
b (pattern b -> a -> b). The first entry into any body is never an immediate return. So every feasible tour has,
for every body b, at least one entry that is not an immediate return. Relax that constraint with lambda_b >= 0:
    L(lambda) = sum_b lambda_b + min over ALL paths P of [ w(P) - sum_b lambda_b * (non-immediate-return entries of b) ]
For the optimal tour the bracket is at most OPT - sum lambda, hence L(lambda) <= OPT for every lambda >= 0.
The minimum is a shortest path in a DAG with state (body, time, previous body): computed exactly here.
Mode plain: every entry earns lambda (weaker, LP-like bound).

The network file is identified by the same pinned size/SHA-256 as check.py. Needs numpy and pyarrow
(both installed here); memory n*k*n*k*8 bytes for the dense cost array (1.3 GB for asteroids_80_161).
"""
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(HERE), "data", "networks")
_PIN_FILE = os.path.join(HERE, "pins.json")
NAME_RE = re.compile(r"^(asteroids|jovianmoons)_\d{2}_\d{1,3}$")

# best published lower bounds (web table 11 Feb 2025 and arXiv:2605.00010 Table 4, best of both)
PUBLISHED_LB = {
    "asteroids_20_161": 70628.46, "asteroids_40_81": 265034.09, "asteroids_40_161": 224816.16,
    "asteroids_80_81": 1236138.36, "asteroids_80_161": 762357.31, "jovianmoons_20_161": 38737.21,
}


class Invalid(Exception):
    pass


def out(valid, value, instance, detail):
    print(json.dumps({"valid": bool(valid), "value": value, "instance": instance, "detail": detail}))
    return 0 if valid else 1


def parse(path):
    if not os.path.isfile(path):
        raise Invalid("certificate file not found")
    if os.path.getsize(path) > 1_000_000:
        raise Invalid("certificate too large")
    try:
        text = open(path, "rb").read().decode("utf-8").lstrip("﻿")
    except UnicodeDecodeError:
        raise Invalid("certificate is not UTF-8 text")
    inst, mode, lam = None, None, {}
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        t = s.split()
        if t[0] == "c":
            if len(t) >= 2 and t[1] == "instance":
                if len(t) != 3 or (inst is not None and inst != t[2]):
                    raise Invalid("line %d: bad or conflicting instance line" % no)
                inst = t[2]
            elif len(t) >= 2 and t[1] == "mode":
                if len(t) != 3 or t[2] not in ("plain", "cycle2") or (mode is not None and mode != t[2]):
                    raise Invalid("line %d: mode must be 'plain' or 'cycle2'" % no)
                mode = t[2]
            continue
        if t[0] != "lambda" or len(t) != 3:
            raise Invalid("line %d: expected 'lambda <body> <value>'" % no)
        if not re.match(r"^\d{1,4}$", t[1]):
            raise Invalid("line %d: body %r is not a non-negative integer" % (no, t[1]))
        try:
            v = float(t[2])
        except ValueError:
            raise Invalid("line %d: %r is not a number" % (no, t[2]))
        if not math.isfinite(v) or v < 0:
            raise Invalid("line %d: lambda must be finite and >= 0, got %r" % (no, t[2]))
        b = int(t[1])
        if b in lam:
            raise Invalid("line %d: body %d given twice" % (no, b))
        lam[b] = v
    if inst is None or not NAME_RE.match(inst):
        raise Invalid("missing or malformed 'c instance <name>' line")
    if mode is None:
        raise Invalid("missing 'c mode plain|cycle2' line")
    return inst, mode, lam


def load_dense(path, pin):
    import numpy as np
    import pyarrow as pa
    import pyarrow.csv as pacsv
    size, sha = pin
    if os.path.getsize(path) != size:
        raise Invalid("network file size differs from pin")
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            h.update(b)
    if h.hexdigest() != sha:
        raise Invalid("network file SHA-256 does not match pin")
    hb = 0
    with open(path, "rb") as f:
        while True:
            line = f.readline()
            hb += len(line)
            s = line.strip()
            if not s or s.startswith(b"c"):
                continue
            t = s.split()
            if t[0] != b"p" or t[1] not in (b"ektsp", b"ektps"):
                raise Invalid("network file: bad p-line")
            n, k, m = int(t[2]), int(t[3]), int(t[4])
            break
    W = np.full((n, k, n, k), np.inf)
    ropt = pacsv.ReadOptions(column_names=["a1", "t1", "a2", "t2", "dv"], block_size=1 << 24)
    copt = pacsv.ConvertOptions(column_types={"a1": pa.int32(), "t1": pa.int32(), "a2": pa.int32(),
                                              "t2": pa.int32(), "dv": pa.float64()})
    rows = 0
    with open(path, "rb") as f:
        f.seek(hb)
        for batch in pacsv.open_csv(f, read_options=ropt, parse_options=pacsv.ParseOptions(delimiter=" "),
                                    convert_options=copt):
            a1, t1, a2, t2, dv = (batch.column(i).to_numpy() for i in range(5))
            W[a1, t1, a2, t2] = dv
            rows += len(a1)
    if rows != m:
        raise Invalid("network file row count %d differs from p-line %d" % (rows, m))
    return n, k, W


def bound(W, n, k, lam, mode):
    """Exact L(lambda). State dist[b, t, p], p = previous body (n = none).
    Transfers longer than k - n steps are left out: a feasible tour makes at least n transfers (n-1 first
    entries plus the return to the depot), each at least one step, within k-1 steps, so no single transfer of a
    feasible tour lasts more than (k-1) - (n-1) = k - n steps. The cap is computed here, not read from the
    certificate. On asteroids_80_81 (k - n = 1) it reduces every path to one-step transfers."""
    import numpy as np
    INF = np.inf
    Dmax = k - n
    if Dmax < 1:
        raise Invalid("network has fewer time steps than a tour needs")
    lamv = np.zeros(n)
    for b, v in lam.items():
        lamv[b] = v
    lamv[0] = 0.0
    if mode == "plain":
        dist = np.full((n, k), INF)
        dist[0, 0] = 0.0
        for t in range(k):
            if t > 0:
                np.minimum(dist[:, t], dist[:, t - 1], out=dist[:, t])
            for a in range(n):
                d = dist[a, t]
                if d == INF or t == k - 1:
                    continue
                cand = d + W[a, t, :, t + 1:t + 1 + Dmax] - lamv[:, None]
                cand[a, :] = INF                                  # transfers only (coasting handled above)
                np.minimum(dist[:, t + 1:t + 1 + Dmax], cand, out=dist[:, t + 1:t + 1 + Dmax])
        val = dist[0, k - 1]
    else:
        dist = np.full((n, k, n + 1), INF)
        dist[0, 0, n] = 0.0
        for t in range(k):
            if t > 0:
                np.minimum(dist[:, t, :], dist[:, t - 1, :], out=dist[:, t, :])
            if t == k - 1:
                break
            for a in range(n):
                d = dist[a, t, :]                        # over previous body p
                if not np.isfinite(d).any():
                    continue
                order = np.argsort(d)
                p1, p2 = order[0], order[1]
                m1, m2 = d[p1], d[p2]
                # best start value for a transfer a->b: min(d[b] (immediate return, no reward),
                #                                          min_{p != b} d[p] - lam[b])
                other = np.where(np.arange(n) == p1, m2, m1)
                best_b = np.minimum(d[:n], other - lamv)       # shape (n,)
                cand = best_b[:, None] + W[a, t, :, t + 1:t + 1 + Dmax]
                cand[a, :] = INF
                np.minimum(dist[:, t + 1:t + 1 + Dmax, a], cand, out=dist[:, t + 1:t + 1 + Dmax, a])
        val = dist[0, k - 1, :].min()
    if not np.isfinite(val):
        raise Invalid("no path from (0,0) to (0,k-1)")
    return float(val) + math.fsum(float(v) for b, v in lam.items() if b != 0)


def main(argv):
    if len(argv) != 2:
        return out(False, None, "", "usage: python -I check_lb.py <certificate.lb>")
    inst = ""
    try:
        inst, mode, lam = parse(argv[1])
        net = os.path.join(DATA_DIR, inst + ".ektsp")
        if not os.path.isfile(net):
            raise Invalid("network file for %s not present" % inst)
        pins = json.load(open(_PIN_FILE, encoding="utf-8")) if os.path.exists(_PIN_FILE) else {}
        if inst not in pins:
            raise Invalid("no pinned size/SHA-256 for %s" % inst)
        n, k, W = load_dense(net, pins[inst])
        bad = [b for b in lam if b >= n]
        if bad:
            raise Invalid("lambda given for body %d outside 0..%d" % (bad[0], n - 1))
        val = bound(W, n, k, lam, mode)
        detail = "Lagrangian lower bound, mode %s, %d multipliers; value %.6f" % (mode, len(lam), val)
        if inst in PUBLISHED_LB:
            pl = PUBLISHED_LB[inst]
            detail += "; best published LB %.2f; %s" % (pl, "ABOVE published LB" if val > pl + 0.005 else "not above published LB")
        return out(True, val, inst, detail)
    except Invalid as e:
        return out(False, None, inst, str(e))
    except Exception as e:
        return out(False, None, inst, "checker error: %r" % (e,))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
