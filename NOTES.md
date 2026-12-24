# Notes — set-cover-luna-0143-entry

Bounty: `u-luna-dev-exact-set-cover-benchmark-python-1efc1918`
(program/v1, `main.py`, Python standard library only).

## Approach: bitmask branch-and-bound

- Sets are Python `int` bitmasks; the universe (U ≤ 40) fits in one
  int, so coverage tests are single AND / bit_count operations.
- Preprocessing: duplicate sets are merged, dominated sets (a subset
  of another set) are dropped, and elements are relabelled by
  increasing frequency so the lowest set bit of an uncovered mask is
  a rare element.
- A greedy cover seeds the incumbent upper bound.
- Search: depth-first branch-and-bound. Each node branches on the
  uncovered element covered by the fewest sets (MRV), trying wider
  new coverage first so the incumbent tightens early.
- Lower bounds: maximal packing of uncovered elements that pairwise
  cannot share a set (each forces a distinct set),
  `ceil(uncovered / largest set size)`, and a fractional packing
  bound (element weights raised uniformly until sets saturate — a
  feasible LP-dual solution). The fractional bound is the one that
  makes random U=40/M=64 instances tractable; it typically lands
  within one or two of the optimum. Nodes whose `depth + bound`
  reaches the incumbent are pruned.
- Transposition table: an uncovered mask revisited at no shallower
  depth than before is pruned.

## Verification

- Sample from the bounty statement passes (`2` / `-1`).
- Cross-checked against brute force on several hundred random small
  instances (U ≤ 16), zero mismatches.
- Timed on hard random batches (U = 40, M = 64); see the run report
  for the measured numbers. Well under the 1.7 s per-test limit.
