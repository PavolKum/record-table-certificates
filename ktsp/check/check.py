"""Checker for Keplerian TSP time-expanded-network tours (ESA ACT benchmark, Zenodo record 14850862).

Usage:  python -I check.py <certificate.sol>
Prints ONE JSON line {"valid": bool, "value": number|null, "instance": str, "detail": str};
exit code 0 if valid, 1 if not.

Certificate = the benchmark page's .sol format plus one c-line naming the instance:
    c instance asteroids_20_161
    0 0 4 3          <- arc: <alpha1> <t1> <alpha2> <t2>, in any order
    4 3 4 4          <- coasting arcs (alpha,t)->(alpha,t+1) are ordinary zero-cost arcs and must be listed
    ...
Other c-lines are ignored. Any value written in the certificate is ignored: the checker recomputes it.

Validity (benchmark page, "File Format for Time-Expanded Networks"): the arcs form ONE directed path in the
network from (0,0) to (0,k-1) that visits at least one (alpha,t) for every body alpha in 0..n-1.
Every arc must exist in the official .ektsp file; the value is the exact sum (math.fsum) of the arcs' dv as
written in that file. The network file is identified by size and SHA-256 pinned below (bytes cut from the
official tar by HTTP range request; the tar header checksums were verified; see data/SOURCES.md).

Data path: ../data/networks/<instance>.ektsp relative to this file.
Fast path uses pyarrow (installed on this machine) to stream the file; without pyarrow a pure-stdlib
line scan gives the same answer, slower (about a minute for the 2.5 GB asteroids_80_161 file).
"""
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(HERE), "data", "networks")

# size, sha256 of each official network file (filled from data/networks/SHA256SUMS; see data/SOURCES.md)
PINS = {}
_PIN_FILE = os.path.join(HERE, "pins.json")

# Best published bounds, per instance (value of the best known tour = UB; LB = proven lower bound).
# Sources: act.esa.int/projects/keplerian-tsp (web table, page dated 11 Feb 2025, read 12 Dec 2026) and
# arXiv:2605.00010 v1 Table 4 (VLB / VUB columns). Informational only: reported in `detail`.
RECORDS = {
    "asteroids_20_161": (70628.46, 91631.03),
    "asteroids_40_81": (265034.09, 316923.28),
    "asteroids_40_161": (224816.16, 312500.91),
    "asteroids_80_81": (1236138.36, 1557280.92),
    "asteroids_80_161": (762357.31, 1420767.83),
    "jovianmoons_20_161": (38737.21, 44340.50),
}

NAME_RE = re.compile(r"^(asteroids|jovianmoons)_\d{2}_\d{1,3}$")
INT_RE = re.compile(r"^\d{1,4}$")
MAX_CERT_BYTES = 5_000_000


class Invalid(Exception):
    pass


def out(valid, value, instance, detail):
    print(json.dumps({"valid": bool(valid), "value": value, "instance": instance, "detail": detail}))
    return 0 if valid else 1


def load_pins():
    if not os.path.exists(_PIN_FILE):
        return {}
    with open(_PIN_FILE, encoding="utf-8") as f:
        return json.load(f)


def parse_certificate(path):
    if not os.path.isfile(path):
        raise Invalid("certificate file not found: %s" % path)
    size = os.path.getsize(path)
    if size > MAX_CERT_BYTES:
        raise Invalid("certificate too large (%d bytes)" % size)
    with open(path, "rb") as f:
        raw = f.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Invalid("certificate is not UTF-8 text")
    if text.startswith("﻿"):
        text = text[1:]
    instance = None
    arcs = []
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        if s[0] == "c" and (len(s) == 1 or s[1].isspace()):
            toks = s.split()
            if len(toks) >= 2 and toks[1] == "instance":
                if len(toks) != 3:
                    raise Invalid("line %d: expected 'c instance <name>'" % no)
                name = toks[2]
                if name.endswith(".ektsp"):
                    name = name[:-6]
                if instance is not None and instance != name:
                    raise Invalid("line %d: second, different instance name %r (first %r)" % (no, name, instance))
                instance = name
            continue
        toks = s.split()
        if len(toks) != 4:
            raise Invalid("line %d: an arc line must have exactly 4 integers <alpha1> <t1> <alpha2> <t2>, got %d tokens"
                          % (no, len(toks)))
        for t in toks:
            if not INT_RE.match(t):
                raise Invalid("line %d: %r is not a non-negative integer" % (no, t))
        arcs.append((int(toks[0]), int(toks[1]), int(toks[2]), int(toks[3])))
    if instance is None:
        raise Invalid("no 'c instance <name>' line in the certificate")
    if not NAME_RE.match(instance):
        raise Invalid("instance name %r is not of the form asteroids_NN_K or jovianmoons_NN_K" % instance)
    if not arcs:
        raise Invalid("certificate contains no arcs")
    return instance, arcs


