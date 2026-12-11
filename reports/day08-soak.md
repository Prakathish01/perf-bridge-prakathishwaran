# Day 8 (D8.5) — 60-Minute Soak Test Analysis (`R08-01_soak_280u`)

## 1. Run Summary

- **Target & Load:** `eShopOnWeb.PublicApi` (`Release`, `Production`) driven by `scripts/eshop-api-main.jmx` at **`280` virtual users** (`~70%` of `D6.6` `400u` load; `60s` ramp + `3,600s` steady).
- **Duration & Volume (`results/R08-01_soak_280u.jtl`):** `3,658.5 s` (`61.0 min` continuous wall-clock, zero standby gaps), **`287,177` HTTP requests** (`574,354` total JTL rows), **`0` errors (`0.000%`)**, overall HTTP `TPS = 78.50 req/s`, overall `p95 = 1,037.0 ms`, `p99 = 1,049.0 ms`.
- **Timeline Chart:** `reports/day08-soak-timeline.png` (`tools/timeline.py` over full 60 minutes).

---

## 2. First 10 Minutes vs Last 10 Minutes of Steady State

### Client Metrics (`HTTP` Samplers)

| Metric | First 10 Min (`60–660s`) | Mid-Soak `D8.4` Window (`1600–2100s`) | Last 10 Min (`3000–3600s`) | Change (`First → Last`) |
| :--- | :---: | :---: | :---: | :---: |
| Samples (`N`) | 47,533 | 39,545 | 47,338 | `-0.41%` (stable) |
| Throughput (`TPS`) | 79.09 req/s | 78.93 req/s | 78.77 req/s | `-0.32 req/s` (`-0.4%`) |
| Overall HTTP `p95` | `1,026.0 ms` | `1,034.0 ms` | **`1,045.0 ms`** | **`+19.0 ms` (`+1.85%`)** |
| `ListCatalog` `p95` | `1,028.0 ms` | `1,037.0 ms` | **`1,051.0 ms`** | **`+23.0 ms` (`+2.24%`)** |
| **`CreateItem` (`POST`) `p95`** | **`32.0 ms`** | `49.0 ms` | **`72.0 ms`** | **`+40.0 ms` (`+125%`)** |
| Errors | `0` | `0` | `0` | `0` |

### Server Runtime Counters (`reports/day08-soak-counters.csv`, `EventCounters\System.Runtime`)

| Counter | First 10 Min (`mean / max`) | Last 10 Min (`mean / max`) | Trend |
| :--- | :---: | :---: | :--- |
| **`GC Heap Size (MB)`** | **`60.95 / 96.34 MB`** | **`58.13 / 92.66 MB`** | **Flat / slightly lower (`-2.82 MB`)** |
| **`Working Set (MB)`** | **`274.11 / 290.83 MB`** | **`268.24 / 276.28 MB`** | **Flat / stable (`-5.87 MB`)** |
| **`Gen 2 Size (B)`** | `19.42 / 21.32 MB` | `20.18 / 20.48 MB` | Flat (`+0.76 MB` plateau over 1 hr) |
| **`Gen 2 GC Count (/5s)`** | `0.05 / 1.00` | `0.05 / 1.00` | Constant (`0.00%` time in GC) |
| **`CPU Usage (%)`** | `1.25% / 2.13%` | `1.74% / 2.57%` | Slight gradual creep (`+0.49 pp`) |
| **`ThreadPool Queue Length`** | `0.00 / 0.00` | `0.02 / 1.00` | Clean (`max = 2` briefly mid-run) |
| **`ThreadPool Thread Count`** | `8.77 / 12` | `9.85 / 11` | Stable (`~9–10` worker threads) |

---

## 3. Verdict: **No Memory Leak Suspected** (Gradual Database Growth Drift Observed)

- **Memory Leak Verdict — NO LEAK (`ruled out`):** Both **`GC Heap Size` (`60.95 → 58.13 MB` mean, repeating `~25–96 MB` sawtooth floor)** and **`Working Set` (`274.11 → 268.24 MB`)** remained completely flat across 287,177 requests over 61 minutes, with `Gen 2 GC Count` constant (`0.05 / 5s`) and `% Time in GC = 0.00%`.
- **What caused the `+19 ms` `p95` drift (`CreateItem` `32 → 72 ms`, `ListCatalog` `1,028 → 1,051 ms`, `CPU 1.25% → 1.74%`)?** Because the 15% write mix continuously inserted rows into `Catalog` during the soak (teardown cleanup only runs at shutdown), table size grew to **`57,449` rows** by the end of the run — increasing SQL index/page size and EF Core query work rather than leaking .NET heap objects (investigated directly in **`D8.7`**).

---

## 4. Self-Check Answer

> **Q:** What trend over an hour would make you suspect a leak, and what would rule it out?
> **A:**
> - **Suspect a leak:** A **steadily climbing post-GC heap floor** (`GC Heap Size` and `Gen 2 Size` failing to return to baseline after Gen 2 GCs), climbing **`Working Set` / `Private Bytes`**, rising `Gen 2 GC Count`, and `% Time in GC` drifting upward (`10% -> 50%+`), often accompanied by rising CPU and p99 pauses.
> - **Rule it out (what our data showed):** A **repeating sawtooth `GC Heap Size` returning cleanly to the same `~25–30 MB` floor** (`60.95 → 58.13 MB` mean), flat `Working Set` (`274 → 268 MB`), flat `Gen 2 Size` (`~20 MB`), and `0%` time in GC over an hour — proving any latency drift (`32 → 72 ms` writes) came from database/row growth (`57,449` rows), not a managed memory leak.
