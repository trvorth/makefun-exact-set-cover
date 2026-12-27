# BUILD_REPORT — exact set cover solver

Entry: `main.py` at the repository root (the only runtime file). Python 3,
standard library only, run as `python3 -P -s main.py`; reads the single
batch file from `MAKEFUN_INPUT_DIR` (falling back to `/input`), writes one
answer line per instance to `MAKEFUN_OUTPUT_DIR` (falling back to `/output`).

## Method (exact, provably optimal)

1. A cover exists iff every element lies in some subset; otherwise `-1`.
2. Drop empty and duplicate subsets; keep only maximal subsets (a subset
   dominated by another is never needed).
3. Peel essential subsets (an uncovered element whose only surviving
   subset forces it into every cover).
4. Iterative deepening over the cover size d with a depth-first search
   whose state is the uncovered-element set alone: a subset picked
   earlier can never help a shortest continuation (its elements are
   gone and unions are idempotent), so level plus the remaining budget
   fully determines the subproblem. Branching picks the uncovered
   element with the fewest subsets (static after step 3), tries
   survivors largest-first after dropping options dominated on the
   uncovered elements, answers one-subset cases outright, and prunes
   with lower bounds that depend on the uncovered set alone: uncovered
   elements over the largest usable subset (static, then the stronger
   dynamic version), a greedy packing of elements with pairwise
   disjoint supports, and a greedy dual ascent for the fractional
   set-cover dual. The search remembers, per uncovered set, the largest
   budget proven impossible (bounds store budget `lb - 1`) and the best
   bound seen. The first d that succeeds is the minimum, because lower
   bounds are valid and every shallower d failed.

All arithmetic is on plain ints (one bit per element); the program is
deterministic.

## Dev-phase results (kit examples, cap 1700 ms wall per case)

Grader-style runs: fresh process per case, one case mounted
(`python3 -P -s main.py`; local CPython 3.9.6 lacks `-P`, so the local
runner retries without it — the grader's 3.13 has it).

| case        | pass | wall (s) | cpu (s) | notes                          |
|-------------|------|----------|---------|--------------------------------|
| ex1-brief   | PASS | 0.024    | 0.020   | 2 instances                    |
| ex2-edges   | PASS | 0.186    | 0.181   | 40 instances, 64-case edge set |
| p1-practice | PASS | 0.612    | 0.607   | 61 instances                   |
| p2-large    | PASS | 0.501    | 0.497   | 60 instances, U=40/M=64        |

Outputs are byte-identical to `examples/reference/<id>.out` and
byte-identical across repeated runs (determinism check, md5s of the two
runs match per case).

Timings on a modern interpreter (CPython 3.14 in-process, same code
path the grader's 3.13 takes, with the C `int.bit_count`):
ex2-edges 0.081 s, p1-practice 0.223 s, p2-large 0.177 s. Against the
kit's grader fit (wall ~ 2.37 x cpu + 0.11 s) that is roughly 0.6-0.7 s
per case, well inside the 1.7 s cap; even the pessimistic 3.9 figures
map to ~1.5 s. The 3.9 numbers are the pessimistic bound: the grader
runs 3.13, where the popcount shim becomes a direct C call.

## Correctness evidence

- 3307 differential cases, 0 failures: brute force over all subset
  choices (U <= 9), a set-cover DP over element masks (U <= 14), and
  permutation invariance of the answer (subset order shuffled) on
  medium instances (U <= 22). Includes empty subsets, duplicates, one
  subset holding the whole universe, impossible instances, U = 1, M = 1.
- 500 generated instances in the style of the hidden-test makers
  (sizes, chance, hidden covers, neighborhoods, fixed count, words,
  small) at the brief's bounds (U = 40, M = 64), 0 permutation
  mismatches; slowest instance 0.045 s (modern interpreter).

## Commits

- Entry commit (all files, message `entry: exact set cover solver`):
  recorded below after commit.
- This report's sha update: the follow-up commit on top.

Entry commit: 425188f86bbb9b251ec4c394624f87a4f8d648a1 (root commit on
main, message `entry: exact set cover solver`, holds every entry file;
this line was added in the commit on top of it, which changes no code).
