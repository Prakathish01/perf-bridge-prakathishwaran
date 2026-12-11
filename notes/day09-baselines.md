# Day 9 (D9.1) — Baselines, Noise & Release-Aware Analysis

## 1. What Makes a Baseline Comparison Valid

Comparing a candidate build (`R09-04..06`) against a baseline (`R09-01..03`) is only meaningful when **every non-code variable stays identical** between both builds:

| Condition | Why It Must Stay Identical | Concrete Example From Our Tests |
| :--- | :--- | :--- |
| **Environment size & OS state** | Half the vCPUs, shared host contention, or laptop power sleep completely shifts throughput and tail latency. | In `R06-02`, two Windows standby pauses created false `164s`/`926s` stalls; in `D8.4`, running Chrome alongside the `280u` soak added `+153 ms` Speed Index jitter. |
| **Data volume & row distribution** | Table scans and index depths grow with row count (`O(N)` vs `O(log N)`). | In `D8.5`/`D8.7`, growing `dbo.Catalog` from `~1,000` rows (Day 5) to `57,449` rows slowed `POST /api/catalog-items` from `6.8 ms` to `45.9 ms` avg before `IX_Catalog_Name` — even with zero code change! |
| **Build & runtime configuration** | `Debug` vs `Release` JIT, `Development` vs `Production` logging (`D8.8`), or differing connection pool limits (`D7.4`) dwarf typical code regressions. | Enabling `Information` request logging (`D8.8`) increased CPU `+29.6%` relative; adding `Max Pool Size=5; Connect Timeout=1;` caused `HTTP 500` bursts. |
| **Script version & workload profile** | Changing think time, endpoint weights, `skip-seconds`, or user ramp changes arrival rate and queuing. | Removing `2–4s` think time at `100u` jumped `PublicApi` throughput from `28 req/s` (`R07-01`) to `186 req/s` (`R07-02b`). |
| **Fresh restarts & post-run cleanup** | Cached JIT/EF plans, warmed SQL buffer pools, or uncleaned writes bias later runs. | Restart `PublicApi` cleanly before every run and run `tearDown Thread Group` cleanup so each run starts at equal row count. |

---

## 2. Separating Noise From a Real Regression

1. **Run-to-run variance:** On identical builds and steady load, metrics naturally jitter (`±2–10%` on fast endpoints, or `1–5%` on `1,000 ms`-padded paths) due to OS scheduling, GC timing, and network jitter.
2. **Repeat runs (median of `>= 3` runs):** Never decide from `1 vs 1`. Running `3` baseline + `3` candidate runs and comparing **per-build medians** rejects one-off GC/JIT outliers without pooling/averaging p95s across runs (`SOP 7.8`).
3. **Deriving the noise threshold & strict dominance rule:**
   - Compute baseline spread (`(base_max − base_min) / base_median × 100%`) and `base_1` vs `base_2` deltas to set a data-backed **real-regression threshold** (`D9.4`).
   - Flag a real regression only when **both** hold:
     1. `% change (cand_median vs base_median) > threshold`, **AND**
     2. **Every candidate run is slower than every baseline run** (`min(cand) > max(base)` — clean separation, no overlap).
   - Every claimed regression must also have **corroborating server evidence** (`CPU`, `GC`, `ThreadPool Queue Length`, SQL reads, or logs).

---

## 3. Reading Release Notes & C# Diffs First (Release-Aware Testing)

Developer release notes often summarize features in user/UI terms (`"Updated catalog filtering"`, `"Improved logging"`, `"Added caching"`) and omit performance risk. Reading `git diff baseline..candidate` lets the performance tester target risk before running a single thread:

- **High-risk diff signals to test first:**
  - Sync-over-async calls (`.Result`, `.Wait()`, `.GetAwaiter().GetResult()`, `Thread.Sleep`) → test concurrency & watch `ThreadPool Queue Length` + `Thread Count`.
  - EF Core / SQL changes (removing `AsNoTracking()`, adding `Include()` cartesian joins, missing `.Where()` filters, client-side evaluation, N+1 loops inside `foreach`) → watch SQL reads/Query Store + endpoint p95.
  - Unbounded static caches, `HttpClient` created per request, or large object allocations → watch `GC Heap Size`, `Gen 2 GC Count`, `% Time in GC`.
  - Middleware/logging changes (`Information` logging, extra serialization, removed cache attribute) → watch CPU %, allocation rate, TTFB.
- **Low-risk changes:** CSS tweaks, label wording, or unused helper refactors rarely shift API throughput/latency (though UI asset/image changes still need a Lighthouse check).

---

## 4. Self-Check Answer

> **Q:** Name four things that, if changed between runs, invalidate the comparison.
> **A:** Any change to:
> 1. **Build or runtime configuration** (e.g., `Debug` vs `Release`, `Development` vs `Production`, `Information` vs `Warning` logging, or different connection-pool settings).
> 2. **Database size or initial data state** (e.g., comparing Day 5 `1,000` catalog rows against `57,449` uncleaned rows, or forgetting `tearDown` cleanup between runs).
> 3. **Test script / workload profile** (e.g., changing user count, ramp-up, duration, `--skip-seconds` window, think time, or endpoint mix).
> 4. **Environment capacity or background contention** (e.g., running on fewer vCPUs, letting Windows enter sleep mid-run, or running heavy browser/CPU tasks on the shared host during only one build's run).
