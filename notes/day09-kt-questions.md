# Day 9 & Day 10 — Release KT Questions (`D9.2` / `D9.7`)

> **Preparation status (`D9.7`):** These 15 KT questions are ready ahead of the `07:00` Day 10 release window (and for `D9.2` once L&D shares the Day 9 `candidate` branch and release notes).
> Do not execute a release comparison run until Scope, Database, Config, NFRs, and Logistics questions have answers from the release notes, `git diff`, or dev-lead escalation.

## 1. Change Scope

1. Which API endpoints, Razor Pages, or background services changed in this release compared to the `baseline` tag, and which shared helpers/services do they call?
2. Are any catalog, basket, authentication, or order workflows calling external/HTTP dependencies synchronously or adding extra round trips?
3. Were any hot-path request filters, middleware components, serialization options, or validation loops added or modified?

## 2. Data and Database

4. Did any Entity Framework Core LINQ query, `.Include()` / `.ThenInclude()`, `AsNoTracking()`, or `AsSplitQuery()` setting change on high-volume endpoints?
5. Are there any new EF Core migrations, schema changes, or dropped/modified indexes (`IX_Catalog_*`, basket/order tables)?
6. Could any changed query introduce an N+1 loop, client-side evaluation, or a full table/clustered-index scan on the seeded `1,000+` catalog rows?
7. Does this release seed extra test data, change cleanup behaviour, or affect idempotent `tearDown` resets between repeat runs?

## 3. Configuration and Infrastructure

8. Did `appsettings.json` / `appsettings.Production.json` change any database connection string attributes (`Max Pool Size`, `Connect Timeout`, `CommandTimeout`)?
9. Did caching behaviour change (e.g., `IMemoryCache` / output cache TTLs, cache keys, or cache removal on catalog/basket endpoints)?
10. Were any logging levels (`Information` vs `Warning`), EF Core SQL logging, OpenTelemetry/Application Insights exporters, or response-compression settings modified?
11. Did Kestrel limits, thread-pool minimums, GC mode (`Server` vs `Workstation`), rate limiting, or hosting topology change?

## 4. Traffic and NFRs

12. Is any feature or UI change expected to shift the transaction mix (read vs write ratio, page weight, JS bundle size, or asset requests on the Web home page)?
13. Which transaction-level p95, error-rate (`< 1%`), throughput, and Lighthouse Core Web Vitals budgets (`LCP <= 2.5 s`, Performance score `>= 90`) define Go vs No-Go for this release?

## 5. Logistics and Escalation

14. Who is the primary contact (Dev Lead / Release Manager / DB Owner) if the environment fails, returns `5xx`, or hits stop criteria at `07:30`?
15. What is the hard Go / No-Go verdict deadline (and are any non-production test-environment limits already accepted before testing)?

---

## Self-KT Execution Protocol (Applied Once Candidate / Release-2 Diff Is Available)

1. Read developer release notes in full and run `git diff baseline..candidate --stat` and full diff on `src/`.
2. Pick the **5 highest-risk questions** and answer each directly from the release notes and diff, quoting exact file paths, method names, and line numbers.
3. Flag every question that neither the notes nor the diff can answer, and draft a concise Dev Lead / Release Manager escalation message before starting load runs.
4. For every change item (`Change A`, `Change B`, ...), record in `notes/day09-prediction.md` / Day 10 plan:
   - Risk rating (`High / Medium / Low`)
   - First transaction / Lighthouse page to test
   - Predicted client symptom and confirming server counter (`CPU`, `Gen 2 / Heap`, `ThreadPool Queue Length`, `Query Store`, or `TTFB/LCP`).
