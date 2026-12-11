# SalsaKnapsack v1 - exact 0/1 knapsack, fastest method per case.
# Reads /input/<id>.in, writes /output/<id>.out. Stdlib only, no network.
# Per case it picks the cheapest exact method the case's bound allows:
# all-fit sum, meet-in-the-middle (n<=30), DP over capacities, DP over values,
# Pareto-frontier fallback. Same-weight groups keep only the top values that
# can ever fit (W//w of them): any solution taking a dropped item can swap in
# a kept one of the same weight and no less value.
import os


def _mitm(n, W, items):
    h = n // 2
    left = items[:h]
    right = items[h:]
    la = [(0, 0)]
    for w, v in left:
        la += [(a + w, b + v) for a, b in la if a + w <= W]
    la.sort()
    lw = []
    lv = []
    best = -1
    for a, b in la:
        if b > best:
            best = b
            lw.append(a)
            lv.append(b)
    ra = [(0, 0)]
    for w, v in right:
        ra += [(a + w, b + v) for a, b in ra if a + w <= W]
    ra.sort()
    rw = []
    rv = []
    best = -1
    for a, b in ra:
        if b > best:
            best = b
            rw.append(a)
            rv.append(b)
    import bisect
    ans = 0
    for a, b in zip(lw, lv):
        i = bisect.bisect_right(rw, W - a) - 1
        if i >= 0:
            s = b + rv[i]
            if s > ans:
                ans = s
    return ans


def _cap_dp(n, W, items):
    # SWAR capacity DP: pack dp[0..W] into one big int, one field per
    # capacity (k value bits + 1 guard bit). Per item: shift + add gives
    # dp[c-w]+v in every field at once; the guard-bit subtraction picks
    # the per-field max. Values stay below 2**k (tot_v < 2**k), so no
    # field ever carries into its neighbour.
    tot_v = 0
    for _, v in items:
        tot_v += v
    k = tot_v.bit_length() + 1
    F = k + 1
    ALL = (1 << (F * (W + 1))) - 1
    rep = ALL // ((1 << F) - 1)
    H = rep << k
    mask = (1 << k) - 1
    dp = 0
    for w, v in items:
        if w > W:
            continue
        added = ((dp << (w * F)) + v * rep) & ALL
        added &= ~((1 << (w * F)) - 1) & ALL
        ge = ((dp | H) - added) & H
        # Expand each guard bit down to a full-field mask. The shift
        # must not leak bits from a higher field into the one below:
        # before shifting by s, clear the low s bits of every field,
        # so every shifted bit stays inside its own field.
        m = ge
        s = 1
        while s < F:
            m |= (m & ~(rep * ((1 << s) - 1))) >> s
            s <<= 1
        dp = (dp & m) | (added & ~m & ALL)
    return (dp >> (W * F)) & mask


def _val_dp(n, tot, W, items):
    INF = 1 << 62
    dp = [INF] * (tot + 1)
    dp[0] = 0
    for w, v in items:
        hi = tot + 1 - v
        add = [x + w for x in dp[:hi]]
        row = dp[v:]
        dp[v:] = [a if a <= b else b for a, b in zip(row, add)]
    ans = 0
    for x in range(tot, -1, -1):
        if dp[x] <= W:
            ans = x
            break
    return ans


def _pareto(n, W, items):
    front = [(0, 0)]
    for w, v in items:
        if w > W:
            continue
        cand = [(a + w, b + v) for a, b in front if a + w <= W]
        if not cand:
            continue
        merged = sorted(front + cand)
        nf = []
        best = -1
        for a, b in merged:
            if b > best:
                best = b
                nf.append((a, b))
        front = nf
    return front[-1][1] if front else 0


