# 0/1 Knapsack Blitz: Fastest Solver Wins

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/lixiong8703/knapsack-blitz/rank.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/lixiong8703/knapsack-blitz/reward.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in Python 3.13, standard library only. Reads a batch
from `/input/<id>.in`, writes one optimal answer per case to `/output/<id>.out`
(stdin is closed, stdout is not read — the program never prints answers).

## Method (per case, exact — no approximation anywhere)

1. Drop items that can never be used (weight > W, value 0).
2. If all usable items fit, the answer is their total value.
3. Reduce: per weight keep only the top `floor(W/w)` values; per value keep
   only the lightest `floor(W/min_w)` items. Both reductions are exact: an
   optimal solution can never take more of one weight/value than that.
4. Dispatch to the cheapest exact method for the case:
   - **DP over capacities** when `n × W ≤ 2,000,000` — list-comprehension
     inner loop, C-speed per cell.
   - **DP over values** when `n × total value ≤ 2,000,000` — min weight per
     value, same C-speed loop.
   - **Meet in the middle** when `n ≤ 30` — nondominated-pair enumeration per
     half, combined with binary search.
   - **Pareto frontier** as a defensive fallback (unreachable under the kit's
     four-bound guarantee).

## Complexity

Per case the chosen method costs at most ~1.2M cells (the kit's largest DP),
plus one `map(int, data.split())` parse of the whole batch. No per-item
Python loop in any hot path; all DP inner loops run as list comprehensions.

## Run

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
```

## Verification

- All 4 public examples pass byte-for-byte against the kit references
  (`ex1-brief`, `ex2-brief`, `ex3-edges`, `p1-practice`).
- Self-built test set (harder than the practice set: N=0, W=0, all-overweight,
  exact fit, zero values, greedy trap, re-take trap, W=10^18, N=20,000,
  MITM n=26/28/30) verified against brute force / small-N DP oracles.
- Two runs over the same input produce byte-identical outputs.
