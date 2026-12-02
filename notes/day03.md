# Day 03 Summary - Correlation, Parameterisation and Test Data

## 1. What I tested

- **D3.1 Variables, Properties & Functions Lab** (`scripts/day03-functions-lab.jmx`, `notes/day03-functions.md`): Built a lab plan against `TodoApi` (`http://127.0.0.1:5050`) exercising all 13 required JMeter functions (`__P`, `__property`, `__setProperty`, `__V`, `__time`, `__Random`, `__RandomString`, `__UUID`, `__threadNum`, `__counter`, `__CSVRead`, `__groovy`, `__log`), creating unique Todo items per user and verifying CLI override `-Jusers=5`.
- **D3.2 Uncorrelated eShop Replay** (`scripts/day03-eshop-recorded.jmx`, `notes/day03-why-it-fails.md`): Cleaned an 8-step `eShopOnWeb` flow (`https://localhost:5011`: Home -> Login -> Brand Filter -> Add to Basket -> Checkout -> Logout) to SOP naming without correlating antiforgery tokens, then ran it to capture the exact HTTP `400` and silent `302` failures.
- **D3.3 Extractors Lab** (`scripts/day03-extractors-lab.jmx`): Practised all 5 extractor types (`Regex`, `JSON`, `Boundary`, `CSS Selector`, `XPath2`) with `NOT_FOUND` defaults, extracting the exact same `__RequestVerificationToken` 3 ways on `eShopOnWeb` and verifying equality via `TodoApi` `POST /lab/echo` (`"matchAll3":true`).
- **D3.4 Correlated eShop Flow** (`scripts/day03-eshop-correlated.jmx`): Added `HTTP Cookie Manager`, per-thread user setup, `BoundaryExtractor` into `${token}` before Login, Add to Basket, Checkout, and Logout, and strict body/variable assertions; ran `10` users x `3` iterations (`30` full checkouts).
- **D3.5 Conduit Full CRUD** (`scripts/day03-conduit-crud.jmx`): Built a zero-hardcoded-values test against `Conduit` (`http://127.0.0.1:5055`) registering a dynamic test user in `setUp Thread Group`, logging in to extract JWT `${token}` (`$.user.token`), and running `POST -> GET -> PUT -> DELETE /api/articles/{slug}` for `10` threads x `5` loops (`50` iterations).
- **D3.6 CSV Test Data + SQL Verification** (`tools/make_users.py`, `data/users.csv`, `scripts/day03-conduit-data.jmx`, `notes/day03-data-check.sql`): Generated `100` synthetic users, registered all `100` in Conduit via `setUp Thread Group`, logged in as a distinct user across `10x10` main iterations, and verified persisted SQL Server row counts before and after a `D3.4` run.

## 2. Key numbers

| Test Script | Workload | Samples | Errors | Avg (ms) | Throughput | Notes |
|---|---|---:|---:|---:|---:|---|
| `day03-functions-lab.jmx` | `5` threads x `1` loop | 15 | 0 (0.00%) | 286.5 | - | 5 unique random Todo items + 5 log lines |
| `day03-eshop-recorded.jmx` | `1` thread x `1` loop | 8 | 2 HTTP 400 + 2 silent 302 | 127.4 | - | Stale `__RequestVerificationToken` rejected |
| `day03-extractors-lab.jmx` | `1` thread x `1` loop | 3 | 0 (0.00%) | 465.0 | - | 3 HTML extractors matched + JSON extractor OK |
| `day03-eshop-correlated.jmx` | `10` users x `3` loops (`+10` setup) | 270 | 0 (0.00%) | 174.0 | 35.0/s | Min `5 ms`, Max `1355 ms`; 30 orders committed |
| `day03-conduit-crud.jmx` | `10` threads x `5` loops (`+1` setup) | 251 | 0 (0.00%) | 447.0 | 13.6/s | `GET` avg `17.2 ms` vs `Login` avg `907.3 ms` |
| `day03-conduit-data.jmx` | `100` setup + `10x10` logins | 200 | 0 (0.00%) | 422.0 | 5.8/s | `Register` avg `228.8 ms`, `Login` avg `615.6 ms` |

**SQL Server row check (`eShopCatalog_prakathishwaran` on `PSITOSL081`, before vs. after D3.4 10x3):**
- `dbo.Baskets`: `31 -> 31` (`Checkout` deletes completed basket rows via `_basketService.DeleteBasketAsync`)
- `dbo.BasketItems`: `31 -> 31`
- `dbo.Orders`: `16 -> 46` (`+30` new orders; `GROUP BY` confirms `perf_thread_users = 30`, `other_users = 16`)
- `dbo.OrderItems`: `16 -> 46` (`+30` new order line items)

