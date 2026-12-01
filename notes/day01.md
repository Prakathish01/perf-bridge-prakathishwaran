# Day 1 — Foundations, Lab Setup and Your First .NET API

## 1. What I Tested
- **TodoApi (`Release` build on `http://127.0.0.1:5050`):** Verified Swagger UI, full CRUD (`GET`, `POST`, `PUT`, `DELETE /todoitems`), and all 4 lab endpoints (`/lab/delay/{ms}`, `/lab/status/{code}`, `/lab/payload/{kb}`, `/lab/echo`) using `curl`.
- **eShopOnWeb (`Web` on `https://localhost:5001`, `PublicApi` on `https://localhost:5099/swagger`):** Ran EF Core migrations (`CatalogContext` and `AppIdentityDbContext`) against local SQL Server `PSITOSL081`, logged in as `demouser@microsoft.com`, added `.NET Bot Black Sweatshirt` (qty 2) to the basket, and queried `Baskets`/`BasketItems` in SSMS (`notes/day01-basket.sql`).

## 2. Key Numbers
- `GET /lab/delay/2000` → `200 OK` in `2.013 s`
- `GET /lab/status/500` → `500`
- `GET /lab/payload/10` → `200 OK`, `10240 bytes`
- `POST /lab/echo` → `200 OK`, echoed exact JSON payload
- Hand math exercise (10 samples with `2400 ms` outlier): Mean = `347.5 ms`, Median = `131.0 ms`, `p90` = `140.0 ms`
- SQL check (`notes/day01-basket.sql`): `BasketId = 1`, `BuyerId = demouser@microsoft.com`, `TotalItemsCount = 1`, `TotalQuantity = 2`

## 3. What I Observed
- `TodoApi` compiled cleanly in `Release` mode and handled every CRUD and lab endpoint accurately.
- `eShopOnWeb` Web and PublicApi initially rejected `5200`/`5000` requests because their `launchSettings.json` profiles bind to HTTPS ports `5001` and `5099`; once opened on HTTPS with trusted dev certs, both worked immediately.
- In the hand-calculation exercise, the single `2400 ms` outlier pulled the average up to `347.5 ms`, while median (`131 ms`) and `p90` (`140 ms`) completely masked that slow tail request.

## 4. What I Learned
- Averages hide both normal user experience and tail latency; percentiles (`p95`/`p99`) reveal the real picture.
- Cookie authentication is stateful on the server and relies on browser/JMeter Cookie Manager, whereas JWT bearer tokens are stateless and must be extracted and sent in the `Authorization` header.
- Connection strings stay out of Git via `dotnet user-secrets` in `Development` and come from environment variables or vaults in `Production`.
- Never benchmark `Debug` builds or `Development` environments because disabled compiler optimizations and verbose diagnostic logging skew numbers.

## 5. Open Questions
- How does JMeter handle dynamic `__RequestVerificationToken` extraction across redirects and multiple virtual users? (Addressed on Day 3.)

## 6. My Self-Check Today
- **Done when:** All Day 1 deliverables (`day01-setup.md`, `day01-perf-basics.md`, `day01-http.md`, `apps/TodoApi`, `day01-basket.sql`, `day01-selfcheck.md`, and all screenshots) verified and closed-notes answers completed.
- **What I redid / updated:** Added missing tool versions (`VS Code 1.148.0`, `Google Chrome 158.0.8127.89`, `SSMS 22.9.2`) to `notes/day01-setup.md`, renamed the JMeter folder to eliminate spaces, verified the remaining `TodoApi` CRUD and lab endpoints, and captured expanded SSMS table + basket query result screenshots.

---

## D1.6 Verification Screenshots

### Store & Basket Checkout
![eShopOnWeb Store Checkout](./store.png)

### Public API Swagger
![Public API Swagger UI](./public-api-swagger.png)

### Catalog & Identity Database Tables
![Catalog Tables](./tables-catalog.png)

![Identity Tables](./tables-identity.png)

### Basket SQL Query Result
![Basket Query Result](./basket-query-result.png)