def read_header(path):
    """Return (n, k, m, header_bytes) from the c-lines and p-line at the top of the .ektsp file."""
    with open(path, "rb") as f:
        hb = 0
        while True:
            line = f.readline()
            if not line:
                raise Invalid("network file has no p-line")
            hb += len(line)
            s = line.strip()
            if not s or s.startswith(b"c"):
                continue
            toks = s.split()
            # the official files write 'p ektps' (sic); the page says 'p ektsp'. Accept both.
            if toks[0] == b"p" and len(toks) == 5 and toks[1] in (b"ektsp", b"ektps"):
                return int(toks[2]), int(toks[3]), int(toks[4]), hb
            raise Invalid("network file: unexpected line before p-line: %r" % s[:80])


def lookup_pyarrow(path, header_bytes, k_t, n, need):
    """Stream the arc list with pyarrow; return (dict key->list of dv text-parsed floats, rows, sha256)."""
    import numpy as np
    import pyarrow as pa
    import pyarrow.csv as pacsv

    # hash in a separate pass (fast, OpenSSL)
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            h.update(b)
    need_keys = np.array(sorted(need), dtype=np.int64)
    found = {}
    rows = 0
    ropt = pacsv.ReadOptions(column_names=["a1", "t1", "a2", "t2", "dv"], block_size=1 << 24,
                             skip_rows=0, use_threads=True)
    popt = pacsv.ParseOptions(delimiter=" ")
    copt = pacsv.ConvertOptions(column_types={"a1": pa.int64(), "t1": pa.int64(), "a2": pa.int64(),
                                              "t2": pa.int64(), "dv": pa.string()})
    with open(path, "rb") as f:
        f.seek(header_bytes)
        reader = pacsv.open_csv(f, read_options=ropt, parse_options=popt, convert_options=copt)
        for batch in reader:
            a1 = batch.column(0).to_numpy()
            t1 = batch.column(1).to_numpy()
            a2 = batch.column(2).to_numpy()
            t2 = batch.column(3).to_numpy()
            rows += len(a1)
            key = ((a1 * k_t + t1) * n + a2) * k_t + t2
            hit = np.nonzero(np.isin(key, need_keys))[0]
            if len(hit):
                dvcol = batch.column(4)
                for i in hit:
                    found.setdefault(int(key[i]), []).append(float(dvcol[int(i)].as_py()))
    return found, rows, h.hexdigest()


def lookup_stdlib(path, header_bytes, k_t, n, need):
    h = hashlib.sha256()
    found = {}
    rows = 0
    with open(path, "rb") as f:
        head = f.read(header_bytes)
        h.update(head)
        rest = b""
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            h.update(b)
            buf = rest + b
            cut = buf.rfind(b"\n")
            if cut < 0:
                rest = buf
                continue
            rest = buf[cut + 1:]
            for line in buf[:cut].split(b"\n"):
                if not line:
                    continue
                rows += 1
                p = line.split()
                key = ((int(p[0]) * k_t + int(p[1])) * n + int(p[2])) * k_t + int(p[3])
                if key in need:
                    found.setdefault(key, []).append(float(p[4]))
        if rest.strip():
            p = rest.split()
            rows += 1
            key = ((int(p[0]) * k_t + int(p[1])) * n + int(p[2])) * k_t + int(p[3])
            if key in need:
                found.setdefault(key, []).append(float(p[4]))
    return found, rows, h.hexdigest()


