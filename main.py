# Exact minimum set cover solver (make.fun entry).
# Reads the single batch file mounted at MAKEFUN_INPUT_DIR (or /input),
# writes one answer line per instance to MAKEFUN_OUTPUT_DIR (or /output).
#
# Method, per instance:
#   1. drop empty and duplicate subsets; a cover exists iff every element
#      lies in some subset, otherwise the answer is -1;
#   2. keep only maximal subsets (a subset dominated by another is never
#      needed: any cover using it can swap in the superset);
#   3. peel essential subsets (an uncovered element whose only surviving
#      subset is m forces m into every cover);
#   4. iterative deepening over the cover size d: a depth-first search
#      over the uncovered-element set only.  A path of k picks is a
#      sequence of subsets; since a union is idempotent, a subset that
#      already appeared adds nothing and is never needed on a shortest
#      path, so the state is just the set of elements still uncovered
#      plus the number of picks made.  The search branches on the
#      uncovered element with the fewest subsets (static after step 3),
#      tries those subsets largest-first for the uncovered elements,
#      drops options dominated on them, prunes with lower bounds that
#      depend on the uncovered set alone (elements over the largest
#      subset, a greedy packing of elements with pairwise-disjoint
#      supports, a greedy dual ascent for the fractional dual), and
#      remembers, per uncovered set, the largest budget proven
#      impossible and the best lower bound seen.
#      The first d that succeeds is the minimum.
# All arithmetic is on plain ints (one bit per element), so it is exact
# and deterministic.

import math
import os
import sys

# Popcount as a plain C call on Python 3.10+ (no wrapper frame); the
# grader runs 3.13, the string fallback keeps older interpreters working.
if hasattr(int, "bit_count"):
    _pc = int.bit_count
else:
    def _pc(x):
        return bin(x).count("1")


