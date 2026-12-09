# Day 7 — Server-Side Metrics, .NET Diagnosis, VMs & Infrastructure Summary

## Goal & Key Outcomes

Day 7 connected **client-side JMeter symptoms** directly to **server-side .NET runtime counters, CPU traces, GC heap dumps, ThreadPool call stacks, and host PerfMon telemetry**. Every test ran in non-GUI JMeter against `Release` / `ASPNETCORE_ENVIRONMENT=Production` binaries (`Conduit`, `eShopOnWeb.PublicApi`, and `DiagnosticScenarios`), with assertions active and `View Results Tree` disabled.

## Deliverables Completed (`D7.0` – `D7.7`)

| Task | Deliverable(s) | Key Outcome & Evidence |
| :--- | :--- | :--- |
| **D7.0** Warm-up 4 | `scripts/warmup-04.jmx` | Conduit favourite → verify `GET /api/articles/{slug}` `"favorited":true` → unfavourite → get feed; `5/5` threads passed (`30/30` HTTP + `30/30` TX samples, `0` failures) |
| **D7.1** Runtime & infra | `notes/day07-runtime-infra.md` | Documented GC generations/LOH, Workstation vs Server GC, ThreadPool sync-over-async starvation, Kestrel queues, SQL pool exhaustion, VM/container limits, and the 5 host PerfMon counters |
| **D7.2** Live counters & PerfMon | `reports/day07-counters.csv`, `notes/day07-counters.md` | Attached `dotnet-counters` (`-p <PID>`) + `typeperf` host/process PerfMon across `100u` `PublicApi` run (`R07-01`, `0` errors, `0` Kestrel queue, `0` Gen 2 GCs, steady heap `22–74 MB`) |
| **D7.3 ★** `DiagnosticScenarios` | `notes/day07-diagnostics.md`, `scripts/diag.jmx`, `blind/scenarios.txt` | Diagnosed **High CPU** (`81.5%` CPU, `DiagScenarioController.highcpu` trace), **Memory Leak** (`1.55 → 766.8 MB` heap, `94%` GC time, `4.12M` retained `Customer` objects in `gcdump`), and **ThreadPool Starvation** (`TaskWait` `.Result` blocking in `clrstack`, burst queue `89`, `174` threads at `0.37%` CPU) before checking source |
| **D7.4** SQL pool exhaustion | `notes/day07-pool.md` | Demonstrated why `2–4s` think time stayed under `5` connections, then reproduced pool exhaustion with `Max Pool Size=5;Connect Timeout=1;` (`R07-02c`: `8` JTL fails / `500`s, `42/s` exceptions, `p95 1,866ms`) and verified recovery upon removing `Max Pool Size=5;` (`R07-03c`: `0` errors) |
| **D7.5 ★** Timeline script | `tools/timeline.py`, `reports/day07-timeline.png`, `reports/day07-timeline-starvation.png` | Correlated 10s-window client p95 & error % directly against CPU, GC heap, ThreadPool queue length, and exception rate on one timeline for both `D7.4` pool and `D7.3` starvation burst runs |
| **D7.6 ★** Blind diagnosis | `tools/blind_pick.py`, `blind/scenarios.txt`, `notes/day07-blind.md` | Correctly diagnosed `thread-pool starvation` solely from `results/blind.jtl` (`first 15s p95 1,945ms → 517ms`) and `blind_counters.csv` (`Queue 83`, `Threads 5 → 166`, `CPU 0.79%`) before reading `blind/answer.txt` |
| **D7.7** Daily summary | `notes/day07.md`, `reports/run-log.md` | Updated run log (`R07-01`, `R07-02c`, `R07-03c`) and verified git hygiene |

## Diagnostic Signature Takeaways

1. **High CPU vs ThreadPool Starvation:** Both degrade response time, but High CPU pins `CPU Usage (%)` (`56–82%`) with `ThreadPool Thread Count ≈ core count`, whereas ThreadPool Starvation shows **low CPU (`0.4–2.8%`)**, climbing **`ThreadPool Queue Length` (`83–89`)**, and **`ThreadPool Thread Count` inflating far above CPU cores (`88–174`)**.
2. **Memory Leak vs Normal Churn:** Normal churn produces a repeating sawtooth `GC Heap` floor (`~22 MB`); a leak produces a **climbing post-GC heap floor (`1.55 → 766.8 MB`)** with frequent Gen 2 GCs (`% Time in GC` up to `94%`).
3. **Meter vs EventCounters in .NET 9/10:** Default `System.Runtime` Meters report cumulative rates/deltas (`Rate` counters), whereas `EventCounters\System.Runtime` provides direct instantaneous gauges (`ThreadPool Queue Length`, `GC Heap Size (MB)`, `CPU Usage (%)`).
