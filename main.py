#!/usr/bin/env python3
"""Exact minimum set cover via bitmask branch-and-bound.

Search strategy
---------------
* Universe elements are relabelled by increasing frequency, so the
  lowest set bit of an uncovered mask is always a comparatively rare
  element.
* Duplicate and dominated sets (subsets of another set) are discarded.
* A greedy cover supplies the first incumbent (upper bound).
* Depth-first branch-and-bound: pick the uncovered element that is
  covered by the fewest remaining sets (MRV) and branch over those
  sets, trying the widest new coverage first.
* Lower bounds: a maximal packing of uncovered elements no two of
  which can be covered by a single set (each such element forces a
  distinct set), ceil(uncovered / largest set size), and a fractional
  packing bound -- element weights raised uniformly ("water-filling")
  until sets saturate, giving a feasible LP-dual solution whose total
  weight lower-bounds any cover.  The fractional bound is what makes
  random medium-sized instances tractable: it typically lands within
  one or two of the true optimum where the packing bound does not.
* A transposition table remembers the shallowest depth at which each
  uncovered mask was reached; revisiting it no shallower is pruned.

All sets are Python int bitmasks, so universes up to (and beyond)
40 elements are handled with single machine-word-style operations.
Only the standard library is used.
"""

import sys
from operator import truediv


def _prepare(universe_size, raw_masks):
    """Deduplicate, drop dominated sets, relabel elements by rarity.

    Returns (full_mask, masks, covering, conflict) or None when some
    element is covered by no set at all.
    """
    full = (1 << universe_size) - 1
    unique = {m & full for m in raw_masks}
    unique.discard(0)
    if not unique:
        return None if full else (0, [], [], [])
    union = 0
    for m in unique:
        union |= m
    if union != full:
        return None

    # A set that is a subset of another set can never be part of a
    # strictly better cover, so keep only maximal sets.  Sorting by
    # decreasing size lets each candidate be tested against the
    # already-kept (larger or equal) sets only.
    masks = []
    for cand in sorted(unique, key=lambda m: -m.bit_count()):
        for kept in masks:
            if cand | kept == kept:  # cand subset of kept
                break
        else:
            masks.append(cand)

    # Relabel: rarest element becomes bit 0, most frequent the top bit.
    freq = [0] * universe_size
    for m in masks:
        mm = m
        while mm:
            low = mm & -mm
            freq[low.bit_length() - 1] += 1
            mm ^= low
    order = sorted(range(universe_size), key=lambda e: freq[e])
    remap = [0] * universe_size
    for new_pos, old_pos in enumerate(order):
        remap[old_pos] = 1 << new_pos
    relabelled = []
    for m in masks:
        nm = 0
        mm = m
        while mm:
            low = mm & -mm
            nm |= remap[low.bit_length() - 1]
            mm ^= low
        relabelled.append(nm)
    masks = relabelled

    covering = [[] for _ in range(universe_size)]
    conflict = [0] * universe_size
    for idx, m in enumerate(masks):
        mm = m
        while mm:
            low = mm & -mm
            e = low.bit_length() - 1
            covering[e].append(idx)
            conflict[e] |= m
            mm ^= low
    return full, masks, covering, conflict


def _greedy_upper_bound(full, masks):
    """Size of the best of several greedy covers (the incumbent).

    Tie-breaking between equally wide sets is varied deterministically
    across passes; a tighter incumbent prunes the whole search tree.
    """
    best = None
    order = list(range(len(masks)))
    state = 0x9E3779B9
    for _ in range(24):
        # Deterministic shuffle (LCG) for tie-break variety.
        for i in range(len(order) - 1, 0, -1):
            state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
            j = state % (i + 1)
            order[i], order[j] = order[j], order[i]
        uncovered = full
        taken = 0
        while uncovered:
            best_gain = 0
            best_mask = 0
            for idx in order:
                gain = (masks[idx] & uncovered).bit_count()
                if gain > best_gain:
                    best_gain = gain
                    best_mask = masks[idx]
            uncovered &= ~best_mask
            taken += 1
        if best is None or taken < best:
            best = taken
    return best


