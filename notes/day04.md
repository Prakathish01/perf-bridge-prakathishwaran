# Day 04 Summary - Checks, Logic, Groovy and Modular Scripts

## 1. What I tested

- **D4.0 Speed-Script Warm-Up 1** (`scripts/warmup-01.jmx`): Built from scratch against `Conduit` (`http://127.0.0.1:5055`): register unique user -> login -> extract JWT `${authToken}` -> `GET /api/user` -> `PUT /api/user` updating bio, run for `5` users.
- **D4.1 Assertions Lab** (`scripts/day04-assertions-lab.jmx`): Tested all 6 assertion types against `TodoApi` (`Release`, `http://127.0.0.1:5050`) across a 6-sampler passing baseline (`Part A`) and 6 intentional failures (`Part B`), including HTTP `200 OK` responses marked failed (`Response`, `JSON`, `Duration`, `Size`, `XPath2`, and `JSR223`).
- **D4.2 Timers Study** (`notes/day04-timers.md`): Measured all 7 JMeter timers (`Constant`, `Uniform Random`, `Gaussian Random`, `Poisson Random`, `Synchronizing`, `Constant Throughput`, `Precise Throughput`) against `GET /lab/delay/50` (`85` probe samples) and documented think-time vs. pacing recommendations.
- **D4.3 Logic Controllers Lab** (`scripts/day04-controllers-lab.jmx`): Built commented working examples of all 10 controllers (`Once Only`, `Simple`, `Loop`, `If` with Groovy, `While`, `ForEach` over extracted `/todoitems` IDs, `Transaction` with `Generate parent sample`, `Throughput` 50%, `Runtime` 1s, and `Module` calling `TF_CompletedTodos`) and ran `1` thread x `4` loops.
- **D4.4 Groovy JSR223 Lab** (`scripts/day04-groovy-lab.jmx`): Tested `JSR223 PreProcessor` (building JSON into `${articleBody}`), `JSR223 PostProcessor` (`JsonSlurper` parsing `slug` and `returnedTitle`), and `JSR223 Assertion` (comparing `sentTitle` vs. `returnedTitle`) with `cacheKey = true` against `Conduit` for `5` threads x `5` loops.
- **D4.5 eShopOnWeb 70/30 Journey** (`scripts/day04-eshop-journey.jmx`): Modeled `70%` Browse Only (`TX_01_Browse_Home`, `TX_02_Browse_FilterCatalog`) vs. `30%` Buy (`TX_03_Buy_HomeAndLogin` through `TX_06_Buy_Logout`) using `Throughput Controller`s, `TX_NN_` transactions, assertions on every sampler, and `2-5s` `Uniform Random Timer` across `100` iterations (`10` users x `10` loops).
- **D4.6 Error Handling & Rate Limiting** (`apps/TodoApi/Program.cs`, `notes/day04-errors.md`): Tested `/lab/status/500` with `Result Status Action Handler` (`Start Next Thread Loop`), `/lab/delay/3000` with `1500 ms` timeout, and added ASP.NET Core fixed-window rate limiting (`10` req / `10s` -> `429`) hit with a `20`-thread burst.
- **D4.7 Modular Suite & Properties** (`scripts/suite/eshop-suite.jmx`, `scripts/env-local.properties`): Refactored `TF_Login`, `TF_Browse`, and `TF_Buy` into `Test Fragment`s invoked by `Module Controller`s, executed with `-q scripts/env-local.properties`, and merged via PR #1 (`https://github.com/Prakathish01/perf-bridge-prakathishwaran/pull/1`).

## 2. Key numbers

| Deliverable | Script / Check | Workload | Samples | Errors | Avg (ms) | Notes |
|---|---|---|---:|---:|---:|---|
| **D4.0** | `scripts/warmup-01.jmx` | `5` users x `1` loop | 20 | 0 (0.00%) | 459.3 | Throughput `5.7/s`, max `2,311 ms` |
| **D4.1** | `scripts/day04-assertions-lab.jmx` | `1` user (`Part A` + `Part B`) | 12 | 6 (50.00%) | 64.2 | `6/6` passed (`Part A`), `6/6` `200 OK` deliberately failed (`Part B`) |
| **D4.2** | Timers probe (`7` timers) | `2` or `5` threads | 85 | 0 (0.00%) | 60.8 | `Synchronizing Timer` burst all `5` threads inside `2 ms` |
| **D4.3** | `scripts/day04-controllers-lab.jmx` | `1` thread x `4` loops | 56 tx / 68 total | 0 (0.00%) | 71.8 | All `10` controllers verified (`50%` Throughput ran `2/4`) |
| **D4.4 ★** | `scripts/day04-groovy-lab.jmx` | `5` threads x `5` loops (`+setUp`) | 77 | 0 (0.00%) | 126.3 | `25` articles built, parsed (`JsonSlurper`), asserted, deleted |
| **D4.5 ★** | `scripts/day04-eshop-journey.jmx` | `10` users x `10` loops (`2-5s` think) | 260 tx (`630` rows) | 0 (0.00%) | 33.5 | Exact `70` Browse (`TX_01`/`TX_02`) vs `30` Buy (`TX_03`–`TX_06`) split |
| **D4.6** | Error & Rate Limit probe (`TodoApi`) | `500`, `3000ms`, `20x2` `/lab/ratelimit` | 43 | 33 (76.74%) | 38.3 | `2` `500` skipped downstream loop; `1,503 ms` timeout; `10` OK + `30` `429` |
| **D4.7** | `scripts/suite/eshop-suite.jmx` | `-q scripts/env-local.properties` (`5x2`) | 80 | 0 (0.00%) | 58.9 | `TX_01_Browse` (`10/10` reused), `TX_02_Login` (`5/5`), `TX_03_Buy` (`5/5`) |

