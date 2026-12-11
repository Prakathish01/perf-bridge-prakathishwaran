# Day 8 — Google Lighthouse, Soak Test, Database Query Store & Application Logs

## Goal & Key Outcomes

Day 8 paired **back-end endurance and database diagnostics** with **front-end browser performance** (`Lighthouse 13.8.0` + `Puppeteer`). Every `PublicApi` run used `Release` / `ASPNETCORE_ENVIRONMENT=Production`, while `eShopOnWeb.Web` ran in `Release` / `Docker` against the local SQL Server catalog database.

## Deliverables Completed (`D8.1` – `D8.8`)

| Task | Deliverable(s) | Key Outcome & Evidence |
| :--- | :--- | :--- |
| **D8.1** Core Web Vitals | `notes/day08-web-vitals.md` | Documented `p75` CWV bands (`LCP`, `INP`, `CLS`), Lighthouse lab metrics + score weights (`30/25/25/10/10`), lab vs CrUX field data, Lighthouse 13 insights (`document-latency-insight`), and server-to-TTFB coupling |
| **D8.2 ★** 30 Lighthouse audits | `tools/lh_median.py`, `notes/day08-lighthouse.md` | Audited Home, Catalog (`/?BrandFilterApplied=2`), and Login × Desktop/Mobile (`5` runs each = `30` runs). Desktop scored `96–99` (`LCP <= 1.46 s`); Mobile scored `55` (Home, `LCP 6.68 s`, `CLS 0.523`) and `77` (Catalog, `LCP 6.08 s`). Top insights: `cache-insight` (`up to 2,592 KiB`), `image-delivery-insight` (`up to 1,814 KiB`), `render-blocking-insight` |
| **D8.3** 60-min soak start | `reports/day08-soak-counters.csv`, `logs/day08-soak.log` *(gitignored)* | Ran `R08-01_soak_280u` (`70%` of `D6.6` `400u` load) for `61.0` continuous minutes (`287,177` HTTP requests, `0.000%` errors) |
| **D8.4** Lighthouse under load | `notes/day08-lh-under-load.md` | Audited Desktop Home `3x` during minutes `27.0–27.5` (`12:15:34–12:16:05`) of the soak: `TTFB` rose `+21 ms` (`45 → 66 ms`), `Speed Index` rose `+153.1 ms` (`420.3 → 573.3 ms`), and single-laptop contention explained `±250 ms` LCP scatter |
| **D8.5** Soak analysis | `reports/day08-soak.md`, `reports/day08-soak-timeline.png` | **No memory leak** (`GC Heap` flat `60.95 → 58.13 MB`, `Working Set` `274.1 → 268.2 MB`, `0%` GC time), **but DB row growth (`57,449` rows) drove `CreateItem p95` from `32 → 72 ms`** |
| **D8.6** Logged-in user flow | `lighthouse/flow-login-basket.mjs`, `notes/day08-flow.md`, `reports/day08-flow-report.png` | Combined cold navigation (`Home`, `LCP 6.7 s`), interactive login + add-to-basket timespan (`INP 90 ms`, `TBT 160 ms`, `CLS 0`), and authenticated `/Basket` snapshot in one report |
| **D8.7 ★** Hunt a slow query | `reports/day08-sql.md` | Traced `CreateItem` regression (`45.87 ms` avg, `54.0 ms` p95) through EF Core SQL logs + Query Store to `query_id=9` (`WHERE @catalogItemName = [c].[Name]`) doing a `Clustered Index Scan` (`40.424 ms`, `1,813.7` reads). Adding `IX_Catalog_Name` switched it to `Index Seek` (`0.288 ms`, `3.0` reads, `140x` faster) and cut `CreateItem p95` from `54.0 → 19.05 ms` (`-64.7%`) |
| **D8.8** Logs under load | `notes/day08-logs.md`, `reports/run-log.md`, `notes/day08.md` | Inspected `day08-soak.log` (`0` errors, `5` EF `Skip/Take` warnings), then compared 3-min `100u` `Information` vs `Warning`: `Information` wrote `7.68 MB` (`113,949` lines, `3,989x` larger) and added `+29.6%` relative CPU (`1.05%` vs `0.81%`) |