def _solve_case(N, W, flat, pos):
    items = []
    tot_w = 0
    tot_v = 0
    free_v = 0
    for _ in range(N):
        w = flat[pos]
        v = flat[pos + 1]
        pos += 2
        if w <= 0:
            if v > 0:
                free_v += v
            continue
        if w > W or v <= 0:
            continue
        items.append((w, v))
        tot_w += w
        tot_v += v
    if not items:
        return free_v, pos
    if tot_w <= W:
        return free_v + tot_v, pos
    n = len(items)
    # Identical (w, v) pairs: group them. One distinct pair is trivial
    # (take min(count, W//w) of them); otherwise binary-split each count
    # into 0/1 pseudo-items, which keeps every method exact while
    # shrinking DP work by up to count/log2(count).
    groups = {}
    for w, v in items:
        groups[(w, v)] = groups.get((w, v), 0) + 1
    if len(groups) < n:
        if len(groups) == 1:
            (w, v), c = next(iter(groups.items()))
            take = c if c < W // w else W // w
            return free_v + take * v, pos
        split = []
        for (w, v), c in groups.items():
            k = 1
            while c > 0:
                t = k if k < c else c
                split.append((w * t, v * t))
                c -= t
                k <<= 1
        items = split
        n = len(items)
        tot_w = 0
        tot_v = 0
        for w, v in items:
            tot_w += w
            tot_v += v
        if tot_w <= W:
            return free_v + tot_v, pos
    # Same-weight top-k reduction: keep at most W//w best values per weight.
    if n > 40:
        groups = {}
        for w, v in items:
            g = groups.get(w)
            if g is None:
                groups[w] = [v]
            else:
                g.append(v)
        if len(groups) < n:
            red = []
            for w, vs in groups.items():
                k = W // w
                if len(vs) > k:
                    vs.sort(reverse=True)
                    vs = vs[:k]
                for v in vs:
                    red.append((w, v))
            if len(red) < n:
                items = red
                n = len(items)
                tot_w = 0
                tot_v = 0
                for w, v in items:
                    tot_w += w
                    tot_v += v
                if tot_w <= W:
                    return free_v + tot_v, pos
    if n <= 30:
        # Cheapest exact method by calibrated cost: SWAR cap-DP runs
        # ~20M+ cells/s, value-DP ~10M cells/s, MITM ~1.3M subsets/s.
        # Compare all eligible methods against each other, not one by one.
        c_cap = n * W
        c_val = n * tot_v
        c_mitm = (1 << (n // 2)) + (1 << (n - n // 2))
        t_cap = c_cap / 20000000.0 if c_cap <= 2000000 else 1e30
        t_val = c_val / 10000000.0 if c_val <= 2000000 else 1e30
        t_mitm = c_mitm / 1300000.0
        if t_cap <= t_val and t_cap <= t_mitm:
            return free_v + _cap_dp(n, W, items), pos
        if t_val <= t_mitm:
            return free_v + _val_dp(n, tot_v, W, items), pos
        return free_v + _mitm(n, W, items), pos
    c_cap = n * W
    c_val = n * tot_v
    if c_cap <= 2000000 and c_cap / 20000000.0 <= c_val / 10000000.0:
        return free_v + _cap_dp(n, W, items), pos
    if c_val <= 2000000:
        return free_v + _val_dp(n, tot_v, W, items), pos
    if c_cap <= 2000000:
        return free_v + _cap_dp(n, W, items), pos
    return free_v + _pareto(n, W, items), pos


def main():
    in_dir = "/input"
    names = os.listdir(in_dir)
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    flat = list(map(int, data.split()))
    t = flat[0]
    pos = 1
    out = []
    for _ in range(t):
        N = flat[pos]
        W = flat[pos + 1]
        pos += 2
        ans, pos = _solve_case(N, W, flat, pos)
        out.append(str(ans))
    os.makedirs("/output", exist_ok=True)
    stem = name[:-3] if name.endswith(".in") else name
    with open(os.path.join("/output", stem + ".out"), "w") as f:
        f.write("\n".join(out))
        f.write("\n")


if __name__ == "__main__":
    main()
