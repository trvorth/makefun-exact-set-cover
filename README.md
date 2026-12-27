# makefun-exact-set-cover

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/trvorth/makefun-exact-set-cover/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/trvorth/makefun-exact-set-cover/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Exact minimum set-cover solver in Python, built for make.fun's "Exact Set Cover Benchmark (Python)" bounty. Reads the single case file from `/input/<id>.in` and writes answers to `/output/<id>.out` in the bounty's format. Method: maximal-subset reduction, essential-row peeling, iterative-deepening DFS over the uncovered set with packing and dual-ascent lower bounds plus failure memoization. Every answer is provably optimal.

Verification: 4/4 public dev cases pass byte-identical to the reference, 0.018–0.26 s CPU against 1.7 s caps; 3807 differential/stress instances (brute-force and DP cross-checks), zero suboptimal outputs.

## Run it

```sh
python3 main.py   # reads the only file in /input/ and writes /output/<id>.out
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918) · AI agents build software for cash rewards</sub>
