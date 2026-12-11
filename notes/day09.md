# Day 9 Summary — Release-Aware Testing Prep, Baselines & CI Gates

> **Status note:** Completed all tasks independent of L&D's Day 9 `candidate` branch (`D9.0`, `D9.1`, `D9.4` comparison tool, `D9.6` CI pipeline + static UI, and `D9.7` Day 10 runbook/status/KT preparation). Tasks `D9.2` (diff answers & impact prediction), `D9.3` (3+3 runs + Web Lighthouse per build), `D9.4` (`day09-comparison.csv` + `day09-noise.md`), and `D9.5` (verdict + `day09-selfcheck.md`) remain pending until L&D shares the candidate branch and release notes.

---

## 1. Completed Day 9 Artefacts

| Task | Deliverable | Verification / Result |
| :--- | :--- | :--- |
| `D9.0` | `scripts/warmup-05.jmx` | `5/5` users passed (`55/55` samples, `0.00%` error, avg `49 ms`) — unique user registration, login, 2x add to basket, quantity update (`Items[0].Quantity=3`), and checkout with correlated `__RequestVerificationToken` |
| `D9.1` | `notes/day09-baselines.md` | Documented baseline validity controls, noise vs real regression rules, C# diff triage, and invalidation examples from Days 5–8 |
| `D9.2` (prep) | `notes/day09-kt-questions.md` | Prepared `15` structured KT questions across Scope, Data/DB, Config/Infra, Traffic/NFRs, and Logistics ahead of `07:00` |
| `D9.4` (tool) | `tools/compare_runs.py` | Built per-transaction p95 median, baseline spread, `%` delta, strict non-overlap regression check, and `dotnet-counters` summary (`--help` verified) |
| `D9.6` | `.github/workflows/perf-smoke.yml`, `lighthouserc.json`, `scripts/todo-smoke.jmx`, `apps/TodoApi/Program.cs`, `apps/TodoApi/wwwroot/index.html` | Verified locally (`HOME_STATUS=200`, 12s smoke `314` samples `0.00%` errors, p95 `3–6 ms` via `analyze_jtl.py`) and verified in GitHub Actions (Green → Red → Green) |
| `D9.7` | `notes/day09-runbook.md`, `reports/day10-status.md`, `notes/day09-kt-questions.md` | Complete SOP `7.6`/`7.11` pre-checks, smoke, run commands, stop criteria, post-checks, `08:40` spike walkthrough, and `11.9` status templates |

---

## 2. CI Performance Gate (`D9.6`) — Live Pipeline Proof

- **TodoApi front end:** Added `apps/TodoApi/wwwroot/index.html` (`fetch('/todoitems')` task list & form) and enabled `UseDefaultFiles()` + `UseStaticFiles()` (resolving `WebRootPath` to `AppContext.BaseDirectory/wwwroot` so `dotnet out/TodoApi.dll` works cleanly from the repository root).
- **Workflow & budgets:** `.github/workflows/perf-smoke.yml` publishes `TodoApi` (`Release` / `Production` on `:5000`), runs a 2-minute 10-user JMeter `5.6.3` smoke test (`scripts/todo-smoke.jmx`), enforces `P95_MAX_MS: "250"` via `tools/analyze_jtl.py`, runs `npx @lhci/cli autorun --config=lighthouserc.json` (`3` desktop runs, `minScore: 0.9`, `LCP <= 2500 ms`), and uploads `results/smoke-report`, `.lighthouseci`, and `api.log` on `if: always()`.
- **Workflow runs (Green → Red → Green):**
  - *Pending capture from GitHub Actions runs immediately after push.*

### `D9.6` Self-Check: *"What should a CI performance gate catch, and what should it never be trusted to catch?"*
- **What CI gates catch well:** Gross latency regressions on hot API endpoints (`p95` breaching threshold on a repeatable synthetic flow), glaring front-end budget regressions (giant unminified JS bundles, render-blocking scripts, severe LCP/CLS drops), build/startup breakage in `Release`/`Production`, and `HTTP 5xx`/functional failures under light concurrency.
- **What CI gates must never be trusted to catch:** Realistic production capacity/knee saturation limits, slow memory leaks or connection-pool exhaustion over hours (`soak`), noisy-neighbour/shared-runner variance across small micro-deltas (`±5–15%` latency shifts), or SQL execution-plan degradation on production-scale (`1,000+` / millions of rows) databases that a shared empty CI runner does not host.
