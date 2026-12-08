# Day 6 (D6.6) — Stress to the Knee & Saturation Analysis

## 1. Objective & Test Setup

Measure `eShopOnWeb.PublicApi` (`Release` build, `ASPNETCORE_ENVIRONMENT=Production`, local SQL Server) from **50 to 400 concurrent users** running `scripts/eshop-api-main.jmx` (`60%` `TX_02_ListCatalog`, `25%` `TX_03_GetItem`, `15%` `TX_04_CreateItem` + `TX_05_UpdateItem`, `2–4s` think time).

- **Initial 8-step ConcurrencyThreadGroup run (`R06-02_stress_knee.jtl`):** Exposed an external test-environment failure — `R06-02_sys.csv` recorded two Windows Modern Standby sleep pauses (`sec 303 → 472` and `813 → 1744`), causing `164s`/`926s` socket stalls and terminating before reaching `300u–400u`. That run was invalidated for saturation analysis.
- **Clean steady-state series (reusing Day 5 `50u`/`100u`/`200u` + dedicated awake `300u`/`400u` runs with `SetThreadExecutionState` keep-awake):** Every tier ran `scripts/eshop-api-main.jmx` identically and was analyzed after dropping the 30s ramp (`--skip-seconds 30`).

## 2. Per-Step Results (`--skip-seconds 30`, Business Transactions `TX_02..TX_05`)

| Run ID | Users | Steady Span (s) | Steady TX Samples | Business TPS (tx/s) | Overall Avg (ms) | Overall p95 (ms) | `ListCatalog` p95 (ms) | `GetItem` p95 (ms) | `CreateItem` p95 / p99 (ms) | `UpdateItem` p95 (ms) | Error % | API Steady CPU % (Avg / Max) | JMeter Steady CPU % (Avg / Max) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `R05-01` | 50 | 297.92 | 4,198 | 14.09 | 529.72 | 1,019.0 | 1,020.0 | 6.0 | 10.0 / 12.5 | 8.0 | 0.00% | — | — |
| `R05-02` | 100 | 298.03 | 8,417 | 28.24 | 529.32 | 1,018.0 | 1,019.0 | 5.0 | 10.0 / 13.0 | 7.0 | 0.00% | — | — |
| `R05-03` | 200 | 298.01 | 16,798 | 56.37 | 529.38 | 1,019.0 | 1,020.0 | 5.0 | 11.0 / 13.0 | 6.0 | 0.00% | — | — |
| `R06-02b` | 300 | 178.38 | 15,068 | 84.47 | 533.36 | 1,025.0 | 1,027.0 | 7.0 | 31.0 / 60.6 | 13.7 | 0.00% | 1.78% / 5.0% | 0.88% / 2.1% |
| `R06-02c` | 400 | 178.02 | 20,016 | 112.44 | 534.16 | 1,027.0 | 1,030.0 | 7.0 | 33.0 / 68.8 | 13.0 | 0.00% | 2.40% / 12.2% | 1.04% / 2.6% |

Saturation chart: `reports/day06-saturation.png` | Data summary: `reports/day06-stress-summary.csv`.

## 3. Knee Verdict: No Hard Saturation Reached up to 400 Users

- **Macro curve (Throughput & Overall p95):** Throughput scaled **strictly linearly** all the way from `50` to `400` users (`14.09 → 28.24 → 56.37 → 84.47 → 112.44 tx/s`, `~0.281 tx/s` per virtual user), with **`0.00%` errors** at every tier and steady `API CPU = 2.40% avg (12.2% max)` at `400u` (`JMeter CPU = 1.04% avg`).
- **Why 400 users does not saturate the server under this workload:**
  1. The `UniformRandomTimer` adds an average **3.0s client think time** between requests, keeping ~85% of virtual users idle on the load generator.
  2. `GET /api/catalog-items` (60% of traffic) includes `await Task.Delay(1000, ct)`, which releases its .NET ThreadPool thread and holds no SQL Server connection while sleeping.
