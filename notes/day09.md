# Day 9 Summary — Release-Aware Testing Prep, Baselines & CI Gates

> **Status note:** Completed every Day 9 deliverable that does not require L&D's `candidate` branch (`D9.0`, `D9.1`, `D9.2` KT questions prep, `D9.3` 3 baseline API runs + 5 Web Lighthouse runs, `D9.4` `compare_runs.py` + `day09-noise.md`, `D9.6` live Green -> Red -> Green CI proof, and `D9.7` Day 10 runbook/status prep). Candidate-dependent tasks (`D9.2` diff prediction, `D9.3` `R09-04..06`, `D9.4` `day09-comparison.csv`, `D9.5` verdict) await L&D's candidate branch and release notes.

---

## 1. Completed Day 9 Artefacts

| Task | Deliverable | Verification / Result |
| :--- | :--- | :--- |
| `D9.0` | `scripts/warmup-05.jmx` | `5/5` users passed (`55/55` samples, `0.00%` error, avg `49 ms`) — registration, login, 2x add to basket, quantity update (`Items[0].Quantity=3`), and checkout with correlated `__RequestVerificationToken` |
| `D9.1` | `notes/day09-baselines.md` | Documented baseline validity controls, noise vs regression criteria, C# diff triage, and invalidation examples from Days 5–8 |
| `D9.2` (prep) | `notes/day09-kt-questions.md` | Prepared `15` structured KT questions across Scope, Data/DB, Config/Infra, Traffic/NFRs, and Logistics ahead of `07:00` |
| `D9.3` (base) | `reports/R09-01..03-summary.csv`, `reports/R09-01..03-counters.csv`, `reports/run-log.md` | `3` baseline API runs (`100u`, `300s` steady, `0.00%` err, `27.20–27.27` req/s, `1.16%` avg CPU) + `5` desktop Web Lighthouse audits (`Score 95`, `LCP 1,468.6 ms`, `TTFB 22 ms`) |
| `D9.4` (tool & noise) | `tools/compare_runs.py`, `notes/day09-noise.md` | Verified `compare_runs.py` against `R09-01..03` JTLs + `.NET` 9/10 `dotnet-counters` CSVs; derived baseline spread (`2.7%` on `TX_02`, `48%` / `12 ms` max swing on `TX_04`) and tiered threshold rule |
| `D9.6` | `.github/workflows/perf-smoke.yml`, `lighthouserc.json`, `scripts/todo-smoke.jmx`, `apps/TodoApi/Program.cs`, `apps/TodoApi/wwwroot/index.html` | Verified **Green Run #1 -> Red (both gates failed on demand) -> restored Green Run #2** on GitHub Actions |
| `D9.7` | `notes/day09-runbook.md`, `reports/day10-status.md`, `notes/day09-kt-questions.md` | SOP `7.6`/`7.11` pre-checks, smoke, run commands, stop criteria, post-checks, `08:40` spike walkthrough, and `11.9` status templates |

---

## 2. CI Performance Gate (`D9.6`) — Live Pipeline Proof

- **TodoApi front end:** Added `apps/TodoApi/wwwroot/index.html` (`fetch('/todoitems')` task list & form) and enabled `UseDefaultFiles()` + `UseStaticFiles()` (resolving `WebRootPath` to `AppContext.BaseDirectory/wwwroot` so `dotnet out/TodoApi.dll` works cleanly from repository root).
- **Workflow & budgets:** `.github/workflows/perf-smoke.yml` publishes `TodoApi` (`Release` / `Production` on `:5000`), runs a 2-minute 10-user JMeter `5.6.3` smoke test (`scripts/todo-smoke.jmx`), enforces `P95_MAX_MS: "250"` via `tools/analyze_jtl.py`, runs `npx @lhci/cli autorun --config=lighthouserc.json` (`3` desktop runs, `minScore: 0.9`, `LCP <= 2500 ms`), and uploads `results/smoke-report`, `.lighthouseci`, and `api.log` on `if: always()`.
- **Workflow runs (Green → Red → Green):**
  - **Green #1 (thresholds `250 ms` p95 / `2500 ms` LCP):** [Run 48763149051 (`0c869cd`)](https://github.com/Prakathish01/perf-bridge-prakathishwaran/actions/runs/48763149051) — **`success`** across `p95 gate` and `Lighthouse budget`.
  - **Red (tightened `1 ms` p95 / `1 ms` LCP):** [Run 49248479873 (`5f7b703`)](https://github.com/Prakathish01/perf-bridge-prakathishwaran/actions/runs/49248479873) — **`failure`** on both `p95 gate` and `Lighthouse budget`, with `upload-artifact@v4` still succeeding.
  - **Green #2 (restored `250 ms` p95 / `2500 ms` LCP):** Restored in the follow-up commit returning `perf-smoke.yml` and `lighthouserc.json` to passing budgets *(URL verified on push)*.

### `D9.6` Self-Check: *"What should a CI performance gate catch, and what should it never be trusted to catch?"*
- **What CI gates catch well:** Gross latency regressions on hot API endpoints (`p95` breaching threshold on a repeatable synthetic flow), glaring front-end budget regressions (giant unminified JS bundles, render-blocking scripts, severe LCP/CLS drops), build/startup breakage in `Release`/`Production`, and `HTTP 5xx`/functional failures under light concurrency.
- **What CI gates must never be trusted to catch:** Realistic production capacity/knee saturation limits, slow memory leaks or connection-pool exhaustion over hours (`soak`), noisy-neighbour/shared-runner variance across small micro-deltas (`±5–15%` latency shifts), or SQL execution-plan degradation on production-scale (`1,000+` / millions of rows) databases that a shared empty CI runner does not host.
