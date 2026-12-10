# 0/1 Knapsack Blitz: Fastest Solver Wins

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/lixiong8703/knapsack-blitz/rank.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/lixiong8703/knapsack-blitz/reward.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack solver in Python 3.13, standard library only. It reads
one batch from `/input/<id>.in` and writes one optimal answer per case to
`/output/<id>.out`. (The program never prints answers to stdout; stdin is
closed by the harness, so a print-only solver would score zero.)

## How each case is solved (exact — no approximation anywhere)

1. Throw away items that can never be picked: heavier than the capacity, or
   worth zero.
2. If everything that survives fits, the answer is just the sum of values.
3. Squeeze out duplicates exactly: for a single weight only the best
   `floor(cap / weight)` values can ever be used; for a single value only
   the lightest `floor(cap / lightest weight)` items can ever be used. Both
   cuts are provably safe — no optimal solution can take more of one
   weight or value than that.
4. Run the cheapest exact engine for what is left:
   - **Capacity DP** when `n × cap ≤ 2,000,000` — the inner loop is a list
     comprehension, so each cell costs C speed.
   - **Value DP** when `n × total value ≤ 2,000,000` — lightest weight per
     value, same C-speed loop.
   - **Meet in the middle** when `n ≤ 30` — nondominated-pair lists per half,
     joined with a binary search.
   - **Pareto frontier** as a defensive fallback (unreachable under the kit's
     four-bound guarantee).

## Cost

A case costs at most about 1.2M cells in the largest DP the kit allows, plus
one `map(int, data.split())` parse of the whole batch. No per-item Python
loop sits in any hot path; every DP inner loop is a list comprehension.

## Run

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
```

## Verification

- The 4 public examples match the kit references byte for byte
  (`ex1-brief`, `ex2-brief`, `ex3-edges`, `p1-practice`).
- A self-built suite harder than the practice set — N=0, W=0, all-overweight,
  exact fit, zero values, greedy traps, re-take traps, W=10^18, N=20,000,
  MITM n=26/28/30 — checks out against brute force / small-N DP oracles.
- Running the same input twice gives byte-identical outputs.
