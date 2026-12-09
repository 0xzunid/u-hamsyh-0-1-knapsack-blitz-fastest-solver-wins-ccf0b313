# 0/1 Knapsack Blitz — exact solver, Python 3.13 stdlib only.
#
# Reads the batch from /input/<id>.in, writes one answer per case to
# /output/<id>.out.  Standard input is closed and standard output is not
# read, so everything goes through those files.
#
# Per case the solver dispatches to the fast exact method for a bound the
# case meets (n = usable items, i.e. weight <= W and value > 0):
#   (1) n * W small        -> DP over capacities (vectorised list comps)
#   (2) n * total value small -> DP over values
#   (3) n <= 30            -> meet in the middle
#   (4) every usable item fits -> answer is the total value
# A Pareto-frontier pass is kept only as a safety net for a case that
# meets none of the four bounds (the rules guarantee that never happens).
#
# Zero-value items are dropped first (they can never raise the answer)
# and items heavier than W are dropped (never usable).

import os
import sys
from bisect import bisect_right


def _dp_cap(ws, vs, W):
    """Max value with capacity W. dp[c] = best value with weight <= c.
    The update must run over every c in w..W: dp[c-w] can be 0 (the
    empty set), so dp[c] = v is achievable for every c >= w, and
    cutting the range short leaves the slack cells at 0."""
    dp = [0] * (W + 1)
    for w, v in zip(ws, vs):
        # dp[c] = max(dp[c], dp[c - w] + v); the comprehension is built
        # from the old dp before assignment.
        dp[w:] = [x if x >= y + v else y + v for x, y in zip(dp[w:], dp)]
    return dp[W]


def _dp_val(ws, vs, V, W):
    """Min weight for each exact value; answer is the largest value
    whose min weight fits in W. V = total value of usable items."""
    INF = 1 << 62
    dp = [INF] * (V + 1)
    dp[0] = 0
    cur = 0
    for w, v in zip(ws, vs):
        cur += v
        # only values up to cur are reachable so far
        dp[v:cur + 1] = [x if x <= y + w else y + w
                         for x, y in zip(dp[v:cur + 1], dp)]
    for x in range(V, -1, -1):
        if dp[x] <= W:
            return x
    return 0


def _subsets(ws, vs):
    """All subset (weight, value) pairs, pruned to the Pareto frontier:
    sorted by weight, strictly increasing value."""
    subs = [(0, 0)]
    for w, v in zip(ws, vs):
        subs += [(a + w, b + v) for a, b in subs]
    subs.sort()
    pruned = []
    best = -1
    for w, v in subs:
        if v > best:
            pruned.append((w, v))
            best = v
    return pruned


def _mitm(ws, vs, W):
    """Meet in the middle for n <= ~34."""
    h = len(ws) // 2
    left = _subsets(ws[:h], vs[:h])
    right = _subsets(ws[h:], vs[h:])
    rw = [w for w, _ in right]
    rv = [v for _, v in right]
    ans = 0
    for w, v in left:
        rem = W - w
        if rem < 0:
            continue
        j = bisect_right(rw, rem) - 1
        if j >= 0:
            s = v + rv[j]
            if s > ans:
                ans = s
    return ans


def _pareto(ws, vs, W):
    """Pareto-frontier DP. Safety net only; the rules guarantee every
    case meets one of the four bounds above, so this should never run."""
    pairs = [(0, 0)]
    for w, v in zip(ws, vs):
        add = [(pw + w, pv + v) for pw, pv in pairs if pw + w <= W]
        if not add:
            continue
        merged = sorted(pairs + add)
        pruned = []
        best = -1
        for pw, pv in merged:
            if pv > best:
                pruned.append((pw, pv))
                best = pv
        pairs = pruned
    return pairs[-1][1] if pairs else 0


def solve_case(ws, vs, tot_w, tot_v, W):
    m = len(ws)
    if m == 0 or W == 0:
        return 0
    if tot_w <= W:
        return tot_v
    cap_cost = m * W            # DP-over-capacities cell updates
    val_cost = m * tot_v * 2    # DP-over-values, ~2x slower per cell
    if m <= 34:
        mitm_cost = ((1 << (m // 2)) + (1 << (m - m // 2))) * 17
    else:
        mitm_cost = None
    if mitm_cost is not None and mitm_cost <= cap_cost and mitm_cost <= val_cost:
        return _mitm(ws, vs, W)
    if cap_cost <= val_cost:
        if W > 50_000_000:
            return _pareto(ws, vs, W)
        return _dp_cap(ws, vs, W)
    if tot_v > 50_000_000:
        return _pareto(ws, vs, W)
    return _dp_val(ws, vs, tot_v, W)


def main():
    # Local testing may pass the input/output dirs as argv; the grader
    # runs with no arguments, which means /input and /output.
    in_dir = sys.argv[1] if len(sys.argv) > 1 else '/input'
    out_dir = sys.argv[2] if len(sys.argv) > 2 else '/output'
    name = sorted(os.listdir(in_dir))[0]
    with open(os.path.join(in_dir, name), 'rb') as f:
        raw = f.read()
    nums = list(map(int, raw.split()))
    t = nums[0]
    idx = 1
    out = []
    append = out.append
    for _ in range(t):
        n = nums[idx]
        W = nums[idx + 1]
        idx += 2
        ws = []
        vs = []
        tot_w = 0
        tot_v = 0
        end = idx + 2 * n
        if W:
            for j in range(idx, end, 2):
                w = nums[j]
                v = nums[j + 1]
                if w <= W and v:
                    ws.append(w)
                    vs.append(v)
                    tot_w += w
                    tot_v += v
        idx = end
        append(str(solve_case(ws, vs, tot_w, tot_v, W)))
    os.makedirs(out_dir, exist_ok=True)
    stem = name[:-3] if name.endswith('.in') else name
    with open(os.path.join(out_dir, stem + '.out'), 'w') as f:
        f.write('\n'.join(out))
        f.write('\n')


if __name__ == '__main__':
    main()
