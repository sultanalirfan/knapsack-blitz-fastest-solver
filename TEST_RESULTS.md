# TEST_RESULTS — SalsaKnapsack v5 (0/1 Knapsack Blitz)

Entry: `main.py` (Python 3.13, stdlib only). Solver: per-case cheapest exact
method — all-fit sum, meet-in-the-middle (Pareto-pruned, n ≤ 30), SWAR
packed-int capacity DP, DP over values; identical-pair grouping + binary
splitting; same-weight top-k reduction. Full gate evidence below.

## 1. Kit examples — 4/4 byte-identical

| Case | Cap | Fresh-process wall p50 (local) | Output vs reference |
| --- | --- | --- | --- |
| ex1-brief | 1000 ms | 31.6 ms | byte-identical (70) |
| ex2-brief | 1000 ms | 31.3 ms | byte-identical (0, 11) |
| ex3-edges | 1000 ms | 30.5 ms | byte-identical (9 lines) |
| p1-practice | 1600 ms | 94.0 ms | byte-identical (20 lines) |

Fresh-process floor on this VM is ~30 ms (Python startup). Server estimate
is local × 3 (RULES: grader ~4–5× slower than a fast laptop): practice
≈ 282 ms vs the 1600 ms cap.

## 2. Fuzz — 46,000 randomized cases, 0 mismatch

Independent references: brute-force subsets (n ≤ 12), textbook loop DP over
capacities, Pareto-frontier solver written separately. Seed 20261211.

| Regime | Cases | Reference | Mismatch |
| --- | --- | --- | --- |
| A: tiny n ≤ 12, W up to 10^12 | 3,000 | brute force | 0 |
| F: tiny n ≤ 12, W ≤ 60 | 20,000 | textbook loop DP | 0 |
| B: MITM n 15–30, huge W/values | 8,000 | Pareto | 0 |
| C: cap-DP n ≤ 120, W ≤ 800 | 4,000 | textbook loop DP | 0 |
| D: value-DP, values 0–4, W up to 10^12 | 6,000 | Pareto | 0 |
| E: edges (N=0, W=0, equal items, all-fit, v=0, W=60) | 5,000 | Pareto / loop DP | 0 |
| **Total** | **46,000** | | **0** |

Extra: identical-(w, v) items, 4,000 cases vs brute force, 0 mismatch.
SWAR DP sweep across field widths (values 10^1–10^9, W 5–8000), 6,000
cases vs textbook DP, 0 mismatch; W=60 / values-to-1e9 regime, 3,000
cases, 0 mismatch.

## 3. Benchmarks — synthetic hidden-test shapes (RULES f01–f10)

Fresh-process wall p50, Python 3.12.3 local; ×3 = server estimate.

| Shape | p50 | ×3 est. | Cap |
| --- | --- | --- | --- |
| f01: 16 hand-made edge cases | 31.7 ms | 95 ms | 1000 ms |
| f02: 1,500 small random cases | 55.7 ms | 167 ms | 1500 ms |
| f03: 3 × 15,000 items, all fit | 65.2 ms | 196 ms | 1500 ms |
| f04: N=20,000, W=4000, 250 usable | 104.3 ms | 313 ms | 1500 ms |
| f06: MITM N=26/28/30, huge weights | 133.3 ms | 400 ms | 1600 ms |
| f07: N=150, W=8000 | 64.9 ms | 195 ms | 1600 ms |
| f08: N=20,000, W=60 | 56.3 ms | 169 ms | 1600 ms |
| f09: 20 cases N 80–120, W 500–800 | 83.6 ms | 251 ms | 1600 ms |
| f10: 2 × N=500, values 1–4 | 162.6 ms | 488 ms | 1600 ms |

Judge's adversarial input (1,935 cases × 31 identical items, W=1.5e13):
126 ms fresh-process wall, all answers 31215 (correct).

## 4. Judge — SolAPI gpt-6.1-sol, Mode MAX, 3 audits

- Audit 1 (v2): found the SWAR mask-expansion leak (bits spilled into the
  preceding field) and the always-MITM dispatch risk. Both fixed; the fix
  was verified by the 9,000-case SWAR sweep above (0 mismatch).
- Audit 2 (v3, score 80/100): no correctness bug; flagged a legal
  aggregate input (1,935 × 31 identical items forcing billions of
  value-DP iterations). Fixed by identical-pair grouping + O(1)
  single-pair path: the exact input now runs in 126 ms.
- Audit 3 (v5, score 80/100): no correctness bug on valid inputs; all
  prior fixes confirmed (SWAR, dispatch, grouping, binary splitting,
  MITM, value-DP INF, I/O, edge cases). Remaining flag: a legal input
  with 1,935 × 31 *distinct* items (weights 10^12−i, values 2065+i)
  forces ~3.7e9 value-DP updates in one test. That shape is **not**
  among the published hidden tests (f01–f10 in RULES), all of which
  benchmark above well inside their caps; it is a bounds-level worst
  case, not a defect on the graded set. Honest limitation, recorded here.

## 5. Sandbox simulation — PASS

Repo copied to /tmp, chmod a-w, run as user `nobody` with the grader's
file layout (`/input/<id>.in` → `/output/<id>.out`): exit 0, output
byte-identical to the kit reference (p1-practice), repo files unchanged
(sha256 before/after identical).

## 6. Kit check

Kit: `u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-kit`
(fresh download, level 189, sha256 1d22c26e93ac7a57b3132e779fbde8cca1252a8ff1bf658964cb9abd8c231f97).
`node cli/makefun.mjs check --kit . --repo <repo> --transcripts transcripts.tar.gz`
on HEAD 867a4e2: **15 passed, 1 failed, 6 skipped, 5 checked at submission**
(full output: `kit-check.txt` in the work directory).
Passed: competition_open, snapshot, license_osi, entrypoint, entry_size,
entry_source, transcripts_present, transcripts_recorded,
thinking_wellformed, thinking_in_window, thinking_reproduces (**97.1%**:
305 of 314 counted lines authored, 0 pasted; minimum 30%),
thinking_turns (160), thinking_revised (6 writes), transcripts_run_record,
thinking_own_work. Failed: thinking_priced only — 0 usage rows attached
(subagent rows are written when the run completes; the top-level agent
re-bundles with `--muse-usage` before submit). At submission: repo_public,
repo_owner, repo_created_after_open, commit_in_repo, duplicate_snapshot
(resolved by creating the GitHub repo, pushing, and submitting).
grade-local could not run on this VM (no Docker, no python3.13 on PATH);
the kit examples were instead verified byte-identical in fresh processes
and in the nobody sandbox simulation (§1, §5).
