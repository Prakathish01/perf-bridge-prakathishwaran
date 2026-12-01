# Day 2 — Application Anatomy and JMeter Core

## 1. What I Tested
- **Conduit API (`http://127.0.0.1:5055`):** Verified `/swagger/index.html` (`200 OK`), registered a user (`201 Created`), logged in (`200 OK`), and ran full article CRUD (`POST` → `GET` → `PUT` → `DELETE`) using the `Authorization: Token <jwt>` header.
- **eShopOnWeb Web (`https://localhost:5011`) & PublicApi (`https://localhost:5098`):** Traced the full web checkout flow (`/` → Login → Filter Brand → Add to Basket → Checkout), ran Cookie Manager ON vs OFF tests and Embedded Resources tests (disabled vs sequential vs parallel=6) in JMeter, and verified PublicApi JWT role authorization with `curl`.
- **TodoApi (`http://127.0.0.1:5050`, `Release` build):** Ran `scripts/day02-core-lab.jmx` at `5 threads × 2 loops` and `5 threads × 20 loops` (740 total samples including `setUp` and `tearDown` Thread Groups), plus an intentional port failure (`-Jport=59999`) to inspect `jmeter.log`.

## 2. Key Numbers
- **TodoApi 5×20 run:** `01_GET` avg `2.2 ms` (`p90 = 4 ms`), `02_POST` avg `1.9 ms`, `03_PUT` avg `2.6 ms`, `04_DELETE` avg `2.1 ms`, `07_GET_/lab/payload/500` avg `11.6 ms` (`0%` errors across CRUD and `setUp`/`tearDown`).
- **2s Timeout test (`/lab/delay/5000`):** Timed out cleanly at `2004.9 ms` avg (`min = 2000 ms`, `max = 2020 ms`) with `SocketTimeoutException: Read timed out`.
- **eShopOnWeb Cookie Manager test:** Without Cookie Manager, `POST /Identity/Account/Login` failed with `400 Bad Request` and `/Basket/Checkout` redirected (`302`) to Login. With Cookie Manager, login returned `302` → `/` and `/Basket/Checkout` returned `200 OK`.
- **eShopOnWeb Embedded Resources (`GET /`):** HTML only = `38 ms` (`20,030 bytes`, 1 request); Sequential embedded = `908 ms` (`1,957,170 bytes`, 30 requests); Parallel (pool 6) = `229 ms` (`1,957,170 bytes`, 30 requests).

## 3. What I Observed
- In this `eShopOnWeb` build, the Identity authentication cookie is named `EshopIdentifier` (rather than the default `.AspNetCore.Identity.Application`), and `PublicApi` separates `Administrators` (`/api/roles`, `/api/users`) from `Product Managers` (`/api/catalog-items`). Calling either without a Bearer token returns `401 Unauthorized`.
- In Conduit, updating an article's `title` via `PUT /api/articles/{slug}` regenerates `article.slug`, so calling `DELETE` with the original slug returns `404 Not Found` unless the new slug is extracted after the `PUT`.
- Enabling parallel downloads (`pool = 6`) for embedded static resources reduced Home page total load time by roughly 4× compared to sequential downloads (`229 ms` vs `908 ms`).

## 4. What I Learned
- Blocking async I/O with `.Result` or `.Wait()` causes thread-pool starvation under concurrency even when CPU is idle; proper `async`/`await` returns threads to the pool.
- JMeter element execution order within a sampler's scope is strictly: `Config Elements → Pre-Processors → Timers → Sampler → Post-Processors → Assertions → Listeners`.
- Settings belong in `bin/user.properties` (never `jmeter.properties`), `Shutdown` lets in-flight requests finish cleanly unlike `Stop`, and `View Results Tree` must stay disabled during load runs.

## 5. Open Questions
- How do we extract `__RequestVerificationToken` dynamically across every page in a full recorded `eShopOnWeb` script and assert that `NOT_FOUND` never leaks through? (Addressed on Day 3.)

## 6. My Self-Check Today
- **Done when:** All Day 2 tasks (`D2.1`–`D2.7`, including `D2.3 ★` and `D2.5 ★`) completed, JMeter core lab (`scripts/day02-core-lab.jmx`) executed against `TodoApi` with `setUp`/`tearDown` and timeout firing, `eShopOnWeb` Cookie/Embedded tests verified, and all self-checks answered.
- **What I will carry into Day 3:** Always inspect live HTTP responses before scripting—assuming default cookie names, `Bearer` prefixes, or unchanging slugs causes silent script failures.

---

## Verification Screenshots

### JMeter Aggregate Report & Summary Report (5 Threads × 20 Loops)
![Day 02 Aggregate Report](./day02-aggregate-report.png)

![Day 02 Summary Report](./day02-summary-report.png)

### Broken Request Trace & Debug Sampler / Log Viewer
![Broken Request in View Results Tree](./day02-broken-request.png)

![Debug Sampler and Log Viewer](./day02-debug-log-viewer.png)

### eShopOnWeb DevTools Network Trace
![eShopOnWeb DevTools Network Trace](./day02-devtools-network.png)
