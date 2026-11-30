# Day 1 Summary

Overview of setup, tasks completed, and lessons learned.

## Tasks Completed

- **D1.1 Toolchain:** Verified Java 27, .NET 8 SDK, Git, Python with pandas/matplotlib/openpyxl, Node, Lighthouse, dev certs, and SQL Server. Documented in `notes/day01-setup.md` with screenshots of JMeter Plugins Manager and SSMS databases.
- **D1.2 Repository:** Created course directories (`/scripts`, `/data`, `/results`, `/reports`, `/notes`, `/tools`, `/apps`, `/lighthouse`), added `.gitignore`, and initialized `README.md`.
- **D1.3 Foundations:** Covered speed, stability, scalability, capacity; 10 test types; performance lifecycle; NFR/SLA/SLO/KPI; hand-calculated 10 response times (mean 347.5 ms, median 131 ms, p90 140 ms); explained USE and RED methods. In `notes/day01-perf-basics.md`.
- **D1.4 HTTP Essentials:** Documented status codes (401, 403, 404, 429, 500, 503) under load, cookie vs bearer auth, keep-alive, TLS cost, caching, and dynamic values for correlation. In `notes/day01-http.md`.
- **D1.5 TodoApi:** Scaffolded and built in Release configuration in `apps/TodoApi`. Added CRUD and the 4 lab endpoints (`/lab/delay/{ms}`, `/lab/status/{code}`, `/lab/payload/{kb}`, `/lab/echo`). Verified endpoints with an automated test script.
- **D1.6 eShopOnWeb Setup:** Cloned `NimblePros/eShopOnWeb` into `apps/eShopOnWeb`. Set up connection strings in user secrets targeting SQL Server instance `PSITOSL081`. Successfully ran EF Core migrations to create `eShopCatalog_prakathishwaran` and `eShopIdentity_prakathishwaran` with all tables. Query saved in `notes/day01-basket.sql`.
- **D1.7 Daily Self-Check:** Answered closed-notes conceptual questions in `notes/day01-selfcheck.md`.

---

## 60-Second Summary
Performance engineering is about delivering speed, stability, scalability, and capacity by identifying bottlenecks before code reaches production. Today established the core foundation: averages hide outliers and tail latency, so percentiles (p90/p95/p99) drive decisions. Under load, stateless tokens scale better across servers than session cookies, and applications must always run in Release mode with Production settings so measurements reflect true performance rather than framework diagnostic overhead.
