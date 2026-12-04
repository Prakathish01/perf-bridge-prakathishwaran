# Day 05 - CLI Runs & HTML Dashboard Analysis (`D5.4`)

## 1. Execution Method & Clean Test Hygiene

- **Target:** `apps/eShopOnWeb/src/PublicApi/publish/PublicApi.dll` published in `Release` and started in `ASPNETCORE_ENVIRONMENT=Production` against SQL Server `PSITOSL081` (`eShopCatalog_prakathishwaran` seeded with `1,000+` items, `eShopIdentity_prakathishwaran`).
- **Clean Restarts:** `PublicApi` was stopped and restarted between `R05-01`, `R05-02`, and `R05-03` so JIT warmup, EF Core caches, and connection pools started cleanly for each concurrency tier.
- **CLI Invocation Pattern (no GUI):**
  ```powershell
  jmeter -n -t scripts/eshop-api-main.jmx -l results/R05-01_base_50u.jtl -e -o results/R05-01-report -Jusers=50 -Jrampup=30 -Jsteps=5 -Jduration=300 -JapiUser=productmgr@microsoft.com -JapiPass=<secret>
  ```
- **Offline Dashboard Regeneration (`-g`):** Verified regenerating an HTML dashboard purely from an existing `.jtl` log (`results/R05-01-regen/index.html` built cleanly without re-running the test):
  ```powershell
  jmeter -g results/R05-01_base_50u.jtl -o results/R05-01-regen
  ```

---

## 2. Overall Run Comparison (`50` vs `100` vs `200` Users, `300s` Steady State)

| Metric | `R05-01` (`50` users) | `R05-02` (`100` users) | `R05-03` (`200` users) |
| :--- | :---: | :---: | :---: |
| **Total Samples (HTTP samplers)** | 4,490 | 8,989 | 17,938 |
| **Errors % (`Top 5 Errors`)** | 0.00% (None) | 0.00% (None) | 0.00% (None) |
| **Throughput (TPS)** | 13.67 | 27.38 (`2.00x`) | 54.63 (`4.00x`) |
| **APDEX Overall (`T=500ms`, `F=1500ms`)** | 0.741 | 0.741 | 0.741 |
| **Avg Latency (ms)** | 527.3 | 526.9 | 527.0 |
| **p90 Latency (ms)** | 1,017.0 | 1,017.0 | 1,017.0 |
| **p95 Latency (ms)** | 1,019.0 | 1,018.0 | 1,019.0 |
| **p99 Latency (ms)** | 1,022.0 | 1,021.0 | 1,021.0 |
| **Max Latency (ms)** | 1,027.0 | 1,031.0 | 1,243.0 |

---

## 3. Per-Transaction Breakdown (`statistics.json` & APDEX)

### `R05-01` — `50` Concurrent Users (`13.67 TPS`, `0.00%` errors)

| Transaction | Samples | Err % | Avg (ms) | Min / Max (ms) | p90 / p95 / p99 (ms) | TPS | APDEX |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `TX_01_Authenticate` | 50 | 0.00% | 75.2 | 49 / 418 | 75.7 / 241.4 / 418.0 | 2.07 | 1.000 |
| `TX_02_ListCatalog` | 2,325 | 0.00% | 1,012.3 | 1,002 / 1,027 | 1,019.0 / 1,020.0 / 1,023.0 | 7.15 | 0.500 |
| `TX_03_GetItem` | 966 | 0.00% | 2.7 | 1 / 19 | 4.0 / 6.0 / 9.0 | 2.98 | 1.000 |
| `TX_04_CreateItem` | 579 | 0.00% | 7.3 | 4 / 216 | 9.0 / 10.0 / 13.4 | 1.79 | 1.000 |
| `TX_05_UpdateItem` | 570 | 0.00% | 5.8 | 2 / 485 | 7.0 / 8.4 / 12.0 | 1.79 | 1.000 |

### `R05-02` — `100` Concurrent Users (`27.38 TPS`, `0.00%` errors)

| Transaction | Samples | Err % | Avg (ms) | Min / Max (ms) | p90 / p95 / p99 (ms) | TPS | APDEX |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `TX_01_Authenticate` | 100 | 0.00% | 84.6 | 49 / 495 | 86.0 / 171.4 / 495.0 | 4.14 | 1.000 |
| `TX_02_ListCatalog` | 4,653 | 0.00% | 1,012.1 | 1,002 / 1,031 | 1,018.0 / 1,019.0 / 1,022.0 | 14.30 | 0.500 |
| `TX_03_GetItem` | 1,929 | 0.00% | 2.4 | 0 / 21 | 3.0 / 5.0 / 7.7 | 5.95 | 1.000 |
| `TX_04_CreateItem` | 1,159 | 0.00% | 7.1 | 3 / 152 | 9.0 / 10.0 / 16.4 | 3.57 | 1.000 |
| `TX_05_UpdateItem` | 1,148 | 0.00% | 5.3 | 1 / 656 | 6.0 / 7.0 / 11.0 | 3.58 | 1.000 |

