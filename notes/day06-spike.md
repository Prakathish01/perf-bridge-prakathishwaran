# Day 6 (D6.7) — Spike Test (`50 -> 150 -> 50` Users) & Recovery Analysis

## 1. Objective & Thread Group Configuration

Verify how `eShopOnWeb.PublicApi` (`Release`, `ASPNETCORE_ENVIRONMENT=Production`) absorbs a sudden `3x` concurrency surge (`+100` new users authenticating and executing the API mix within 10 seconds) and whether latency/errors recover cleanly once load returns to baseline.

- **Script:** `scripts/day06-spike.jmx` (`UltimateThreadGroup`)
- **Run ID:** `R06-03` (`results/R06-03_spike_150u.jtl`, `24,007` JTL rows, `629.7 s` total elapsed, `0` sleep gaps in `results/R06-03_sys.csv`)
- **Schedule:**
  - Base row: `50` users (`0s` delay, `10s` ramp-up, `600s` hold, `10s` shutdown)
  - Spike row: `+100` users (`300s` delay, `10s` ramp-up, `120s` hold, `5s` shutdown) → peak `150` users (`310–430s`), drop back to `50` (`430–610s`)

## 2. Phase-by-Phase Results (`TX_02..TX_05` Business Mix & Individual HTTP Samplers)

| Phase | Window | Active Users | Biz TX Samples | Biz TPS (tx/s) | Biz p95 (ms) | `ListCatalog` HTTP p95 (ms) | `GetItem` HTTP p95 (ms) | `UpdateItem` HTTP p95 (ms) | Errors | API CPU Avg |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Pre-spike steady | `30–300s` | `50` | 3,743 | 13.82 | 1,035.0 | 1,037.0 | 12.0 | 22.0 | `0` (`0.00%`) | `~0.4%` |
| Spike ramp-up (`+100u`) | `300–310s` | `50 -> 150` | 242 | 21.92 | 1,031.0 | — | — | — | `0` (`0.00%`) | `2.3%` (max `6.7%`) |
| Spike hold | `310–430s` | `150` | 4,999 | 40.52 | 1,033.0 | 1,035.0 | 10.0 | 19.0 | `0` (`0.00%`) | `~1.0–1.9%` |
| Post-spike recovery | `430–610s` | `50` | 2,538 | 13.87 | 1,034.0 | 1,037.0 | 10.0 | 23.0 | `0` (`0.00%`) | `~0.4%` |

- **Authentication burst (`OnceOnly` `POST /api/authenticate`):** All `100` incoming spike users (`295–320s`) authenticated with `0` failures (`p95 = 82.1 ms`, `max = 98 ms`), driving the brief `PublicApi` CPU bump to `6.7%` max (`0.73%` whole-run avg).
- **Note on shutdown artifact:** `23` `TX_02_ListCatalog` TransactionController rows at thread teardown (`426–431s` for spike threads, `607–615s` for base threads) recorded up to `4,953 ms` elapsed while threads interrupted their think timer; actual HTTP sampler max across the entire test was `1,193 ms` (`315–330s`).

## 3. 15-Second Recovery Timeline (`270s–600s`)

| Bucket | Max Active Threads | Biz Samples | Avg (ms) | Biz p95 (ms) | Biz Max (ms) | API CPU Avg | Errors |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `270–285s` (pre-spike) | 50 | 207 | 623.4 | 1,038.0 | 1,058.0 | 0.5% | 0 |
| `300–315s` (spike ramp) | 150 | 458 | 650.3 | 1,033.0 | 1,049.0 | 2.3% | 0 |
| `315–330s` (spike hold) | 150 | 612 | 620.3 | 1,035.0 | 1,193.0 | 1.9% | 0 |
| `405–420s` (late spike) | 150 | 626 | 616.3 | 1,032.0 | 1,043.0 | 1.1% | 0 |
| **`435–450s` (first post-spike bucket)** | **50** | **208** | **624.7** | **1,034.7** | **1,040.0** | **0.5%** | **0** |
| `450–465s` (post-spike) | 50 | 209 | 610.8 | 1,034.0 | 1,049.0 | 0.4% | 0 |
| `585–600s` (post-spike end) | 50 | 205 | 621.8 | 1,030.8 | 1,065.0 | 0.3% | 0 |

## 4. Findings & Self-Check Answer

- **Errors during spike:** `0` failures out of `24,007` JTL rows (`0.00%`).
- **p95 during & after spike:** Pre-spike `1,035.0 ms` → spike hold `1,033.0 ms` → post-spike `1,034.0 ms` (HTTP endpoints stayed within `±2 ms`: `ListCatalog` `1,037 → 1,035 → 1,037 ms`, `GetItem` `12 → 10 → 10 ms`, `UpdateItem` `22 → 19 → 23 ms`).
- **Recovery time:** **Immediate (`0 s` backlog / `< 15 s`, within the very first post-spike bucket `435–450s`)** — TPS stepped down cleanly from `40.52` to `13.87 tx/s`, `p95` was `1,034.7 ms`, `max` returned to `1,040 ms`, and `PublicApi` CPU returned to `0.4–0.5%`. Because `150` users sits well below the `D6.6` saturation limit (`> 400u`), zero backlog queued during the spike.

> **Q (Self-check):** Did the app recover, how long did it take, and how do you know?
> **A:** Yes — in fact it never degraded. Across `24,007` total rows there were `0` errors (`0.00%`), `p95` held steady (`1,035 ms` pre-spike → `1,033 ms` during the `150u` spike → `1,034 ms` post-spike), and in the very first `15 s` window after the spike dropped (`435–450s`), TPS (`~13.9 tx/s`), `p95` (`1,034.7 ms`), `max` (`1,040 ms`), and `PublicApi` CPU (`0.5%`) were already back at their `30–300s` baseline values (`0 s` queue drain delay).