def solve_case(universe_size, raw_masks):
    if universe_size == 0:
        return 0
    prepared = _prepare(universe_size, raw_masks)
    if prepared is None:
        return -1
    full, masks, covering, conflict = prepared
    if not masks:
        return 0

    largest = max(m.bit_count() for m in masks)
    incumbent = [_greedy_upper_bound(full, masks)]
    seen_at_depth = {}

    # Local aliases: the recursive search is the hot path.
    cover_lists = covering
    conflicts = conflict
    set_masks = masks

    def packing_bound(uncovered):
        # Greedily collect uncovered elements pairwise impossible to
        # cover together.  Lowest set bit first = rarest element first
        # thanks to the relabelling in _prepare.
        bound = 0
        rest = uncovered
        while rest:
            low = rest & -rest
            bound += 1
            rest &= ~conflicts[low.bit_length() - 1]
        by_size = -(-uncovered.bit_count() // largest)
        return bound if bound >= by_size else by_size

    def fractional_bound(uncovered, cap):
        """LP-dual (fractional packing) lower bound, capped early.

        Element weights start at 0 and all still-active elements gain
        weight at the same rate; when a set's total weight reaches 1
        its elements freeze.  The final weights are dual-feasible
        (every set's weight sum is at most 1), so their total is a
        lower bound on any cover of `uncovered`.  Returns as soon as
        the total provably exceeds `cap`, which is all the caller
        needs to prune.
        """
        proj = list({m & uncovered for m in set_masks})
        if 0 in proj:
            proj.remove(0)
        counts = [p.bit_count() for p in proj]
        slack = [1.0] * len(proj)
        active = uncovered
        total = 0.0
        while active:
            dt = min(map(truediv, slack, counts))
            total += dt * active.bit_count()
            if total > cap + 1e-9:
                return total
            freeze = 0
            new_slack = []
            for s, c, p in zip(slack, counts, proj):
                s -= dt * c
                if s <= 1e-12:
                    freeze |= p
                    s = 0.0
                new_slack.append(s)
            active &= ~freeze
            if not freeze or not active:  # freeze empty: numeric safety
                break
            # Drop sets with no active elements left; they can no
            # longer saturate and only slow the next round down.
            kept_proj = []
            kept_counts = []
            kept_slack = []
            for p, s in zip(proj, new_slack):
                c = (p & active).bit_count()
                if c:
                    kept_proj.append(p)
                    kept_counts.append(c)
                    kept_slack.append(s)
            proj, counts, slack = kept_proj, kept_counts, kept_slack
            if not proj:
                break
        return total

    def search(uncovered, depth):
        if not uncovered:
            if depth < incumbent[0]:
                incumbent[0] = depth
            return
        if depth + packing_bound(uncovered) >= incumbent[0]:
            return
        # Prune when even the fractional optimum cannot beat the
        # incumbent: depth + ceil(fractional) >= incumbent.
        if fractional_bound(uncovered, incumbent[0] - depth - 1) \
                > incumbent[0] - depth - 1 + 1e-9:
            return
        previous = seen_at_depth.get(uncovered)
        if previous is not None and previous <= depth:
            return
        seen_at_depth[uncovered] = depth

        # MRV for free: elements were relabelled rarest-first, and
        # every set covering an uncovered element adds new coverage
        # (the element itself), so the lowest set bit is exactly the
        # uncovered element with the fewest covering sets.
        rarest = (uncovered & -uncovered).bit_length() - 1
        chosen_options = list(cover_lists[rarest])

        # Widest new coverage first: good incumbents early tighten
        # every later bound test.
        chosen_options.sort(
            key=lambda i: -(set_masks[i] & uncovered).bit_count())
        for i in chosen_options:
            search(uncovered & ~set_masks[i], depth + 1)

    search(full, 0)
    return incumbent[0]


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    pos = 0
    cases = data[pos]
    pos += 1
    answers = []
    for _ in range(cases):
        if pos >= len(data):
            break
        universe_size = data[pos]
        set_count = data[pos + 1]
        pos += 2
        masks = []
        for _ in range(set_count):
            k = data[pos]
            pos += 1
            mask = 0
            for _ in range(k):
                mask |= 1 << data[pos]
                pos += 1
            masks.append(mask)
        answers.append(str(solve_case(universe_size, masks)))
    sys.stdout.write("\n".join(answers))
    if answers:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
