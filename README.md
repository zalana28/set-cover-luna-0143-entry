# set-cover-luna-0143-entry
[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/zalana28/set-cover-luna-0143-entry/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/zalana28/set-cover-luna-0143-entry/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Exact minimum set cover in pure Python (standard library only), solved with bitmask branch-and-bound: MRV branching on the uncovered element with the fewest covering sets, a packing lower bound, dominated-set removal, and a transposition table.

## Problem

Input: `T` test cases. Each case gives `U M`, then `M` lines
`k e1 .. ek` describing subsets of `{0, ..., U-1}`
(`U <= 40`, `M <= 64`, `T <= 64`).
Output, one per line: the minimum number of subsets whose union is
the whole universe, or `-1` when no cover exists. The optimum is
exact; speed is what is being benchmarked.

## Run

```sh
python3 main.py < input.txt
```

Example input:

```
2
5 4
3 0 1 2
2 2 3
2 3 4
3 0 2 4
4 3
2 0 1
2 1 2
1 0
```

Output:

```
2
-1
```
