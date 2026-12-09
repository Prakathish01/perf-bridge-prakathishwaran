# Day 7 (D7.4) — SQL Connection-Pool Exhaustion Experiment (`100` Users)

## 1. Objective & Configuration

Restrict `PublicApi`'s `CatalogConnection` pool to **`Max Pool Size=5;`** via runtime environment variable override (`ConnectionStrings__CatalogConnection`, without modifying SQL Server or checked-in config files), run `100` users (`scripts/eshop-api-main.jmx`), capture client + server evidence, then remove `Max Pool Size=5;` and confirm normal behavior returns.

---

## 2. Observation 1: Standard `2–4s` Think Time vs Zero Think Time (`Connect Timeout=15s`)

When `Max Pool Size=5;` was tested under the default workload (`R07-02`, `2–4s` think time, `0.00%` err, `14.5 req/s` `ListCatalog`) and even zero-think `R07-02b` (`186.5 req/s`, `0.00%` err, `CreateItem` `p95 = 16.0 ms`), **zero pool timeouts occurred**.
- **Why:** `60%` of traffic calls `GET /api/catalog-items`, which executes `await Task.Delay(1000)` *outside* the DB transaction; actual SQL Server queries on the local catalog database finish in **`1.7–12.4 ms`**. Even at `186.5 req/s`, average concurrent active DB connections is $< 1$ (`~0.7` << `5`), so no thread waits anywhere near ADO.NET's default `15 s` connection timeout.

---

## 3. Observation 2: Pool Contention Reproduced (`Max Pool Size=5;Connect Timeout=1;`, `100` Users Zero-Think)

Lowering `Connect Timeout=1;` alongside **`Max Pool Size=5;`** on the burst ramp (`R07-02c`, `100` users, `5s` ramp, `35s` steady, `think=0`) vs restoring the pool (`R07-03c`, removing `Max Pool Size=5;` while keeping `Connect Timeout=1;`) isolated the `Max Pool Size=5` bottleneck cleanly:

| Metric (`100u` Zero-Think, `35s` Steady) | `Max Pool Size=5; Connect Timeout=1;` (`R07-02c`) | Restored — Default Pool `100` (`R07-03c`) |
| :--- | :---: | :---: |
| Total JTL Rows (`HTTP + TX`) | 13,422 | 13,932 |
| **Client Error Rate** | **`0.06%` (`8` rows = `4` `HTTP 500` fails + `4` `TX`)** | **`0.00%` (`0` errors)** |
| Max Response Time (`max_ms`) | **`3,765.0 ms`** | **`2,040.0 ms`** |
| Client p95 (`10s` Burst Peak) | **`1,866 ms` @ `t=5s`** (settled `1,036 ms`) | `1,036 ms` steady |
| `dotnet-counters` Exceptions (`max`) | **`42.0 / sec`** (spiked at `t=4.5s` ramp burst) | `15.0 / sec` (normal startup/Seq probes) |
| Process CPU (`mean / max`) | `8.18% / 34.43%` | `8.10% / 36.18%` |
| GC Heap Size (`mean / max`) | `54.50 / 92.89 MB` | `57.54 / 93.18 MB` |

- **Server Handling (`PublicApi/Middleware/ExceptionMiddleware.cs`):** When SqlClient exhausts `Max Pool Size=5` past `Connect Timeout`, `InvalidOperationException` (*"Timeout expired. The timeout period elapsed prior to obtaining a connection from the pool"*) propagates out of EF Core `DbContext` and is caught by `ExceptionMiddleware`, emitting `HTTP 500` JSON (`02_GET_/api/catalog-items -> 500`) and spiking `Exception Count` to **`42 / sec`** in `reports/day07-pool-ct1-counters.csv` at the exact timestamp `p95` jumped to `1,866 ms` (`reports/day07-timeline.png`).
- **Removal Verified (`R07-03c`):** Removing `Max Pool Size=5;` immediately dropped error count from **`8` → `0`**, `Exception Count` peak from **`42/s` → `15/s`**, and tail max latency from **`3,765 ms` → `2,040 ms`**.

---

## 4. Self-Check Answer

> **Q:** From the client side, how does pool exhaustion look different from a slow query?
> **A:**
> - **Slow query:** Virtually **all calls to that specific SQL query/endpoint slow down proportionally** (smoothly rising latency on healthy HTTP `200` responses, often paired with high SQL Server CPU/disk reads or a table scan), and throughput degrades gradually without sudden bursts of `Connection pool timeout` `HTTP 500`s until client HTTP timeouts trip.
> - **Connection-pool exhaustion:** Endpoints stay fast (`2–15 ms`) below the pool limit, then hit a **sharp cliff once concurrent DB demand exceeds `Max Pool Size`**: latency jumps to an **exact timeout plateau** matching `Connect Timeout` (`1s` here, `15s` / `30s` in default SqlClient configs), **unrelated endpoints sharing the same DB fail together** with clustered **`HTTP 500`** `InvalidOperationException` / pool-timeout errors, and server CPU/DB CPU typically remain **low** (`~8–34%`) because threads are sleeping waiting for a pooled connection rather than executing queries.
