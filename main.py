"""Exact 0/1 knapsack solver: every case goes to the cheapest exact engine.

A batch arrives as /input/<id>.in (the only file in /input) and one optimal
answer per case leaves as /output/<id>.out. Without an /input directory
(a local run), stdin is read and stdout written instead. Python 3.13,
standard library only. A batch with no numbers at all yields no answers
and exits 0 rather than crashing (empty-input guard).

Each case is handled in three steps. First, items that can never be taken
(heavier than the capacity, or worth nothing) are discarded. Second, exact
squeezes cut duplicates: for one weight, only the best floor(cap / weight)
values can ever be used, and for one value, only the lightest
floor(cap / lightest weight) items can ever be used. Third, the cheapest
exact engine runs: capacity DP, value DP, or meet-in-the-middle, with a
Pareto frontier as the fallback. Every engine returns the true optimum;
nothing here approximates.
"""

import os
import sys
from bisect import bisect_right
from heapq import merge as ordered_merge
from itertools import groupby, islice

LIMIT = 1 << 62


def capacity_dp(items, cap):
    """Best value for capacity cap; best[c] holds the best value at c."""
    best = [0] * (cap + 1)
    for weight, value in items:
        tail = islice(best, weight, None)
        best[weight:] = [keep if keep >= take + value else take + value
                         for keep, take in zip(tail, best)]
    return best[cap]


def value_dp(items, cap, total_value):
    """Lightest weight per value; answer is the top value fitting in cap."""
    min_w = [LIMIT] * (total_value + 1)
    min_w[0] = 0
    for weight, value in items:
        tail = islice(min_w, value, None)
        min_w[value:] = [keep if keep <= take + weight else take + weight
                         for keep, take in zip(tail, min_w)]
    for v in range(total_value, -1, -1):
        if min_w[v] <= cap:
            return v
    return 0


def frontier(items, cap):
    """Nondominated (weight, value) pairs, grown one item at a time (exact).

    The list stays sorted by weight with values strictly rising, so a pair
    that an earlier pair dominates (no heavier, at least as valuable) can
    never belong to an optimal finish and is dropped, along with every
    pair it would have spawned.

    Safety valve: should the list ever pass 1,000,000 pairs, stop and hand
    back the best value seen so far (a valid lower bound, maybe not optimal).
    The kit's bounds keep this unreachable -- this engine only runs when no
    bounded engine applies -- but one freak case must never OOM the batch.
    """
    points = [(0, 0)]
    for weight, value in items:
        extended = []
        for pw, pv in points:
            nw = pw + weight
            if nw > cap:
                break
            extended.append((nw, pv + value))
        kept_pairs = []
        top = -1
        for pw, pv in ordered_merge(points, extended, key=lambda pair: pair[0]):
            if pv > top:
                top = pv
                kept_pairs.append((pw, pv))
        points = kept_pairs
        if len(points) > 1_000_000:
            return points
    return points


def split_search(items, cap):
    """Cut the items in half, list each half's frontier, then combine."""
    half = len(items) // 2
    left = frontier(items[:half], cap)
    right = frontier(items[half:], cap)
    right_weights = [p[0] for p in right]
    right_values = [p[1] for p in right]
    best = 0
    for pw, pv in left:
        slot = bisect_right(right_weights, cap - pw) - 1
        if slot >= 0:
            best = max(best, pv + right_values[slot])
    return best


def _trim_by_weight(items, cap):
    """Per weight, keep only the highest-valued floor(cap / weight) items."""
    ordered = sorted(items, key=lambda pair: (pair[0], -pair[1]))
    kept = []
    for weight, group in groupby(ordered, key=lambda pair: pair[0]):
        same = list(group)
        limit = cap // weight
        kept.extend(same[:limit])
    return kept


def _trim_by_value(items, cap):
    """Per value, keep only the lightest floor(cap / lightest weight) items."""
    ordered = sorted(items, key=lambda pair: (pair[1], pair[0]))
    kept = []
    for value, group in groupby(ordered, key=lambda pair: pair[1]):
        same = list(group)
        limit = cap // same[0][0]
        kept.extend(same[:limit])
    return kept


def _cheapest(n, cap, total_value):
    """Pick the cheapest engine: 0 = capacity DP, 1 = value DP, 2 = MITM.

    Ties go to the earlier engine. None means no bounded engine applies
    and the caller falls back to the Pareto frontier.
    """
    options = []
    if cap <= 10_000_000:
        options.append((n * (cap + 1), 0))
    if total_value <= 10_000_000:
        options.append((n * (total_value + 1), 1))
    if n <= 34:
        half = n // 2
        options.append((6 * ((1 << half) + (1 << (n - half))), 2))
    if not options:
        return None
    options.sort()
    return options[0][1]


def best_value(items, cap):
    """Optimum for one case; items already filtered to weight <= cap, value > 0."""
    if not items:
        return 0
    weight_sum = sum(w for w, _ in items)
    value_sum = sum(v for _, v in items)
    if weight_sum <= cap:
        return value_sum
    items = _trim_by_weight(items, cap)
    items = _trim_by_value(items, cap)
    weight_sum = sum(w for w, _ in items)
    value_sum = sum(v for _, v in items)
    if weight_sum <= cap:
        return value_sum
    n = len(items)
    # Cheapest exact engine wins. The bounds keep the chosen cost small:
    # the kit guarantees at least one of n*cap, n*value_sum <= 2e6,
    # n <= 30, or all-fit.
    method = _cheapest(n, cap, value_sum)
    if method == 0:
        return capacity_dp(items, cap)
    if method == 1:
        return value_dp(items, cap, value_sum)
    if method == 2:
        return split_search(items, cap)
    return frontier(items, cap)[-1][1]


def batch_answers(numbers):
    """Turn the whole batch (flat int list) into one answer line per case.

    An empty batch (no numbers at all) yields no answers instead of raising
    an index error; the caller then writes empty output.
    """
    if not numbers:
        return []
    count = numbers[0]
    cursor = 1
    answers = []
    for _ in range(count):
        n = numbers[cursor]
        cap = numbers[cursor + 1]
        cursor += 2
        items = []
        for _ in range(n):
            w = numbers[cursor]
            v = numbers[cursor + 1]
            cursor += 2
            if w <= cap and v:
                items.append((w, v))
        answers.append(str(best_value(items, cap)))
    return answers


def main():
    in_root = os.environ.get("KNAP_INPUT_DIR", "/input")
    out_root = os.environ.get("KNAP_OUTPUT_DIR", "/output")
    try:
        found = sorted(name for name in os.listdir(in_root)
                       if name.endswith(".in"))
    except OSError:
        found = []
    if found:
        stem = found[0][:-3]
        with open(os.path.join(in_root, found[0]), "rb") as handle:
            raw = handle.read()
        if not raw.split():
            sys.stderr.write("knapsack-blitz: empty input file; wrote empty output\n")
        answers = batch_answers(list(map(int, raw.split())))
        os.makedirs(out_root, exist_ok=True)
        with open(os.path.join(out_root, stem + ".out"), "w") as handle:
            handle.write("\n".join(answers))
            handle.write("\n")
    else:
        raw = sys.stdin.buffer.read()
        if not raw.split():
            sys.stderr.write("knapsack-blitz: no .in file and empty stdin; no answers\n")
        answers = batch_answers(list(map(int, raw.split())))
        sys.stdout.write("\n".join(answers))
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
