# Day 8 (D8.7) — End-to-End Slow Query Investigation (`Query Store` + EF Core SQL)

## 1. End-to-End Trace (`Transaction → Counters → EF Core Log → Query Store → Plan → Fix → Retest`)

1. **Clue from `D8.5` Soak & `R08-02` (`100u`, `57,449` Catalog Rows):**
   - `TX_04_CreateItem` (`POST /api/catalog-items`) had jumped from `6.86 ms` avg (`10 ms` p95) on Day 5 (`~1,000` rows) to **`45.87 ms` avg (`54.0 ms` p95, `66.8 ms` p99, `79.0 ms` max)** on `57,449` rows in `R08-02_qstore_before_100u.jtl`, with `PublicApi` CPU still low (`1.29%` avg).
2. **EF Core SQL Logging (`Logging__LogLevel__Microsoft.EntityFrameworkCore.Database.Command=Information`):**
   - `logs/day08-efsql-before.log` showed two recurring slow commands:
     - `Executed DbCommand (46ms)`: `SELECT COUNT(*) FROM [Catalog] AS [c] WHERE @catalogItemName = [c].[Name]` (duplicate-name check run on every `CreateItem`!).
     - `Executed DbCommand (26ms)`: `SELECT COUNT(*) FROM [Catalog] AS [c]` (total row count on every `ListCatalog`).
3. **Query Store (`ALTER DATABASE eShopCatalog_<name> SET QUERY_STORE = ON;`):**
   - Top resource-consuming queries on `Catalog` before fix:
     - **`query_id=9` (`WHERE @catalogItemName = [c].[Name]`):** `387` executions, **`40.424 ms` avg** (`85.583 ms` max), **`1,813.7` avg logical reads**, `15,644.2 ms` total duration.
     - **`query_id=6` (`SELECT COUNT(*) FROM [Catalog]`):** `1,590` executions, `24.511 ms` avg (`80.347 ms` max), `204.5` avg logical reads (already using narrow `IX_Catalog_CatalogBrandId` nonclustered index scan).
4. **Execution Plan Inspection (`sys.query_store_plan` Before Fix):**
   - `query_id=9` executed a **`Clustered Index Scan` on `[Catalog].[PK_Catalog]`** (`StatementSubTreeCost = 1.42665`, `EstimateIO = 1.33572`) across all `57,449` rows and emitted an explicit SQL Server **`MissingIndex` recommendation on `[Name]`**.

---

## 2. Database Fix Applied

Added a nonclustered index on the `Name` column in our own catalog database only (`eShopCatalog_<name>`), cleared Query Store stats, and re-ran the identical `100`-user test (`R08-03_qstore_after_100u.jtl`):

```sql
CREATE NONCLUSTERED INDEX IX_Catalog_Name ON dbo.Catalog ([Name]);
ALTER DATABASE eShopCatalog_<name> SET QUERY_STORE CLEAR;
```

---

## 3. Before vs After Results (`100` Users, `30s` Ramp + `90s` Steady)

| Metric | Before (`R08-02`, No `IX_Catalog_Name`) | After (`R08-03`, With `IX_Catalog_Name`) | Improvement / Change |
| :--- | :---: | :---: | :---: |
| **Execution Plan (`WHERE @catalogItemName = [c].[Name]`)** | `Clustered Index Scan` (`PK_Catalog`, `MissingIndex [Name]`) | **`Index Seek` (`IX_Catalog_Name`)** | Scan eliminated |
| **Plan SubTree Cost** | `1.42665` | **`0.0032842`** | **`-99.77%` (`434x` lower)** |
| **Query Store Avg Logical Reads** | `1,813.7` pages/exec | **`3.0` pages/exec** | **`-99.83%` (`605x` fewer I/Os)** |
| **Query Store Avg / Max SQL Duration** | **`40.424 ms` / `85.583 ms`** | **`0.288 ms` / `5.608 ms`** | **`-99.29%` (`140x` faster)** |
| **EF Core Command Log Sample** | `Executed DbCommand (46ms)` | `Executed DbCommand (4ms)` *(first call; `0.29ms` steady)* | Confirmed in app log |
| **`TX_04_CreateItem` Avg Latency (`JMeter`)** | **`45.87 ms`** | **`6.81 ms`** | **`-85.2%` (`-39.06 ms`)** |
| **`TX_04_CreateItem` p95 / p99 / Max (`JMeter`)** | **`54.0 / 66.82 / 79.0 ms`** | **`19.05 / 25.81 / 38.0 ms`** | **`-64.7%` p95 reduction** |
| **PublicApi CPU (`mean / max`)** | `1.29% / 8.09%` | `1.27% / 7.79%` | Slightly lower (`0` errors both runs) |

*(Note: `TX_02_ListCatalog` stayed at `1,039 ms` avg / `1,056 ms` p95 because its un-filtered `SELECT COUNT(*) FROM [Catalog]` already used the narrow `IX_Catalog_CatalogBrandId` nonclustered index scan (`26.6 ms` avg) plus the endpoint's `Task.Delay(1000)`.)*

---

## 4. Self-Check Answer

> **Q:** Scan or seek — what did your plan show, and why did the fix change it?
> **A:** Before the fix, the execution plan for `SELECT COUNT(*) FROM [Catalog] WHERE @catalogItemName = [c].[Name]` showed a **`Clustered Index Scan` across `[Catalog].[PK_Catalog]`** (`1,813.7` logical reads, `40.424 ms` avg) because `dbo.Catalog` was clustered on `Id` and only indexed on `CatalogBrandId` and `CatalogTypeId` — forcing SQL Server to read all `57,449` table rows to check whether `[Name]` existed. Adding `IX_Catalog_Name ON dbo.Catalog ([Name])` gave SQL Server a sorted B-tree on `[Name]`, turning the operator into a **`NonClustered Index Seek` (`3.0` reads, `0.288 ms` avg, subtree cost `1.42665 -> 0.00328`)** and cutting `POST /api/catalog-items` `p95` from `54.0 ms` to `19.05 ms`.
