# Day 8 (D8.8) — Application Logs Under Load

## 1. Inspection of `logs/day08-soak.log` (`R08-01_soak_280u`, 61 Minutes)

Across `287,177` HTTP requests during the 60-minute `280u` soak:
- **Runtime errors & timeouts:** `0` (`0.000%` error rate in both `logs/day08-soak.log` and `logs/day08-soak-err.log`).
- **Recurring startup & EF Core warnings:**
  - `2` `warn: Microsoft.AspNetCore.Identity.RoleManager[0]` `DuplicateRoleName` messages during `SeedDatabaseAsync()`.
  - `5` `warn: Microsoft.EntityFrameworkCore.Query[10102]` warnings: *"The query uses a row limiting operator ('Skip'/'Take') without an 'OrderBy' operator"* (emitted by `CatalogItemListPagedEndpoint`).
- **Why `"Request finished ... in X ms"` did not appear in `logs/day08-soak.log`:** `PublicApi`'s `appsettings.json` sets `"Logging": { "LogLevel": { "Microsoft": "Warning" } }`, which suppresses `Microsoft.AspNetCore.Hosting.Diagnostics` (`Information`) unless `Logging__LogLevel__Microsoft=Information` is also set alongside `Logging__LogLevel__Default=Information`.

---

## 2. Log-Level Benchmark: `Information` vs `Warning` (`3` Minutes, `100` Users)

Tested `eShopOnWeb.PublicApi` (`Release`, `Production`) with `scripts/eshop-api-main.jmx` (`30s` ramp + `180s` steady, `100u`) while setting `Default`, `Microsoft`, and `System` log categories uniformly to `Information` (`R08-04`, `logs/day08-info.log`) vs `Warning` (`R08-05`, `logs/day08-warn.log`):

| Metric (`--skip-seconds 30` Steady) | `Information` (`R08-04`) | `Warning` (`R08-05`) | Delta / Cost of `Information` |
| :--- | :---: | :---: | :--- |
| **Log File Size (`3.5` min run)** | **`8,053,779 bytes` (`7.68 MB`)** | **`2,019 bytes` (`2.0 KB`)** | **`3,989x` larger (`~1.1 GB / hour` at `~53 req/s`)** |
| **Log Line Count** | **`113,949` lines** (`5,661` `Request finished`) | **`14` lines** | `113,935` extra lines flushed to stdout/file |
| **`PublicApi` CPU (`mean / max`)** | **`1.05% / 8.18%`** | **`0.81% / 8.06%`** | **`+0.24 pp` (`+29.6%` relative CPU cost)** |
| **GC Allocation Rate (`mean`)** | **`8.62 MB / 2s`** | `8.07 MB / 2s` | **`+0.55 MB / 2s`** (`log string formatting`) |
| **Peak GC Heap Size** | **`94.2 MB`** | `73.7 MB` | `+20.5 MB` peak heap |
| **`ListCatalog` (`GET`) `p95`** | `1,047.0 ms` | `1,060.0 ms` | Within `~1%` OS/SQL variance |
| **`CreateItem` (`POST`) `p95`** | `13.4 ms` | `22.0 ms` | Within normal tail variance |

- **Slowest `"Request finished"` lines observed in `logs/day08-info.log`:**
  - `Request finished HTTP/1.1 GET https://localhost:5099/api/catalog-items?PageSize=10&PageIndex=39 - 200 - application/json;+charset=utf-8 1131.4218ms`
  - `Request finished HTTP/1.1 GET https://localhost:5099/api/catalog-items?PageSize=10&PageIndex=93 - 200 - application/json;+charset=utf-8 1131.4166ms`
  *(Matching the `1,000 ms` `Task.Delay` plus `~25–130 ms` SQL count/paging/JSON serialization.)*
- **Operational takeaway:** At `100u` (`~53 req/s`), asynchronous stdout redirection kept `Information` logging at `+0.24 pp` (`+30%` relative) CPU and `+7%` GC allocation overhead, **but emitted `7.68 MB` in 3.5 minutes (`> 1 GB` per 8 hours)**. Production load tests should run at **`Warning`** unless explicitly debugging a failing run (`D8.7`).

---

## 3. Self-Check Answer

> **Q:** Which log line would you attach to a bug for the pool-exhaustion run?
> **A:** Attach the **server-side `System.InvalidOperationException` log / `ErrorDetails` message** showing the exact ADO.NET pool limit (`"Timeout expired. The timeout period elapsed prior to obtaining a connection from the pool. This may have occurred because all pooled connections were in use and max pool size was reached."` with the calling endpoint/method in the stack trace), paired with the matching **`Request finished HTTP/1.1 <METHOD> <URL> - 500 ... <elapsed>ms`** timestamp line so developers know the exact failing endpoint, elapsed timeout plateau, and exception class.