### `R05-03` — `200` Concurrent Users (`54.63 TPS`, `0.00%` errors)

| Transaction | Samples | Err % | Avg (ms) | Min / Max (ms) | p90 / p95 / p99 (ms) | TPS | APDEX |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `TX_01_Authenticate` | 200 | 0.00% | 87.5 | 50 / 496 | 99.0 / 116.6 / 495.5 | 8.24 | 1.000 |
| `TX_02_ListCatalog` | 9,285 | 0.00% | 1,012.5 | 1,002 / 1,243 | 1,019.0 / 1,020.0 / 1,022.0 | 28.58 | 0.500 |
| `TX_03_GetItem` | 3,849 | 0.00% | 2.1 | 0 / 46 | 3.0 / 5.0 / 7.0 | 11.85 | 1.000 |
| `TX_04_CreateItem` | 2,311 | 0.00% | 7.8 | 3 / 218 | 10.0 / 11.0 / 14.0 | 7.11 | 1.000 |
| `TX_05_UpdateItem` | 2,293 | 0.00% | 4.0 | 1 / 588 | 5.0 / 6.0 / 9.0 | 7.10 | 1.000 |

---

## 4. Key Findings & Bottleneck Analysis

1. **Zero Errors & Linear Throughput Scaling Up to `200` Users (`54.63 TPS`):** Doubling concurrency from `50 -> 100 -> 200` produced exact linear scaling (`13.67 -> 27.38 -> 54.63 TPS`) with `0.00%` error rate (`Top 5 Errors` empty across all runs). The workload has **not yet reached its saturation knee** at 200 users under `2–4s` think time.
2. **Bimodal Latency Distribution Explains `Avg = 527ms` vs `p95 = 1,019ms`:**
   - `CatalogItemListPagedEndpoint` contains a deliberate `await Task.Delay(1000, ct)`, keeping `TX_02_ListCatalog` (~51.8% of HTTP samples) around `1,012ms` avg / `1,020ms` p95.
   - Meanwhile, `GetItem`, `CreateItem`, and `UpdateItem` (~48% of HTTP samples) execute in `2–8ms` avg (`5–11ms` p95). Averaging a `2–8ms` group and a `1,012ms` group yields `~527ms` overall average, which represents neither population accurately—demonstrating why **per-transaction p95/p99** is essential.
3. **Why Overall APDEX Reads `0.741`:** JMeter's default APDEX thresholds (`T = 500ms`, `F = 1500ms`) grade `TX_01`, `TX_03`, `TX_04`, and `TX_05` at a perfect `1.000` (Satisfied). Only `TX_02_ListCatalog` falls in the Tolerating zone (`500ms < 1,012ms <= 1,500ms`, weight `0.500`), pulling overall APDEX to `0.741`. In a production SLA review, `GET /api/catalog-items` either needs its artificial delay removed or a transaction-specific APDEX threshold (`T > 1050ms`).
4. **Ramp-Up Startup Outliers vs. Steady State:** `Max` values on `TX_01_Authenticate` (`418–496ms`), `TX_04` (`152–218ms`), and `TX_05` (`485–656ms`) reflect cold ASP.NET Identity password-hashing / first-query EF Core plan compilation during the 30-second ramp-up (`p99` stayed `12–16ms` on CRUD once warmed). At `200u`, `TX_02_ListCatalog` max nudged from `1,027ms` (`50u`) to `1,243ms`, signaling the very first minor async timer/thread-pool tail jitter.
5. **Transaction Mix Accuracy:** At `200u`, flow distribution was `9,285 / 3,849 / ~2,302` cycles (~`60.1%` / `24.9%` / `14.9%`), matching the `60 / 25 / 15` target model.

---

## 5. Closed-Notes Check

- **Why is p95 better than average for SLOs?** Average hides tail pain and misrepresents bimodal workloads (e.g., `527ms` avg hides that half of requests take `> 1,015ms`, and slow outages in the top 5% barely move the arithmetic mean). `p95` guarantees 95% of real user transactions finish within the threshold.
- **What does it mean when throughput flattens while response time keeps climbing?** The system has hit its **saturation knee**: a shared resource (CPU, DB connections, lock contention, or thread pool) is 100% utilized, so adding more users just lengthens queues and raises latency ($\lambda$ caps out while $R$ grows).
