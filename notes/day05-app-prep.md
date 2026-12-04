# Preparing PublicApi Properly: Release, Production & 1,000+ Items (D5.1)

Setup record and verification for running `eShopOnWeb` `PublicApi` in `Release` + `Production` configuration with realistic SQL Server catalog volume before running Day 5 load tests.

## 1. Exact Publish & Launch Commands Used

1. **Published `Release` binaries (no Debug build):**
   ```powershell
   dotnet publish apps/eShopOnWeb/src/PublicApi/PublicApi.csproj -c Release -o apps/eShopOnWeb/src/PublicApi/publish
   ```
2. **Launched in `Production` mode with connection strings and JWT signing key via environment variables:**
   *(User secrets are skipped when `ASPNETCORE_ENVIRONMENT=Production`, and `JwtSettingsValidator` rejects the built-in development signing key outside Development, so `Authentication__Jwt__SigningKey` is supplied at runtime via env var—never stored in repo files.)*
   ```powershell
   $env:ASPNETCORE_ENVIRONMENT = "Production"
   $env:ConnectionStrings__CatalogConnection = "Server=<SQL_SERVER>;Initial Catalog=<CATALOG_DB>;Integrated Security=True;TrustServerCertificate=True;MultipleActiveResultSets=true"
   $env:ConnectionStrings__IdentityConnection = "Server=<SQL_SERVER>;Initial Catalog=<IDENTITY_DB>;Integrated Security=True;TrustServerCertificate=True;MultipleActiveResultSets=true"
   $env:Authentication__Jwt__SigningKey = "<ephemeral-32+-char-key>"
   dotnet apps/eShopOnWeb/src/PublicApi/publish/PublicApi.dll --urls https://localhost:5099
   ```

---

## 2. Seeding 1,000+ Catalog Items & SQL Verification

- **Important Auth Role Finding:** Inspecting `CreateCatalogItemEndpoint.cs` and `AppIdentityDbContextSeed.cs` showed that `POST /api/catalog-items` and `PUT /api/catalog-items` require the **`ProductManagers`** role (`productmgr@microsoft.com`), whereas `admin@microsoft.com` carries the `Administrators` role (for `/api/roles` and `/api/users` and returns `403` on catalog writes).
- **JMeter Seed Run:** Authenticated once in `setUp Thread Group` via `POST /api/authenticate` (`441 ms`), then ran `10` threads × `100` loops (`1,000` unique `POST /api/catalog-items` requests) in **`3` seconds** (`294.5/s`, `6.7 ms` avg, **`0%` errors**).
- **SQL Server Verification (`eShopCatalog_prakathishwaran` on `PSITOSL081`):**
  ```sql
  SELECT COUNT(*) AS CatalogCount, ISNULL(MAX(Id), 0) AS MaxId FROM dbo.Catalog;
  ```
  - **Before seeding:** `CatalogCount = 12`, `MaxId = 12`
  - **After seeding:** `CatalogCount = 1,012`, `MaxId = 2000` (requirement `>= 1000` met)

---

## 3. Self-Check (Closed Notes)

**Name three ways a `Debug` build or `Development` mode would distort your numbers.**

1. **Disabled JIT & compiler optimizations (`Debug` build):** Unoptimized IL, extra local-variable lifetime tracking, and missed inlining make CPU-bound serialization, validation, and middleware pipelines look artificially slow and trigger higher GC allocations.
2. **Verbose diagnostic logging (`Development` environment):** Default `Information`/`Debug` log levels emit every SQL query, EF command parameter, and request trace to the console/sink, adding heavy synchronous I/O and string-formatting overhead under concurrent load.
3. **Dev-only middleware and seed/storage differences (`Development`):** Developer Exception Pages (`UseDeveloperExceptionPage`), OpenAPI UI generation, user-secrets resolution, or fallback `InMemoryDatabase` configurations behave differently from compiled `Release` + `Production` deployments (and benchmarking a 12-row `Catalog` table hides SQL index/scan costs that appear once the table holds `1,000+` rows).