def check(cert_path, force_stdlib=False):
    instance, arcs = parse_certificate(cert_path)
    net = os.path.join(DATA_DIR, instance + ".ektsp")
    if not os.path.isfile(net):
        raise Invalid("network file for %s not present at %s (fetch it with tools/fetch_member.py)" % (instance, net))
    pins = load_pins()
    if instance not in pins:
        raise Invalid("no pinned size/SHA-256 for %s in check/pins.json" % instance)
    pin_size, pin_sha = pins[instance]
    if os.path.getsize(net) != pin_size:
        raise Invalid("network file %s has size %d, pinned %d" % (instance, os.path.getsize(net), pin_size))
    n, k, m, hb = read_header(net)

    # range and shape checks before touching costs
    seen = set()
    for (a1, t1, a2, t2) in arcs:
        if not (0 <= a1 < n and 0 <= a2 < n):
            raise Invalid("arc %d %d %d %d: body index outside 0..%d" % (a1, t1, a2, t2, n - 1))
        if not (0 <= t1 < k and 0 <= t2 < k):
            raise Invalid("arc %d %d %d %d: time index outside 0..%d" % (a1, t1, a2, t2, k - 1))
        if t2 <= t1:
            raise Invalid("arc %d %d %d %d: arrival time not after departure time" % (a1, t1, a2, t2))
        if (a1, t1, a2, t2) in seen:
            raise Invalid("arc %d %d %d %d listed twice" % (a1, t1, a2, t2))
        seen.add((a1, t1, a2, t2))

    # path structure: one directed path (0,0) -> (0,k-1) using every listed arc exactly once
    succ = {}
    indeg = {}
    for (a1, t1, a2, t2) in arcs:
        u, v = (a1, t1), (a2, t2)
        if u in succ:
            raise Invalid("node (%d,%d) is left by two arcs: not a single path" % u)
        succ[u] = v
        indeg[v] = indeg.get(v, 0) + 1
        if indeg[v] > 1:
            raise Invalid("node (%d,%d) is entered by two arcs: not a single path" % v)
    start, goal = (0, 0), (0, k - 1)
    if start not in succ:
        raise Invalid("no arc leaves the depot at time 0, node (0,0)")
    path = [start]
    cur = start
    while cur in succ:
        cur = succ[cur]
        path.append(cur)
        if len(path) > len(arcs) + 1:
            raise Invalid("internal: path longer than arc list")
    if cur != goal:
        raise Invalid("path from (0,0) ends at (%d,%d), not at the depot at the last time step (0,%d)"
                      % (cur[0], cur[1], k - 1))
    if len(path) - 1 != len(arcs):
        raise Invalid("%d arcs are not on the path from (0,0) to (0,%d)" % (len(arcs) - (len(path) - 1), k - 1))
    visited = set(a for (a, t) in path)
    missing = sorted(set(range(n)) - visited)
    if missing:
        raise Invalid("bodies never visited: %s" % ", ".join(str(x) for x in missing[:20]))

    # costs from the official file
    need = set(((a1 * k + t1) * n + a2) * k + t2 for (a1, t1, a2, t2) in arcs)
    try:
        if force_stdlib:
            raise ImportError
        found, rows, sha = lookup_pyarrow(net, hb, k, n, need)
        how = "pyarrow"
    except ImportError:
        found, rows, sha = lookup_stdlib(net, hb, k, n, need)
        how = "stdlib"
    if sha != pin_sha:
        raise Invalid("network file %s SHA-256 %s does not match pinned %s" % (instance, sha, pin_sha))
    if rows != m:
        raise Invalid("network file has %d arc rows, p-line says %d" % (rows, m))
    costs = []
    for (a1, t1, a2, t2) in arcs:
        key = ((a1 * k + t1) * n + a2) * k + t2
        vals = found.get(key)
        if not vals:
            raise Invalid("arc %d %d %d %d does not exist in the network (absent or cropped as too costly)"
                          % (a1, t1, a2, t2))
        if len(vals) > 1 and len(set(vals)) > 1:
            raise Invalid("arc %d %d %d %d appears %d times in the network with different costs"
                          % (a1, t1, a2, t2, len(vals)))
        if not math.isfinite(vals[0]):
            raise Invalid("arc %d %d %d %d has non-finite cost in the network" % (a1, t1, a2, t2))
        costs.append(vals[0])
    value = math.fsum(costs)
    transfers = sum(1 for (a1, t1, a2, t2) in arcs if a1 != a2)
    detail = ("path of %d arcs (%d transfers, %d coasting), visits all %d bodies; value %.6f; lookup %s"
              % (len(arcs), transfers, len(arcs) - transfers, n, value, how))
    if instance in RECORDS:
        lb, ub = RECORDS[instance]
        detail += "; best published LB %.2f UB %.2f; %s" % (
            lb, ub, "BELOW published UB" if value < ub - 0.005 else "not below published UB")
    return instance, value, detail


def main(argv):
    force_stdlib = False
    args = list(argv[1:])
    if "--stdlib" in args:
        force_stdlib = True
        args.remove("--stdlib")
    if len(args) != 1:
        return out(False, None, "", "usage: python -I check.py [--stdlib] <certificate>")
    try:
        instance, value, detail = check(args[0], force_stdlib)
    except Invalid as e:
        inst = ""
        try:
            inst = parse_certificate(args[0])[0]
        except Exception:
            pass
        return out(False, None, inst, str(e))
    except Exception as e:  # malformed data or bug: never claim validity
        return out(False, None, "", "checker error: %r" % (e,))
    return out(True, value, instance, detail)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
