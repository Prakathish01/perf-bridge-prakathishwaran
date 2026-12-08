# Day 6 — Execution at Scale & Metrics Analysis Summary

## Goal & Takeaways

Day 6 moved from single-user/single-generator baselines into **distributed execution, load-generator sizing, mathematical JTL/Excel metric computation, saturation analysis to 400 users, and spike recovery**. Every script ran in non-GUI JMeter against `Release` / `ASPNETCORE_ENVIRONMENT=Production` services with assertions enabled and `View Results Tree` disabled.

## Deliverables Completed (`D6.0` – `D6.8`)

| Task | Deliverable(s) | Key Result / Proof |
| :--- | :--- | :--- |
| **D6.0** Warm-up 3 | `scripts/warmup-03.jmx` | Auth → Brands → Random Brand/Type IDs (`JSONPostProcessor` `matchNr="-1"` + `__Random`) → Filtered Catalog Items; `5/5` users passed (`0` errors) |
| **D6.1** Distributed testing | `notes/day06-distributed.md` | Verified `1` controller + `2` local RMI workers (`1099/4001`, `1100/4002`, `server.rmi.ssl.disable=true`) on `R06-01_dist_50u.jtl`: `-Gusers=25` executed `50` auths (`25` per worker), `1,526` rows, `0` errors |
| **D6.2 ★** Generator sizing | `notes/day06-generator-sizing.md` | Zero-think `TodoApi` (`GET /todoitems`) scaled to **`18,520 RPS`** at `900u` (`-Xmx1g`, `JMeter CPU 8.2% avg / 24.6% max` at `500u`, `WS 378 MB`); compared `-Xmx1g` vs `-Xmx4g` |
| **D6.3** Metrics analysis | `notes/day06-metrics.md` | Documented elapsed vs latency vs connect time, avg/median/p90/p95/p99, TPS/errors/APDEX, and saturation using exact Day 5 numbers (`R05-01..03`, `W1-challenge`) |
| **D6.4 ★** `analyze_jtl.py` | `tools/analyze_jtl.py`, `reports/R05-03-summary.csv`, `reports/R05-03-steady-summary.csv`, `reports/R06-03-summary.csv` | Implemented `--skip-seconds`, `--out`, and `--max-p95` CI gate (`exit 1` when breached, tested at `500ms` vs `1500ms`); business endpoint stats matched JMeter Dashboard `0.00%` |
| **D6.5** Excel cross-check | `reports/day06-pivot.xlsx` | `RawJTL` table (`tblJtl`) + PivotTable (`Count/Avg/Max`) + array `PERCENTILE.INC(IF(...))` for `p90/p95/p99`; `0.00%` diff vs `analyze_jtl.py` across all labels |
| **D6.6 ★** Stress to the knee | `reports/day06-saturation.png`, `reports/day06-stress-summary.csv`, `notes/day06-knee.md` | Diagnosed Windows sleep in initial `R06-02` via `_sys.csv`; clean steady-state series `50u–400u` scaled linearly (`14.09 → 112.44 tx/s`, `0.00%` err, `2.40%` API CPU at `400u`), Little's Law verified within `<0.7%` at `100u` & `400u`, early `CreateItem` write tail inflection seen from `300u` (`p95 11 → 33ms`, `p99 13 → 68.8ms`) |
| **D6.7** Spike test | `scripts/day06-spike.jmx`, `notes/day06-spike.md` | `UltimateThreadGroup` (`50 → 150 → 50u`, `R06-03_spike_150u.jtl`): `24,007` JTL rows, `0` errors (`0.00%`), `p95` steady (`1,035 → 1,033 → 1,034ms`), immediate `<15s` recovery |
| **D6.8** Daily summary | `reports/run-log.md`, `notes/day06.md` | Updated run log with `R06-01`, `R06-02` (sleep-invalidated note), `R06-02b`, `R06-02c`, `R06-03` |

## Cross-Cutting Engineering Findings

1. **Test validity requires environment telemetry (`_sys.csv`):** Monitoring `TotalProcessorTime` and sample timestamps caught two Windows standby gaps in `R06-02` that mimicked server timeouts (`164s`/`926s`), preventing a false saturation report. Adding Win32 `SetThreadExecutionState` keep-awake kept `R06-02b`, `R06-02c`, and `R06-03` continuous (`max_dt <= 6s`).
2. **Async waits vs CPU/DB load:** `PublicApi`'s `await Task.Delay(1000)` + `3s` JMeter think time meant `400` users produced `112.44 tx/s` (`~60` concurrent server requests) using just `2.40%` API CPU — explaining why no hard knee occurred by `400u` even as `CreateItem` SQL insert tail (`p99`) started bending at `300u`.
3. **CI gating & non-averaging percentiles:** Verified `tools/analyze_jtl.py --max-p95` fails fast on SLA breaches using exact pooled empirical quantiles rather than averaged run-level p95s.
