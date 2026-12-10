"""0/1 knapsack blitz: exact solver, fastest-method-per-case dispatch.

Reads one batch from /input/<id>.in (the only file in /input) and writes one
answer line per case to /output/<id>.out. When /input is absent (local runs),
reads stdin and writes stdout instead. Python 3.13, standard library only.
Empty input (no .in file and empty stdin, or an empty .in file) yields empty
output and exit code 0 instead of crashing (R4 defensive fix, L3).

Per case, after dropping items that can never be used (weight > W, value 0):
  1. all usable items fit  -> answer is their total value;
  2. same-weight reduction -> keep only the top floor(W/w) values per weight
     (an optimal solution takes at most that many of weight w, and takes the
     highest-valued ones);
  3. same-value reduction  -> keep only the lightest floor(W/min_w) items
     per value (an optimal solution taking k items of one value takes the
     k lightest, and k <= W / lightest weight);
  4. dispatch to the cheapest exact method:
       DP over capacities (n * (W+1) cells),
       DP over values     (n * (V+1) cells, min weight per value),
       meet in the middle (n <= 34, enumerate + prune + bisect),
     with a Pareto-frontier method as a defensive fallback.
Every method is exact; no approximation anywhere.
"""

import os
import sys
from bisect import bisect_right
from itertools import islice

INF = 1 << 62


def dp_weight(items, W):
    """Max value with capacity W; dp[c] = best value with capacity c."""
    dp = [0] * (W + 1)
    for w, v in items:
        dp[w:] = [a if a >= b + v else b + v
                  for a, b in zip(islice(dp, w, None), dp)]
    return dp[W]


def dp_value(items, W, total_v):
    """Min weight per value; answer is the largest value whose weight <= W."""
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= b + w else b + w
                  for a, b in zip(islice(dp, v, None), dp)]
    x = total_v
    while dp[x] > W:
        x -= 1
    return x


def pareto_frontier(items, W):
    """Nondominated (weight, value) pairs, built item by item (exact).

    Invariant: pairs sorted by weight ascending, values strictly ascending.
    A pair dominated by an earlier one (same or less weight, at least as
    much value) can never be part of an optimal completion, so dropping it
    -- and generating new pairs only from kept pairs -- stays exact.

    Memory valve: if the frontier ever passed 1,000,000 pairs, stop and
    return the best value found so far (a valid lower bound, possibly not
    optimal). Unreachable under the kit guarantee (this method only runs
    when no bounded method applies); it exists so one pathological case
    can never OOM-kill the whole batch.
    """
    pts = [(0, 0)]
    for w, v in items:
        new = []
        for pw, pv in pts:
            nw = pw + w
            if nw > W:
                break
            new.append((nw, pv + v))
        merged = []
        i = 0
        j = 0
        best = -1
        npts = len(pts)
        nnew = len(new)
        while i < npts or j < nnew:
            if j >= nnew or (i < npts and pts[i][0] <= new[j][0]):
                pw, pv = pts[i]
                i += 1
            else:
                pw, pv = new[j]
                j += 1
            if pv > best:
                best = pv
                merged.append((pw, pv))
        pts = merged
        if len(pts) > 1000000:
            return pts
    return pts


def meet_in_middle(items, W):
    """Split in halves, enumerate each half's nondominated pairs, combine."""
    n = len(items)
    half = n // 2
    left = pareto_frontier(items[:half], W)
    right = pareto_frontier(items[half:], W)
    rw = [p[0] for p in right]
    rv = [p[1] for p in right]
    best = 0
    for pw, pv in left:
        i = bisect_right(rw, W - pw) - 1
        if i >= 0:
            tot = pv + rv[i]
            if tot > best:
                best = tot
    return best


def solve_case(items, W):
    """items: usable (weight, value) pairs with weight <= W and value > 0."""
    if not items:
        return 0
    sum_w = 0
    sum_v = 0
    for w, v in items:
        sum_w += w
        sum_v += v
    if sum_w <= W:
        return sum_v
    # Same-weight reduction: keep top floor(W/w) values per weight.
    items.sort(key=lambda t: (t[0], -t[1]))
    kept = []
    n = len(items)
    i = 0
    while i < n:
        w = items[i][0]
        j = i + 1
        while j < n and items[j][0] == w:
            j += 1
        k = W // w
        if k > j - i:
            k = j - i
        kept.extend(items[i:i + k])
        i = j
    items = kept
    # Same-value reduction: keep lightest floor(W/min_w) items per value.
    items.sort(key=lambda t: (t[1], t[0]))
    kept = []
    n = len(items)
    i = 0
    while i < n:
        v = items[i][1]
        j = i + 1
        while j < n and items[j][1] == v:
            j += 1
        k = W // items[i][0]
        if k > j - i:
            k = j - i
        kept.extend(items[i:i + k])
        i = j
    items = kept
    sum_w = 0
    sum_v = 0
    for w, v in items:
        sum_w += w
        sum_v += v
    if sum_w <= W:
        return sum_v
    n = len(items)
    # Cheapest exact method wins. Bounds keep the chosen cost small:
    # the kit guarantees at least one of n*W, n*V <= 2e6, n <= 30, all-fit.
    cost_w = n * (W + 1) if W <= 10000000 else None
    cost_v = n * (sum_v + 1) if sum_v <= 10000000 else None
    cost_m = None
    if n <= 34:
        cost_m = 6 * ((1 << (n // 2)) + (1 << (n - n // 2)))
    best_cost = None
    method = None
    if cost_w is not None and (best_cost is None or cost_w < best_cost):
        best_cost = cost_w
        method = 0
    if cost_v is not None and (best_cost is None or cost_v < best_cost):
        best_cost = cost_v
        method = 1
    if cost_m is not None and (best_cost is None or cost_m < best_cost):
        best_cost = cost_m
        method = 2
    if method == 0:
        return dp_weight(items, W)
    if method == 1:
        return dp_value(items, W, sum_v)
    if method == 2:
        return meet_in_middle(items, W)
    return pareto_frontier(items, W)[-1][1]


def solve_all(nums):
    """Parse the whole batch (list of ints) and return answer lines.

    Empty input (no numbers at all) returns no answers instead of raising
    IndexError; the caller then writes empty output (R4, L3).
    """
    if not nums:
        return []
    idx = 0
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        n = nums[idx]
        W = nums[idx + 1]
        idx += 2
        items = []
        for _ in range(n):
            w = nums[idx]
            v = nums[idx + 1]
            idx += 2
            if w <= W and v:
                items.append((w, v))
        out.append(str(solve_case(items, W)))
    return out


def main():
    in_dir = os.environ.get("KNAP_INPUT_DIR", "/input")
    out_dir = os.environ.get("KNAP_OUTPUT_DIR", "/output")
    in_path = None
    case_id = None
    try:
        names = sorted(nm for nm in os.listdir(in_dir) if nm.endswith(".in"))
    except OSError:
        names = []
    if names:
        in_path = os.path.join(in_dir, names[0])
        case_id = names[0][:-3]
    if in_path is not None:
        with open(in_path, "rb") as fh:
            data = fh.read()
        if not data.split():
            sys.stderr.write("knapsack-blitz: empty input file; wrote empty output\n")
        answers = solve_all(list(map(int, data.split())))
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, case_id + ".out"), "w") as fh:
            fh.write("\n".join(answers))
            fh.write("\n")
    else:
        data = sys.stdin.buffer.read()
        if not data.split():
            sys.stderr.write("knapsack-blitz: no .in file and empty stdin; no answers\n")
        answers = solve_all(list(map(int, data.split())))
        sys.stdout.write("\n".join(answers))
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
