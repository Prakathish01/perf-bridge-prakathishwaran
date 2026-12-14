# Day 9 — Baseline Execution & Noise Threshold Analysis (`D9.3` Baseline / `D9.4`)

> Executed `3` repeatable baseline runs (`R09-01`, `R09-02`, `R09-03`) against `eShopOnWeb.PublicApi` (`Release` + `ASPNETCORE_ENVIRONMENT=Production`, `100` users, `30s` ramp, `300s` steady, `skip-seconds=60`) with fresh app restarts + warmup request + `dotnet-counters` between runs, followed by `5` idle desktop Lighthouse runs on `eShopOnWeb.Web` (`https://localhost:5001/`).
> *(Candidate runs `R09-04`–`R09-06` and `reports/day09-comparison.csv` remain pending until L&D shares the Day 9 `candidate` branch and release notes.)*

---

## 1. Baseline API Runs (`R09-01` – `R09-03`, `100u`, `300s` Steady)

| Transaction (`TX_`) | `R09-01` p95 (ms) | `R09-02` p95 (ms) | `R09-03` p95 (ms) | Baseline Median (ms) | `R09-01` vs `R09-02` Delta | 3-Run Spread % (`(max-min)/med`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `TX_02_ListCatalog` | 1,069.0 | 1,094.0 | 1,065.0 | **1,069.0** | +25.0 ms (`+2.34%`) | **2.7%** (`29.0 ms`) |
| `TX_03_GetItem` | 10.9 | 16.0 | 7.0 | **10.9** | +5.1 ms (`+46.79%`) | **82.6%** (`9.0 ms`) |
| `TX_04_CreateItem` | 25.0 | 37.0 | 23.0 | **25.0** | +12.0 ms (`+48.00%`) | **56.0%** (`14.0 ms`) |
| `TX_05_UpdateItem` | 19.0 | 24.0 | 15.0 | **19.0** | +5.0 ms (`+26.32%`) | **47.4%** (`9.0 ms`) |

- **Overall steady/full metrics:** `17,894` (`27.24` req/s), `17,856` (`27.20` req/s), and `17,890` (`27.27` req/s) samples across `R09-01`..`R09-03` with **`0.00%` errors**.
- **Server counters summary (`reports/R09-01-counters.csv` .. `R09-03-counters.csv`):**
  - `avg_cpu_pct`: **`1.16%`** (`R09-01: 1.09%`, `R09-02: 1.27%`, `R09-03: 1.10%`)
  - `max_tp_queue`: **`2.0`** queued work items peak across all 3 runs
  - `max_gc_heap_mb`: **`122.7 MB`** (`110.5 MB`, `110.5 MB`, `122.7 MB`)
- **Data growth check (`dbo.Catalog`):** `scripts/eshop-api-main.jmx` executes creates + updates without deletes (`59,671 -> 60,835 -> 61,995 -> 63,159` rows, `+1,164` rows/run = `+1.95%/run`). When testing the Day 9 candidate branch, add/use a `tearDown` delete or reset DB snapshot between builds so table size stays equal (`SOP 7.8`).

---

## 2. Baseline Web Home Lighthouse Medians (`n = 5`, Desktop, Idle)

| Metric | Median (`d9base-home-desktop`, `n=5`) |
| :--- | :---: |
| Performance Score | **95** |
| LCP | **1,468.556 ms** |
| TTFB | **22 ms** |
| FCP | **415.676 ms** |
| TBT | **0 ms** |
| CLS | **0.046** |
| Speed Index | **415.676 ms** |

---

## 3. Noise Threshold Derivation (`D9.4`)

Comparing `R09-01` vs `R09-02` (`base_1` vs `base_2`) reveals two distinct latency bands:
1. **Slow `~1,000 ms` path (`TX_02_ListCatalog`):** Diff between `R09-01` (`1,069 ms`) and `R09-02` (`1,094 ms`) was only **`+2.34%` (`+25 ms`)**, and 3-run spread was **`2.7%`**.
2. **Sub-`25 ms` DB CRUD paths (`TX_03` / `TX_04` / `TX_05`):** Small `5–12 ms` run-to-run variance creates large relative percentages — largest `R09-01` vs `R09-02` diff was **`+48.0%`** (`TX_04_CreateItem`: `25.0 -> 37.0 ms`, `+12.0 ms`).

### Chosen Real-Regression Threshold & Self-Check
> **"What is your regression threshold, and where did the number come from?"**
- **Two-part threshold rule derived directly from `R09-01` vs `R09-02`:**
  1. **Relative `%` gate in `tools/compare_runs.py` (`--threshold-pct 5` for slow paths / `--threshold-pct 50` overall worst-case baseline diff):** Worst baseline `R09-01` vs `R09-02` percentage swing was **`48.0%`** (`TX_04_CreateItem`, `+12 ms`), while `TX_02_ListCatalog` (`1,069 ms`) varied only **`2.34%`** (`2.7%` across 3 runs).
  2. **Absolute noise floor (`> 15 ms`) + strict dominance:** Because a `+5 ms` swing on a `10 ms` call shows `+50%` while `+200 ms` on a `1,069 ms` call shows `+18.7%`, flag a **real regression** only when **all 3 candidate runs are slower than all 3 baseline runs** (`cand_min > base_max`) **AND** delta exceeds both **`> 15 ms`** and **`> 5%` (`> 50%` for `< 50 ms` sub-millisecond/fast endpoints)** with a confirming shift in `dotnet-counters` or SQL Query Store.