## 3. What I observed

- **JDK 27 vs. JMeter 5.6.3 Groovy (`3.0.20`) compatibility:** Running Groovy scripts that directly trigger ASM classfile lookup against JDK 27 system classes (`java.util.UUID`, `new Date()`, `Integer.parseInt`) threw `Unsupported class file major version 71` in JMeter's bundled Groovy `3.0.20` compiler. Passing JMeter function outputs via JSR223 `Parameters` (`args[0]`, `args[1]`) and using Groovy `toInteger()`, `JsonOutput`, and `JsonSlurper` compiled and cached cleanly (`77/77`, `0%` errors).
- **OnceOnlyController inside conditional branches (`D4.5`):** Putting `OnceOnlyController` inside a `30%` `Throughput Controller` skips registration for any thread that takes the `70%` Browse branch on Iteration 1. Pre-registering per-thread buyer slots in `setUp Thread Group` kept the main `100` iterations strictly at a clean `70` Browse / `30` Buy split with `0%` errors and no basket concurrency collisions.
- **Rate-limiting response shape (`D4.6`):** Under a `20`-thread burst against `TodoApi`'s `10 req / 10s` fixed window, allowed `200 OK` calls averaged `4.8 ms` while rejected `429` responses returned in `2.3 ms`—fast rejections still require explicit error rate tracking.
- **SOP 7.2 verification:** Audited every Day 4 `.jmx` file to confirm `View Results Tree` / `Assertion Results` GUI listeners stay `enabled="false"`, every sampler carries assertions, transactions use `TX_NN_` naming, and zero credentials or local paths remain.

## 4. What I learned

- Assertions other than HTTP status codes (`JSON`, `Duration`, `Size`, `XPath2`, `JSR223`) are essential to catch `"200 OK"` soft failures, slow SLAs, and truncated payloads.
- Timers pause client execution without altering individual server response time, and throughput timers cannot sustain target TPS once app latency exceeds thread concurrency capacity.
- Combining `Test Fragment` + `Module Controller` + `-q env-local.properties` isolates changes (`TF_Login`) and environment settings to a single edit without touching test logic.

## 5. Open questions

- None for Day 4. All `D4.0` through `D4.8` deliverables and PR #1 (`https://github.com/Prakathish01/perf-bridge-prakathishwaran/pull/1`) are complete and merged to `main`.

## 6. My self-check today

- Answered all Day 4 closed-notes self-check questions in `notes/day04-selfcheck.md` (`D4.0` build order, `200 OK` failure example, throughput timer behavior under slowness, `Generate parent sample`, Groovy vs. BeanShell, 70/30 journey isolation, `429` vs. `500` triage, and single-file module maintenance).
- Verified all `D4.0`–`D4.7` scripts via JMeter CLI (`0%` errors on all functional/load runs, expected failures verified in `D4.1` and `D4.6`) and merged `feat/modular-suite` via PR #1 (`f352f80`).

## Verification Screenshots

### D4.1 Assertions Lab (`6` Pass + `6` Intentional Failures Including `200 OK`)
![Day 04 Assertions Lab Aggregate Report](./day04-assertions.jpg)

### D4.5 eShopOnWeb 70/30 Journey (`100` Iterations, `0.00%` Error)
*Note: The main `70/30` transactions (`TX_01`/`TX_02` = `70`, `TX_03`–`TX_06` = `30`) total `260` transaction rows (`630` non-redirect rows), while loading the `.jtl` file into Aggregate Report lists `890` total rows (`0.00%` error, `85 ms` p95) because nested child samplers and HTTP `302` redirect sub-samples (`-0`, `-1`) are displayed alongside parent `TX_` rows.*

![Day 04 eShop 70/30 Journey Aggregate Report](./day04-eshop-journey.jpg)

