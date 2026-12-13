"""Independent, paranoid proof verifier for Soulignac (2026) KTSP certificates on G*.

NO shared code with soulignac_ktsp.py!
- Loads raw pinned official .ektsp file directly and verifies SHA-256 against pins.json.
- Computes W* with rigorous downward rounding (-1e-10 per relaxation step, >6x float64 ULP at 1e5),
  guaranteeing Wstar_safe[a,t,b,u] <= exact real-number shortest path in G.
- Replays EVERY round (sigma_r, M_r) using NAIVE DP (NO strict-drop skipping, NO cross-mask dominance)
  with downward rounding at every arithmetic step.
- Checks fwd_lb == bwd_lb at every step.
- Replays exact bidirectional variable fixing with outward margin (+1e-4).
- Runs NAIVE exact bounded elementary search (NO strict-drop skipping) to verify either:
    (a) NO elementary tour < cutoff exists (proves OPT >= cutoff), OR
    (b) returns the EXACT minimum elementary tour < cutoff (falsification check!).
"""
import hashlib
import json
import os
import sys
import time
import numpy as np

os.environ["NUMBA_CACHE_DIR"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "numba_cache")
os.environ["NUMBA_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

from numba import njit

KTSP_ROOT = os.environ.get("KTSP_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NET_DIR = os.path.join(KTSP_ROOT, "data", "networks")
PIN_FILE = os.path.join(KTSP_ROOT, "check", "pins.json")
CERT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "certificates")


def load_verified_raw_network(inst):
    import pyarrow as pa
    import pyarrow.csv as pacsv
    pins = json.load(open(PIN_FILE, encoding="utf-8"))
    size, sha = pins[inst]
    path = os.path.join(NET_DIR, inst + ".ektsp")
    assert os.path.getsize(path) == size, "size mismatch"
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            h.update(b)
    assert h.hexdigest() == sha, "SHA-256 mismatch"
    hb = 0
    with open(path, "rb") as f:
        while True:
            line = f.readline()
            hb += len(line)
            s = line.strip()
            if not s or s.startswith(b"c"):
                continue
            t = s.split()
            n, k, m = int(t[2]), int(t[3]), int(t[4])
            break
    W = np.full((n, k, n, k), np.inf, dtype=np.float64)
    ropt = pacsv.ReadOptions(column_names=["a1", "t1", "a2", "t2", "dv"], block_size=1 << 24)
    copt = pacsv.ConvertOptions(column_types={
        "a1": pa.int32(), "t1": pa.int32(), "a2": pa.int32(), "t2": pa.int32(), "dv": pa.float64()
    })
    rows = 0
    with open(path, "rb") as f:
        f.seek(hb)
        for batch in pacsv.open_csv(f, read_options=ropt, parse_options=pacsv.ParseOptions(delimiter=" "),
                                    convert_options=copt):
            a1, t1, a2, t2, dv = (batch.column(i).to_numpy() for i in range(5))
            assert np.all(dv >= 0.0), "negative weight found!"
            W[a1, t1, a2, t2] = dv
            rows += len(a1)
    assert rows == m, f"row mismatch {rows} != {m}"
    return n, k, W, sha


@njit(cache=True)
def metric_closure_safe_downward(W, n, k, step_eps=1e-10):
    """All-pairs shortest paths in G with rigorous downward rounding (-step_eps per edge relaxation).
    Since max edge weight < 1e6, 1 ULP < 1.2e-10; subtracting step_eps=1e-10? Wait: for 1e6, 1 ULP is 1.16e-10!
    So use step_eps=1e-9 (>8x 1 ULP even at 1e6, total shift on 20-hop tour < 3e-6!)."""
    INF = np.inf
    Wstar = np.full((n, k, n, k), INF, dtype=np.float64)
    for a in range(n):
        for t in range(k):
            dist = np.full((n, k), INF, dtype=np.float64)
            dist[a, t] = 0.0
            for u in range(t, k):
                if u > t:
                    for b in range(n):
                        if dist[b, u - 1] < dist[b, u]:
                            dist[b, u] = dist[b, u - 1]
                if u + 1 < k:
                    for b in range(n):
                        db = dist[b, u]
                        if db == INF:
                            continue
                        for c in range(n):
                            if c == b:
                                continue
                            for v in range(u + 1, k):
                                w = W[b, u, c, v]
                                if w < INF:
                                    cand = db + w - step_eps
                                    if cand < 0.0:
                                        cand = 0.0
                                    if cand < dist[c, v]:
                                        dist[c, v] = cand
            for b in range(n):
                for u in range(t, k):
                    Wstar[a, t, b, u] = dist[b, u]
    return Wstar


@njit(cache=True)
def naive_forward_dp(Wstar, sigma, n, k, M_arc, arc_alive, t_lo_arc, u_hi_arc, max_masks=1024, max_slots=120000, eps=1e-9):
    """ZERO strict-drop skipping, ZERO cross-mask dominance! Pure textbook DP over all (p, a, mask, t)."""
    INF = np.inf
    slot_mask = np.zeros(max_slots, dtype=np.uint32)
    slot_dp = np.full((max_slots, k), INF, dtype=np.float64)
    slot_pref = np.full((max_slots, k), INF, dtype=np.float64)
    state_slots = np.full((n, n, max_masks), -1, dtype=np.int32)
    state_cnt = np.zeros((n, n), dtype=np.int32)
    next_slot = 0

    for b in range(1, n):
        if not arc_alive[0, 0, b]:
            continue
        uh = min(k - n, u_hi_arc[0, 0, b])
        if uh < 1:
            continue
        s = next_slot
        next_slot += 1
        slot_mask[s] = np.uint32(0)
        state_slots[1, b, 0] = s
        state_cnt[1, b] = 1
        sb = sigma[b]
        for u in range(1, uh + 1):
            slot_dp[s, u] = Wstar[0, 0, b, u] - sb - eps

    for p in range(1, n - 1):
        t_min_p = p
        t_max_p = k - 1 - (n - p)
        u_max_p = k - 1 - (n - p - 1)
        for a in range(1, n):
            cnt = state_cnt[p, a]
            for i in range(cnt):
                s = state_slots[p, a, i]
                m = slot_mask[s]
                best = INF
                for t in range(t_min_p, t_max_p + 1):
                    v = slot_dp[s, t]
                    if v < best:
                        best = v
                    slot_pref[s, t] = best
                if best == INF:
                    continue
                m_with_a = m | (np.uint32(1) << np.uint32(a))
                for b in range(1, n):
                    if b == a or not arc_alive[p, a, b]:
                        continue
                    if ((m & M_arc[p, a, b]) >> np.uint32(b)) & np.uint32(1):
                        continue
                    tl = max(t_min_p, t_lo_arc[p, a, b])
                    uh = min(u_max_p, u_hi_arc[p, a, b])
                    if tl >= uh:
                        continue
                    nm = m_with_a & M_arc[p, a, b]
                    bcnt = state_cnt[p + 1, b]
                    tslot = -1
                    for j in range(bcnt):
                        sj = state_slots[p + 1, b, j]
                        if slot_mask[sj] == nm:
                            tslot = sj
                            break
                    if tslot == -1:
                        tslot = next_slot
                        next_slot += 1
                        slot_mask[tslot] = nm
                        state_slots[p + 1, b, bcnt] = tslot
                        state_cnt[p + 1, b] = bcnt + 1
                    sb = sigma[b]
                    # NO strict-drop skipping: test EVERY t in [tl, uh-1]!
                    for t in range(tl, uh):
                        pv = slot_pref[s, t]
                        if pv == INF:
                            continue
                        base = pv - sb - eps
                        for u in range(t + 1, uh + 1):
                            nv = base + Wstar[a, t, b, u]
                            if nv < slot_dp[tslot, u]:
                                slot_dp[tslot, u] = nv

    best_final = INF
    for a in range(1, n):
        cnt = state_cnt[n - 1, a]
        tl = max(n - 1, t_lo_arc[n - 1, a, 0])
        for i in range(cnt):
            s = state_slots[n - 1, a, i]
            best = INF
            for t in range(n - 1, k - 1):
                v = slot_dp[s, t]
                if v < best:
                    best = v
                slot_pref[s, t] = best
                if arc_alive[n - 1, a, 0] and t >= tl and best < INF:
                    nv = best + Wstar[a, t, 0, k - 1] - eps
                    if nv < best_final:
                        best_final = nv
    return best_final, next_slot, slot_mask, slot_pref, state_slots, state_cnt


@njit(cache=True)
def naive_backward_dp(Wstar, sigma, n, k, M_arc, arc_alive, t_lo_arc, u_hi_arc, max_masks=1024, max_slots=120000, eps=1e-9):
    """ZERO strict-drop skipping, ZERO cross-mask dominance! Pure textbook backward DP."""
    INF = np.inf
    slot_mask = np.zeros(max_slots, dtype=np.uint32)
    slot_dp = np.full((max_slots, k), INF, dtype=np.float64)
    slot_suff = np.full((max_slots, k), INF, dtype=np.float64)
    state_slots = np.full((n, n, max_masks), -1, dtype=np.int32)
    state_cnt = np.zeros((n, n), dtype=np.int32)
    next_slot = 0

    for a in range(1, n):
        if not arc_alive[n - 1, a, 0]:
            continue
        tl = max(n - 1, t_lo_arc[n - 1, a, 0])
        if tl > k - 2:
            continue
        s = next_slot
        next_slot += 1
        slot_mask[s] = np.uint32(0)
        state_slots[n - 1, a, 0] = s
        state_cnt[n - 1, a] = 1
        sa = sigma[a]
        for t in range(tl, k - 1):
            slot_dp[s, t] = Wstar[a, t, 0, k - 1] - sa - eps

    for p in range(n - 1, 1, -1):
        u_min_p = p
        u_max_p = k - 1 - (n - p)
        t_min_prev = p - 1
        for b in range(1, n):
            cnt = state_cnt[p, b]
            for i in range(cnt):
                s = state_slots[p, b, i]
                m = slot_mask[s]
                best = INF
                for u in range(u_max_p, u_min_p - 1, -1):
                    v = slot_dp[s, u]
                    if v < best:
                        best = v
                    slot_suff[s, u] = best
                if best == INF:
                    continue
                m_with_b = m | (np.uint32(1) << np.uint32(b))
                for a in range(1, n):
                    if a == b or not arc_alive[p - 1, a, b]:
                        continue
                    if ((m & M_arc[p - 1, a, b]) >> np.uint32(a)) & np.uint32(1):
                        continue
                    tl = max(t_min_prev, t_lo_arc[p - 1, a, b])
                    uh = min(u_max_p, u_hi_arc[p - 1, a, b])
                    if tl >= uh:
                        continue
                    nm = m_with_b & M_arc[p - 1, a, b]
                    acnt = state_cnt[p - 1, a]
                    tslot = -1
                    for j in range(acnt):
                        sj = state_slots[p - 1, a, j]
                        if slot_mask[sj] == nm:
                            tslot = sj
                            break
                    if tslot == -1:
                        tslot = next_slot
                        next_slot += 1
                        slot_mask[tslot] = nm
                        state_slots[p - 1, a, acnt] = tslot
                        state_cnt[p - 1, a] = acnt + 1
                    sa = sigma[a]
                    for u in range(tl + 1, uh + 1):
                        sv = slot_suff[s, u]
                        if sv == INF:
                            continue
                        base = sv - sa - eps
                        for t in range(tl, u):
                            nv = base + Wstar[a, t, b, u]
                            if nv < slot_dp[tslot, t]:
                                slot_dp[tslot, t] = nv

    best_final = INF
    for b in range(1, n):
        cnt = state_cnt[1, b]
        uh = min(k - n, u_hi_arc[0, 0, b])
        for i in range(cnt):
            s = state_slots[1, b, i]
            best = INF
            for u in range(k - n, 0, -1):
                v = slot_dp[s, u]
                if v < best:
                    best = v
                slot_suff[s, u] = best
                if arc_alive[0, 0, b] and u <= uh and best < INF:
                    nv = Wstar[0, 0, b, u] + best - eps
                    if nv < best_final:
                        best_final = nv
    return best_final, next_slot, slot_mask, slot_suff, state_slots, state_cnt


@njit(cache=True)
def naive_vf(Wstar, sigma, cutoff_cost, n, k,
             f_mask, f_pref, f_slots, f_cnt,
             b_mask, b_suff, b_slots, b_cnt,
             arc_alive, t_lo_arc, u_hi_arc, margin=1e-4):
    INF = np.inf
    Sigma = 0.0
    for v in range(1, n):
        Sigma += sigma[v]
    cutoff = cutoff_cost + margin - Sigma

    f_min = np.full((n, n, k), INF, dtype=np.float64)
    b_min = np.full((n, n, k), INF, dtype=np.float64)
    for p in range(1, n):
        for a in range(1, n):
            for i in range(f_cnt[p, a]):
                s = f_slots[p, a, i]
                for t in range(p, k - 1 - (n - p) + 1):
                    if f_pref[s, t] < f_min[p, a, t]:
                        f_min[p, a, t] = f_pref[s, t]
            for i in range(b_cnt[p, a]):
                s = b_slots[p, a, i]
                for t in range(p, k - 1 - (n - p) + 1):
                    if b_suff[s, t] < b_min[p, a, t]:
                        b_min[p, a, t] = b_suff[s, t]

    for b in range(1, n):
        if not arc_alive[0, 0, b]:
            continue
        uh = min(k - n, u_hi_arc[0, 0, b])
        new_uh = -1
        for u in range(1, uh + 1):
            if Wstar[0, 0, b, u] + b_min[1, b, u] < cutoff:
                new_uh = u
        if new_uh < 1:
            arc_alive[0, 0, b] = False
        elif new_uh < u_hi_arc[0, 0, b]:
            u_hi_arc[0, 0, b] = new_uh

    for a in range(1, n):
        if not arc_alive[n - 1, a, 0]:
            continue
        tl = max(n - 1, t_lo_arc[n - 1, a, 0])
        new_tl = k
        for t in range(tl, k - 1):
            if f_min[n - 1, a, t] + Wstar[a, t, 0, k - 1] < cutoff:
                new_tl = t
                break
        if new_tl >= k - 1:
            arc_alive[n - 1, a, 0] = False
        elif new_tl > t_lo_arc[n - 1, a, 0]:
            t_lo_arc[n - 1, a, 0] = new_tl

    for p in range(1, n - 1):
        u_max_p = k - 1 - (n - p - 1)
        for a in range(1, n):
            fc = f_cnt[p, a]
            for b in range(1, n):
                if b == a or not arc_alive[p, a, b]:
                    continue
                bc = b_cnt[p + 1, b]
                tl = max(p, t_lo_arc[p, a, b])
                uh = min(u_max_p, u_hi_arc[p, a, b])
                if fc == 0 or bc == 0 or tl >= uh:
                    arc_alive[p, a, b] = False
                    continue
                new_tl = k
                new_uh = -1
                b_bit = np.uint32(1) << np.uint32(b)
                a_bit = np.uint32(1) << np.uint32(a)
                for t in range(tl, uh):
                    if f_min[p, a, t] == INF:
                        continue
                    for u in range(t + 1, uh + 1):
                        w_ab = Wstar[a, t, b, u]
                        if f_min[p, a, t] + w_ab + b_min[p + 1, b, u] >= cutoff:
                            continue
                        ok = False
                        for fi in range(fc):
                            fs = f_slots[p, a, fi]
                            fm = f_mask[fs]
                            if fm & b_bit:
                                continue
                            fv = f_pref[fs, t]
                            if fv + w_ab + b_min[p + 1, b, u] >= cutoff:
                                continue
                            for bi in range(bc):
                                bs = b_slots[p + 1, b, bi]
                                bm = b_mask[bs]
                                if (bm & a_bit) or (fm & bm):
                                    continue
                                if fv + w_ab + b_suff[bs, u] < cutoff:
                                    ok = True
                                    break
                            if ok:
                                break
                        if ok:
                            if t < new_tl:
                                new_tl = t
                            if u > new_uh:
                                new_uh = u
                if new_uh < 0 or new_tl >= new_uh:
                    arc_alive[p, a, b] = False
                else:
                    if new_tl > t_lo_arc[p, a, b]:
                        t_lo_arc[p, a, b] = new_tl
                    if new_uh < u_hi_arc[p, a, b]:
                        u_hi_arc[p, a, b] = new_uh


@njit(cache=True)
def naive_exact_search(Wstar, sigma, cutoff_cost, n, k,
                       b_mask, b_suff, b_slots, b_cnt,
                       arc_alive, t_lo_arc, u_hi_arc, max_states=100000, margin=1e-4, eps=1e-9):
    """Paranoid exact elementary search: NO strict-drop skipping! Tests EVERY t in [tl, uh-1]!"""
    INF = np.inf
    Sigma = 0.0
    for v in range(1, n):
        Sigma += sigma[v]
    cutoff = cutoff_cost + margin - Sigma

    HT_SIZE = 262144
    HT_MASK = HT_SIZE - 1
    cur_mask = np.zeros(max_states, dtype=np.uint32)
    cur_a = np.zeros(max_states, dtype=np.int16)
    cur_dp = np.full((max_states, k), INF, dtype=np.float64)
    cur_cnt = 0

    nxt_mask = np.zeros(max_states, dtype=np.uint32)
    nxt_a = np.zeros(max_states, dtype=np.int16)
    nxt_dp = np.full((max_states, k), INF, dtype=np.float64)
    ht_key = np.full(HT_SIZE, -1, dtype=np.int64)
    ht_val = np.full(HT_SIZE, -1, dtype=np.int32)

    b_min = np.full((n, n, k), INF, dtype=np.float64)
    for p in range(1, n):
        for a in range(1, n):
            for i in range(b_cnt[p, a]):
                s = b_slots[p, a, i]
                for t in range(p, k - 1 - (n - p) + 1):
                    if b_suff[s, t] < b_min[p, a, t]:
                        b_min[p, a, t] = b_suff[s, t]

    for b in range(1, n):
        if not arc_alive[0, 0, b]:
            continue
        uh = min(k - n, u_hi_arc[0, 0, b])
        vm = np.uint32(1) << np.uint32(b)
        sb = sigma[b]
        bc = b_cnt[1, b]
        any_ok = False
        idx = cur_cnt
        for u in range(1, uh + 1):
            rc = Wstar[0, 0, b, u] - sb - eps
            if rc + b_min[1, b, u] + sb >= cutoff:
                continue
            ok = False
            for bi in range(bc):
                bs = b_slots[1, b, bi]
                if (b_mask[bs] & vm) == 0 and rc + b_suff[bs, u] + sb < cutoff:
                    ok = True
                    break
            if ok:
                cur_dp[idx, u] = rc
                any_ok = True
        if any_ok:
            cur_mask[idx] = vm
            cur_a[idx] = b
            cur_cnt += 1

    max_seen = cur_cnt
    for p in range(1, n - 1):
        if cur_cnt == 0:
            return 1, INF, max_seen
        t_min_p = p
        t_max_p = k - 1 - (n - p)
        u_max_p = k - 1 - (n - p - 1)
        nxt_cnt = 0
        ht_key[:] = -1

        for idx in range(cur_cnt):
            vm = cur_mask[idx]
            a = int(cur_a[idx])
            pref = np.full(k, INF, dtype=np.float64)
            best = INF
            for t in range(t_min_p, t_max_p + 1):
                v = cur_dp[idx, t]
                if v < best:
                    best = v
                pref[t] = best
            if best == INF:
                continue
            for b in range(1, n):
                if b == a or not arc_alive[p, a, b]:
                    continue
                if (vm >> np.uint32(b)) & np.uint32(1):
                    continue
                tl = max(t_min_p, t_lo_arc[p, a, b])
                uh = min(u_max_p, u_hi_arc[p, a, b])
                if tl >= uh:
                    continue
                nvm = vm | (np.uint32(1) << np.uint32(b))
                sb = sigma[b]
                bc_b = b_cnt[p + 1, b]
                if bc_b == 0:
                    continue

                best_child = np.full(k, INF, dtype=np.float64)
                has_any = False
                # NO strict-drop skipping: expand EVERY t in [tl, uh-1]!
                for t in range(tl, uh):
                    pv = pref[t]
                    if pv == INF:
                        continue
                    base = pv - sb - eps
                    for u in range(t + 1, uh + 1):
                        nv = base + Wstar[a, t, b, u]
                        if nv < best_child[u] and nv + b_min[p + 1, b, u] + sb < cutoff:
                            best_child[u] = nv
                            has_any = True
                if not has_any:
                    continue
                valid_any = False
                for u in range(tl + 1, uh + 1):
                    nv = best_child[u]
                    if nv == INF:
                        continue
                    ok = False
                    for bi in range(bc_b):
                        bs = b_slots[p + 1, b, bi]
                        if (b_mask[bs] & nvm) == 0 and nv + b_suff[bs, u] + sb < cutoff:
                            ok = True
                            break
                    if ok:
                        valid_any = True
                    else:
                        best_child[u] = INF
                if not valid_any:
                    continue

                key = (np.int64(nvm) << np.int64(6)) | np.int64(b)
                h = int((key * np.int64(2654435761)) & np.int64(HT_MASK))
                tidx = -1
                while True:
                    kcur = ht_key[h]
                    if kcur == -1:
                        if nxt_cnt >= max_states:
                            return 0, INF, max_states
                        tidx = nxt_cnt
                        nxt_cnt += 1
                        ht_key[h] = key
                        ht_val[h] = tidx
                        nxt_mask[tidx] = nvm
                        nxt_a[tidx] = b
                        for u in range(k):
                            nxt_dp[tidx, u] = INF
                        break
                    elif kcur == key:
                        tidx = ht_val[h]
                        break
                    h = (h + 1) & HT_MASK
                for u in range(tl + 1, uh + 1):
                    if best_child[u] < nxt_dp[tidx, u]:
                        nxt_dp[tidx, u] = best_child[u]

        cur_mask, nxt_mask = nxt_mask, cur_mask
        cur_a, nxt_a = nxt_a, cur_a
        cur_dp, nxt_dp = nxt_dp, cur_dp
        cur_cnt = nxt_cnt
        if cur_cnt > max_seen:
            max_seen = cur_cnt

    best_tour = INF
    for idx in range(cur_cnt):
        a = int(cur_a[idx])
        if not arc_alive[n - 1, a, 0]:
            continue
        tl = max(n - 1, t_lo_arc[n - 1, a, 0])
        best = INF
        for t in range(n - 1, k - 1):
            if cur_dp[idx, t] < best:
                best = cur_dp[idx, t]
            if t >= tl and best < INF:
                tot = best + Wstar[a, t, 0, k - 1] + Sigma
                if tot < best_tour:
                    best_tour = tot
    return 1, best_tour, max_seen


def verify(cert_path, override_cutoff=None, run_exact=True, max_states=100000):
    t0 = time.time()
    z = np.load(cert_path, allow_pickle=False)
    inst = str(z["instance"])
    ub = float(z["ub"])
    vf_cutoff = float(z["vf_cutoff"]) if override_cutoff is None else float(override_cutoff)
    sigmas = z["sigmas"]
    Ms = z["Ms"]
    did_vfs = z["did_vfs"]
    R = len(sigmas)

    n, k, W, sha = load_verified_raw_network(inst)
    Wstar = metric_closure_safe_downward(W, n, k, step_eps=1e-9)
    print(f"\n=== VERIFYING {inst} (SHA256 {sha[:12]}..., {R} steps, cutoff={vf_cutoff:.4f}, UB={ub:.4f}) ===")

    arc_alive = np.ones((n, n, n), dtype=np.bool_)
    for p in range(n):
        for a in range(n):
            arc_alive[p, a, a] = False
        if p == 0:
            arc_alive[0, 1:, :] = False
            arc_alive[0, :, 0] = False
        elif p == n - 1:
            arc_alive[n - 1, :, 1:] = False
            arc_alive[n - 1, 0, :] = False
        else:
            arc_alive[p, 0, :] = False
            arc_alive[p, :, 0] = False
    t_lo_arc = np.zeros((n, n, n), dtype=np.int32)
    u_hi_arc = np.full((n, n, n), k - 1, dtype=np.int32)
    for p in range(n):
        t_lo_arc[p, :, :] = p
        u_hi_arc[p, :, :] = k - 1 - (n - 1 - p)

    best_lb = -np.inf
    vf_used = False
    last_b = None
    last_sigma = None

    for r in range(R):
        sigma = sigmas[r]
        M_arc = Ms[r]
        frc, fslots, f_mask, f_pref, f_slots, f_cnt = naive_forward_dp(
            Wstar, sigma, n, k, M_arc, arc_alive, t_lo_arc, u_hi_arc
        )
        brc, bslots, b_mask, b_suff, b_slots, b_cnt = naive_backward_dp(
            Wstar, sigma, n, k, M_arc, arc_alive, t_lo_arc, u_hi_arc
        )
        Sigma = float(sigma[1:].sum())
        flb = frc + Sigma if np.isfinite(frc) else np.inf
        blb = brc + Sigma if np.isfinite(brc) else np.inf
        if np.isfinite(flb) and np.isfinite(blb):
            assert abs(flb - blb) < 1e-3, f"step {r}: fwd {flb} != bwd {blb}"
        cert_r = min(flb, vf_cutoff) if vf_used else flb
        if cert_r > best_lb:
            best_lb = cert_r
        last_b = (b_mask, b_suff, b_slots, b_cnt)
        last_sigma = sigma
        if did_vfs[r] and np.isfinite(flb):
            naive_vf(Wstar, sigma, vf_cutoff, n, k,
                     f_mask, f_pref, f_slots, f_cnt,
                     b_mask, b_suff, b_slots, b_cnt,
                     arc_alive, t_lo_arc, u_hi_arc)
            vf_used = True
        if r == 0 or r == R - 1 or r % 5 == 0:
            print(f"  step {r:2d}/{R-1}: naive_fwd_LB={flb:10.4f} naive_bwd_LB={blb:10.4f} arcs={int(arc_alive.sum()):4d} ({time.time()-t0:.1f}s)")

    print(f"  Replay certified DP lower bound: {best_lb:.4f} (in {time.time()-t0:.1f}s)")

    if run_exact and last_b is not None:
        ts = time.time()
        st, tour_ex, max_st = naive_exact_search(
            Wstar, last_sigma, vf_cutoff, n, k,
            last_b[0], last_b[1], last_b[2], last_b[3],
            arc_alive, t_lo_arc, u_hi_arc, max_states=max_states
        )
        dt = time.time() - ts
        if st == 1:
            if not np.isfinite(tour_ex):
                print(f"  VERIFIED EXACT: NO elementary tour < {vf_cutoff:.4f} exists! (max_states={max_st}, {dt:.2f}s)")
                print(f"  >>> CERTIFIED LOWER BOUND: OPT >= {vf_cutoff:.4f} (total verify {time.time()-t0:.1f}s) <<<")
            else:
                print(f"  VERIFIED EXACT: FOUND minimum tour < {vf_cutoff:.4f} with safe-W* cost = {tour_ex:.4f} (max_states={max_st}, {dt:.2f}s)")
        else:
            print(f"  Exact search hit state cap {max_st} in {dt:.2f}s; certified DP LB remains {best_lb:.4f}")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "jovian20":
        p = os.path.join(CERT_DIR, "jovianmoons_20_161.cert.npz")
        # 1. Verify optimality proof (no tour < 44340.4968)
        verify(p, override_cutoff=44340.4968, run_exact=True)
        # 2. Adversarial falsification check: set cutoff ABOVE known tour (44340.55) -> MUST FIND 44340.5018!
        verify(p, override_cutoff=44340.55, run_exact=True)
    elif mode == "asteroids20":
        p = os.path.join(CERT_DIR, "asteroids_20_161.cert.npz")
        # 1. Tight optimality proof just below 91631.0354
        verify(p, override_cutoff=91631.0350, run_exact=True, max_states=100000)
        # 2. Adversarial falsification check ABOVE 91631.0354 -> MUST FIND 91631.0354!
        verify(p, override_cutoff=91631.10, run_exact=True, max_states=100000)
    elif mode == "closed":
        p = os.path.join(CERT_DIR, "jovianmoons_10_81.cert.npz")
        verify(p, override_cutoff=15443.8597, run_exact=True)
        verify(p, override_cutoff=15444.00, run_exact=True)