def solve(U, subs):
    """Return the minimum number of subsets covering U elements, or -1."""
    full = (1 << U) - 1
    uniq = set(subs)
    uniq.discard(0)
    acc = 0
    for m in uniq:
        acc |= m
    if acc != full:
        return -1

    # Keep only maximal subsets (an antichain).
    lst = sorted(uniq, key=lambda m: -_pc(m))
    keep = []
    for m in lst:
        dominated = False
        for k in keep:
            if m & ~k == 0:
                dominated = True
                break
        if not dominated:
            keep.append(m)

    # Peel essential subsets: an element not covered yet whose only
    # surviving subset is m forces m into every cover.
    forced = 0
    covered = 0
    while True:
        unc = full & ~covered
        if not unc:
            return forced
        cnt = {}
        for m in keep:
            mm = m & unc
            while mm:
                b = mm & -mm
                cnt[b.bit_length() - 1] = cnt.get(b.bit_length() - 1, 0) + 1
                mm ^= b
        need = set()
        for e, c in cnt.items():
            if c == 1:
                for i, m in enumerate(keep):
                    if m >> e & 1:
                        need.add(i)
                        break
        if not need:
            break
        for i in need:
            covered |= keep[i]
        forced += len(need)
        keep = [m for i, m in enumerate(keep) if i not in need]

    n = len(keep)
    if n == 0:
        return forced  # unc was empty, else the pool could not cover it
    unc0 = full & ~covered

    subm = keep
    nsubm = [full & ~m for m in subm]
    # For each element: the subsets holding it (its support), largest
    # subset first, and the bitmask of them.
    covermasks = [0] * U
    cover_lists = [()] * U
    bysize = sorted(range(n), key=lambda i: -_pc(subm[i]))
    for e in range(U):
        cm = 0
        for i in range(n):
            if subm[i] >> e & 1:
                cm |= 1 << i
        covermasks[e] = cm
        cover_lists[e] = tuple(i for i in bysize if subm[i] >> e & 1)
    # Elements by support size, smallest first: the first one still
    # uncovered is the branching element (fewest options).
    static_order = sorted(range(U), key=lambda e: _pc(covermasks[e]))
    max_pc = max(_pc(m) for m in subm)
    # Subsets by size, largest first: the dynamic max-coverage loop
    # stops once the running maximum reaches the remaining sizes.
    skyline = sorted(((_pc(m), m) for m in subm), reverse=True)
    pc = _pc

    def packing(unc, cap):
        # Greedy set of uncovered elements whose supports are pairwise
        # disjoint: each future subset covers at most one of them, so
        # they give a lower bound.  Stops as soon as the bound passes
        # `cap`; the count above it is all the caller prunes with.
        acc = 0
        c = 0
        for e in static_order:
            if unc >> e & 1:
                s = covermasks[e]
                if not (s & acc):
                    acc |= s
                    c += 1
                    if c > cap:
                        return c
        return c

    def dual_lb(unc, order, cap):
        # Greedy dual ascent for the fractional set-cover dual: give
        # each uncovered element a weight y_e >= 0 so that every subset
        # holds y-weight at most 1; then ceil(sum(y)) is a valid lower
        # bound (the integral minimum is an integer above the fractional
        # optimum, and any feasible dual is below that).  Elements are
        # raised to their tightest constraint, most constrained
        # elements first.  Stops as soon as the bound passes `cap`.
        ssum = [0.0] * n
        total = 0.0
        for e in order:
            if unc >> e & 1:
                sup = covermasks[e]
                # The rise is capped by the tightest constraint, the
                # subset whose y-sum is already the largest.
                t = 0.0
                sv = sup
                while sv:
                    b = sv & -sv
                    sv ^= b
                    v = ssum[b.bit_length() - 1]
                    if v > t:
                        t = v
                t = 1.0 - t
                if t > 0.0:
                    total += t
                    if total - 1e-6 > cap:
                        return math.ceil(total - 1e-6)
                    sv = sup
                    while sv:
                        b = sv & -sv
                        sv ^= b
                        ssum[b.bit_length() - 1] += t
        return math.ceil(total - 1e-6)

    # Search memory, keyed by the uncovered set alone: the subproblem
    # "cover `unc` with at most s further subsets" does not depend on
    # the level, because a subset already picked never helps a shortest
    # continuation (its elements are gone, and a union is idempotent).
    # failmemo[unc] is the largest budget proven impossible; a bound
    # proving a minimum of lb further subsets stores lb - 1.  lbc[unc]
    # is the best lower bound seen for the set.
    failmemo = {}
    lbc = {}
    MEMO_CAP = 400000
    BIG = 1 << 60

    def dfs(unc0, need0,
            nsubm=nsubm, failmemo=failmemo, lbc=lbc, pc=_pc,
            static_order=static_order, cover_lists=cover_lists, subm=subm):
        # True iff at most need0 further subsets cover unc0.  Iterative
        # depth-first search: the pending stack holds (unc, need, kind)
        # frames, kind 0 = expand, kind 1 = finalize (every child of
        # this state failed, so record the failure).  Children are
        # pushed largest-first reversed so they pop in that order.
        pending = [(unc0, need0, 0)]
        pop = pending.pop
        push = pending.append
        while pending:
            unc, need, kind = pop()
            if kind:
                # All children of this state failed.
                if len(failmemo) < MEMO_CAP and need > failmemo.get(unc, -1):
                    failmemo[unc] = need
                continue
            if not unc:
                return True
            if need <= 0:
                continue
            if failmemo.get(unc, -1) >= need:
                continue
            rem = pc(unc)
            lb = lbc.get(unc, -1)
            if lb < 0:
                lb = -(-rem // max_pc)
                lbc[unc] = lb
            if lb <= need and rem > need:
                # The static bound did not prune, so pay for the
                # stronger dynamic one: the largest intersection of any
                # subset with the uncovered elements.  It also answers
                # the one-subset case outright.
                mp = 0
                for spc_i, m in skyline:
                    if spc_i <= mp:
                        break
                    p = pc(m & unc)
                    if p > mp:
                        if p >= rem:
                            return True  # one subset covers all left
                        mp = p
                lb2 = -(-rem // mp)
                if lb2 > lb:
                    lb = lb2
                    if lb2 > lbc.get(unc, -1):
                        lbc[unc] = lb2
            if lb < need:
                pk = packing(unc, need)
                if pk > lb:
                    lb = pk
                    lbc[unc] = pk
            if lb < need and rem >= 8:
                dl = dual_lb(unc, static_order, need)
                if dl > lb:
                    lb = dl
                    lbc[unc] = dl
            if lb > need:
                # No cover with fewer than lb further subsets exists.
                if len(failmemo) < MEMO_CAP and lb - 1 > failmemo.get(unc, -1):
                    failmemo[unc] = lb - 1
                continue
            # Branch element: the first still-uncovered element in
            # support order (the fewest subsets hold it).
            for e in static_order:
                if unc >> e & 1:
                    break
            # Largest first (good covers found early), then dominance:
            # drop option i when another option covers at least as much
            # of `unc` (equal coverage keeps the smaller index, so the
            # choice stays deterministic).  A cover using a dropped
            # option swaps to its dominator, so branching on the
            # survivors alone keeps the decision exact.
            dec = [(-pc(subm[i] & unc), i) for i in cover_lists[e]]
            dec.sort()
            opts = [i for _, i in dec]
            if len(opts) > 1:
                covs = [subm[i] & unc for i in opts]
                slim = []
                for a in range(len(opts)):
                    ca = covs[a]
                    dom = False
                    for b2 in range(len(opts)):
                        if b2 != a and ca & ~covs[b2] == 0:
                            if covs[b2] & ~ca or b2 < a:
                                dom = True
                                break
                    if not dom:
                        slim.append(opts[a])
                opts = slim
            if len(opts) == 1:
                # One survivor: some optimal decision path uses it.
                push((unc & nsubm[opts[0]], need - 1, 0))
                continue
            push((unc, need, 1))
            for i in reversed(opts):
                push((unc & nsubm[i], need - 1, 0))
        return False

    def greedy():
        # Greedy cover size: an upper bound to cap the deepening.
        unc = unc0
        used = 0
        c = 0
        while unc:
            bi = -1
            bc = 0
            for i in range(n):
                if not (used >> i) & 1:
                    p = pc(subm[i] & unc)
                    if p > bc:
                        bc = p
                        bi = i
            if bi < 0:
                return BIG
            unc &= nsubm[bi]
            used |= 1 << bi
            c += 1
        return c

    # Root lower bound on the subsets still to pick.  The dual ascent
    # runs a few times with different element orders; the best feasible
    # dual is the strongest of the bounds.
    rem0 = _pc(unc0)
    hi = greedy()
    pk = packing(unc0, hi)
    lb1 = -(-rem0 // max_pc)
    lo = max(lb1, pk)
    if lo < hi:
        desc_order = sorted(range(U), key=lambda e: -_pc(covermasks[e]))
        plain_order = list(range(U))
        # A few rounds of dual ascent in rotating element orders; the
        # best feasible dual found is the root lower bound.
        for r in range(3):
            best = lo
            for order in (static_order, desc_order, plain_order):
                dl = dual_lb(unc0, order, hi)
                if dl > best:
                    best = dl
                    if best >= hi:
                        break
            if best <= lo:
                break
            lo = best
            if lo >= hi:
                break
    if hi <= lo:
        return forced + hi
    d = lo
    while d < hi:
        if dfs(unc0, d):
            return forced + d
        d += 1
    return forced + hi


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    src = os.path.join(in_dir, names[0])
    with open(src, "rb") as fh:
        data = fh.read().decode("utf-8-sig")
    toks = data.split()
    pos = 0
    t = int(toks[pos]); pos += 1
    out = []
    for _ in range(t):
        u = int(toks[pos]); m = int(toks[pos + 1]); pos += 2
        subs = []
        for _ in range(m):
            k = int(toks[pos]); pos += 1
            mask = 0
            for _j in range(k):
                mask |= 1 << int(toks[pos]); pos += 1
            subs.append(mask)
        out.append(str(solve(u, subs)))
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, names[0][:-3] + ".out")
    body = ("\n".join(out) + "\n") if out else ""
    with open(dst, "wb") as fh:
        fh.write(body.encode("utf-8"))


if __name__ == "__main__":
    sys.setrecursionlimit(100000)
    main()