## 3. What I observed

- **Uncorrelated recording vs. silent false passes:** Replaying `day03-eshop-recorded.jmx` caused immediate `400 Bad Request` on `03_POST_/Identity/Account/Login` and `05_POST_/Basket`. Meanwhile `06_GET_/Basket/Checkout` and `07_POST_/Basket/Checkout` followed `302 Found -> /Identity/Account/Login` and returned `200 OK`, demonstrating how unasserted tests hide broken flows.
- **Shared account collision under concurrency (D3.4):** When all 10 parallel threads ran `POST /Basket/Checkout` as the single shared `demouser@microsoft.com`, simultaneous `DeleteBasketAsync` calls triggered HTTP `500` EF concurrency exceptions. Isolating each thread with its own registered user eliminated the lock contention.
- **JMeter `UserParameters` scoping bug caught via SQL verification:** Placing `UserParameters` (`per_iteration=false`) directly inside the Thread Group caused JMeter to regenerate `userEmail` and `userPass` before every sampler. Login failed silently back to the Login page (`Baskets` jumped `1 -> 31` while `Orders` stayed at `16`), and the initial weak assertion (`Login`) false-passed. Moving `UserParameters` into `00a_GET_/Identity/Account/Register` and asserting `Log Out`, `Thanks for your Order!`, and negative `Forgot your password` turned the silent fail into true verified checkouts (`Orders: 16 -> 46`).
- **Conduit dynamic slug regeneration (D3.5):** Because `PUT /api/articles/{slug}` updates the slug whenever `title` changes, extracting `$.article.slug` a second time right after `PUT` is mandatory before calling `DELETE` (`204 No Content`).
- **Password hashing cost on Conduit Login (D3.5 / D3.6):** Under 10 concurrent threads, authenticated `GET /api/articles/{slug}` averaged `17.2 ms`, whereas `POST /api/users/login` averaged `615.6 ms` in `D3.6` and `907.3 ms` in `D3.5`, showing how CPU-heavy password verification dominates auth endpoints under concurrency.

## 4. What I learned

- **Never rely on HTTP 200 alone:** Always pair extractors (`NOT_FOUND` default) with variable assertions AND business-outcome body assertions (`Log Out`, `Thanks for your Order!`, expected JSON keys) so silent `302 -> 200` bounces fail fast.
- **Understand JMeter variable lifecycle:** `Arguments` evaluates once at startup, `UserParameters` directly under a Thread Group with `per_iteration=false` runs before every sampler, `UserParameters` inside a single sampler runs only for that sampler, and `CSV Data Set Config` sharing modes control whether threads step through distinct test users or collide on row 1.
- **Cross-check writes in the database:** Comparing `Orders` and `Baskets` row counts before and after a multi-user run immediately proved whether correlated checkouts genuinely committed or silently stayed anonymous.

## 5. Open questions

- None for Day 3. All `D3.1` through `D3.7` tests, SQL checks, and closed-notes answers are complete and ready to push around 6 PM.

## 6. My self-check today

- Completed all closed-notes answers in `notes/day03-selfcheck.md`, including why the recording failed, how `__RequestVerificationToken` and cookies work together, why `CSV Data Set Config` options matter, what breaks when Conduit values are hard-coded, and the 1-minute manual-tester explanation.
- Verified all 6 `.jmx` files run cleanly from JMeter CLI with GUI listeners (`View Results Tree`) disabled and zero credentials, tokens, `.jtl`, or `.log` files staged for Git.

## Verification Screenshots

### D3.2 Uncorrelated Recording Failure (`25.00%` Error)
![Day 03 Recorded eShop Failure](./day03-recorded-fail.jpg)

### D3.4 Correlated eShop 10x3 (`0.00%` Error)
*Note: CLI `summary` reports `270` parent transactions (`174 ms` avg, `35.0/s`), while loading the `.jtl` file into Aggregate Report lists `550` rows (`148 ms` avg, `73.5/s`) because individual HTTP `302` redirect sub-samples (`-0`, `-1`) are included as separate rows.*

![Day 03 Correlated eShop Aggregate Report](./day03-eshop-correlated.jpg)

### D3.5 Conduit Full CRUD (`10x5`, `0.00%` Error)
![Day 03 Conduit CRUD Aggregate Report](./day03-conduit-crud.jpg)

### D3.6 Conduit CSV Data (`100` Registered + `10x10` Logins, `0.00%` Error)
![Day 03 Conduit CSV Data Aggregate Report](./day03-conduit-data.jpg)

### D3.6 SQL Server Order Verification (`eShopCatalog_prakathishwaran`)
![Day 03 SQL Server Orders Check](./day03-sql-check.jpg)

