# Performance Test Run Log

All load runs below were executed in **JMeter non-GUI (CLI) mode** against `Release`-published services running in `ASPNETCORE_ENVIRONMENT=Production` on localhost (`results/` `.jtl` files and HTML dashboard folders are gitignored).

| Run ID | Date | Target Service | Script | Users (Config) | Duration | Samples | Error % | Avg (ms) | p90 (ms) | p95 (ms) | p99 (ms) | TPS | Key Observation |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `R05-01` | 2026-12-04 | `eShopOnWeb.PublicApi` (`Release` + `Production`) | `scripts/eshop-api-main.jmx` | `50` (`30s` ramp, `5` steps) | `300s` steady (`342s` total) | 4,490 | 0.00% | 527.3 | 1,017.0 | 1,019.0 | 1,022.0 | 13.67 | Clean baseline; `TX_02_ListCatalog` held `~1,012ms` due to endpoint `Task.Delay(1000)`; all writes/gets `<= 10ms` p95 |
| `R05-02` | 2026-12-04 | `eShopOnWeb.PublicApi` (`Release` + `Production`, fresh restart) | `scripts/eshop-api-main.jmx` | `100` (`30s` ramp, `5` steps) | `300s` steady (`341s` total) | 8,989 | 0.00% | 526.9 | 1,017.0 | 1,018.0 | 1,021.0 | 27.38 | Linear `2.0x` TPS scaling; identical latency profile to `50u`, no DB or thread-pool queuing |
| `R05-03` | 2026-12-04 | `eShopOnWeb.PublicApi` (`Release` + `Production`, fresh restart) | `scripts/eshop-api-main.jmx` | `200` (`30s` ramp, `5` steps) | `300s` steady (`341s` total) | 17,938 | 0.00% | 527.0 | 1,017.0 | 1,019.0 | 1,021.0 | 54.63 | Linear `4.0x` TPS scaling; zero errors, steady p95/p99 (`1,019 / 1,021ms`); slight max tail bump on `TX_02` (`1,243ms`) and auth (`496ms`) |
| `W1-challenge` | 2026-12-04 | `Conduit` (`Release` + `Production`, SQLite) | `scripts/week1-challenge.jmx` | `20` (`30s` ramp, `+setUp` 20 CSV users) | `300s` (`311s` total) | 4,474 | 0.00% | 42.8 | 158.0 | 168.0 | 466.3 | 14.73 | APDEX `0.998`; read GETs `<= 4.0ms` p95 while SQLite serialized concurrent writes (`p95 169–318ms`, max `945ms`) |