- **Earliest inflection signal (`300u` write tail):** While overall p95 moved by only `+8 ms` (`1,019 → 1,027 ms`), non-delayed database writes in **`TX_04_CreateItem` (`POST /api/catalog-items`)** jumped roughly **3x at `300u`** (`p95`: `11 ms → 31 ms → 33 ms`; `p99`: `13.0 ms → 60.6 ms → 68.8 ms`; `max`: `29 ms → 193 ms → 353 ms`), and `TX_05_UpdateItem` (`PUT`) doubled (`p95`: `6 ms → 13.7 ms → 13.0 ms`).

## 4. Little's Law Verification (`N = X * (R + Z)`)

With `UniformRandomTimer(delay=2000ms, range=2000ms)`, expected mean think time is $Z = 3.000\text{ s}$. Wait time inside JMeter per business transaction is steady `avg_ms` ($R$), yielding steady-state cycle time $R + Z$:

1. **Check 1 — `100` Users (`R05-02`):**
   - Observed $X = 28.24\text{ tx/s}$, $R = 0.5293\text{ s}$ (`529.32 ms`), $Z = 3.000\text{ s}$.
   - Predicted concurrency: $N = 28.24 \times (0.5293 + 3.000) = 99.67\text{ users}$ (actual `100`, **`-0.33%`** variance).
   - Server-only in-flight concurrency: $L_{\text{server}} = 28.24 \times 0.5293 \approx 14.95\text{ concurrent requests}$.
2. **Check 2 — `400` Users (`R06-02c`):**
   - Observed $X = 112.44\text{ tx/s}$, $R = 0.5342\text{ s}$ (`534.16 ms`), $Z = 3.000\text{ s}$.
   - Predicted concurrency: $N = 112.44 \times (0.5342 + 3.000) = 397.39\text{ users}$ (actual `400`, **`-0.65%`** variance).
   - Server-only in-flight concurrency: $L_{\text{server}} = 112.44 \times 0.5342 \approx 60.06\text{ concurrent requests}$ (of which ~`59` are `GET /api/catalog-items` sleeping asynchronously in `Task.Delay(1000)`).

## 5. Maximum Sustainable Load & First Bottleneck Hypothesis

- **Maximum sustainable load (within tested `50–400u` band):** **`>= 400` users (`112.44 tx/s` steady)** under the current SLA targets (`p95 ListCatalog <= 1,100 ms`, `p95 Read/Write <= 100 ms`, `error rate < 1.0%`), since `400u` achieved `1,030 ms` `ListCatalog` p95, `33 ms` `CreateItem` p95, and `0.00%` errors.
- **Hypothesis for first resource to saturate beyond `400u` (or once think time / `Task.Delay` is reduced):**
  1. **SQL Server write locks / EF Core `SaveChangesAsync` / SQL connection pool (`Max Pool Size = 100`)** during concurrent `POST`/`PUT` inserts/updates — supported by `CreateItem` p99 already rising `5.3x` (`13.0 → 68.8 ms`) while `PublicApi` CPU is still only `2.4%`.
  2. Secondary candidate under high async request rates without `Task.Delay` or think time: **.NET ThreadPool / Socket contention** (`GC Gen 2` / thread-pool starvation if synchronous blocking is introduced — tested on Day 7).

## 6. Self-Check Answer

> **Q:** At what load does your app saturate, and what is your evidence?
> **A:** Under the `2–4s` think-time workload up to `400` virtual users, **`eShopOnWeb.PublicApi` does not hit hard saturation (the knee lies beyond `400u`)**: throughput climbs linearly from `14.09 tx/s` (`50u`) to `112.44 tx/s` (`400u`), errors remain `0.00%`, overall p95 rises only `8 ms` (`1,019 → 1,027 ms`), and steady `PublicApi` CPU averages just `2.40%` (`JMeter` `1.04%`). Little's Law confirms only ~`60` requests are in flight inside the server at `400u`, mostly paused in non-blocking `await Task.Delay(1000)`. However, early database-write queuing begins at `300u–400u`, where `CreateItem` p95 climbs `3x` (`11 → 33 ms`) and p99 climbs `5.3x` (`13 → 68.8 ms`), pointing to SQL write / connection-pool pressure as the most likely first bottleneck at higher arrival rates.
