# Day 7 (D7.3) — `DiagnosticScenarios` Root-Cause Diagnosis

All three scenarios were executed in `Release` (`ASPNETCORE_ENVIRONMENT=Production`) against `apps/DiagnosticScenarios/publish/DiagnosticScenarios.dll` with JMeter (`scripts/diag.jmx`) **before inspecting any implementation code**. Each process was restarted cleanly between runs and profiled with `EventCounters\System.Runtime` plus deep-dive capture (`dotnet-trace`, `dotnet-gcdump`, `dotnet-dump`).

---

## Scenario 1: High CPU (`/api/diagscenario/highcpu/2000`)

- **Workload:** `15` users, `5s` ramp-up, `50s` duration (`results/d73_highcpu.jtl`).
- **Symptom:** Request latency more than doubled beyond the `2,000 ms` work parameter as 15 concurrent requests competed for 14 logical CPU cores (`TPS = 2.71 req/s`, `0.00%` errors).
- **Client Evidence:** `N = 148`, `avg = 5,103.0 ms`, `p95 = 5,779.3 ms`, `max = 6,720.0 ms`.
- **Server Evidence:**
  - `dotnet-counters` (`results/d73_highcpu_counters.csv`): `CPU Usage (%)` surged to **`56.14%` mean / `81.52%` peak** across all 14 cores; `GC Heap Size` stayed tiny (`1.54 → 2.69 MB`, max `3.93 MB`), `Gen 2 GC = 0`, `% Time in GC = 0%`, `ThreadPool Thread Count = 15`, `ThreadPool Queue Length max = 1`.
  - `dotnet-trace collect --duration 00:00:20 --format Speedscope` (`results/d73_highcpu.speedscope.json`): `CPU_TIME` events directly attribute the managed CPU hot path to `DiagnosticScenarios!testwebapi.Controllers.DiagScenarioController.highcpu(int32)` (`128` trace events inside `HttpProtocol.ProcessRequests`).
- **Root Cause:** Unthrottled CPU-bound synchronous computation (`DiagScenarioController.highcpu`) burning logical cores in a tight compute loop; every concurrent request adds direct CPU scheduling contention without allocating significant memory or blocking on GC.
- **Counter Signature:** Very high `CPU Usage (%)` + flat `GC Heap` + zero `Gen 2` churn + normal `ThreadPool Thread Count`.

---

## Scenario 2: Memory Leak (`/api/diagscenario/memleak/256`)

- **Workload:** `10` users, `5s` ramp-up, `45s` duration (`results/d73_memleak.jtl`).
- **Symptom:** Fast baseline response time (`avg = 22.4 ms`, `p95 = 51.8 ms`, `TPS = 52.78 req/s`, `0.00%` errors) punctuated by severe **`2,518 ms` tail pauses** while process memory climbed relentlessly.
- **Client Evidence:** `N = 2,362`, `avg = 22.4 ms`, `p95 = 51.8 ms`, `max = 2,518.0 ms`.
- **Server Evidence:**
  - `dotnet-counters` (`results/d73_memleak_counters.csv`): `GC Heap Size (MB)` grew monotonically from **`1.55 MB → 766.75 MB`** (`last = 766.75 MB`) and `Working Set` reached **`1,251.04 MB`** (`1,008.05 MB` at end) with **`48.6 MB / 2s`** avg allocation rate (`302.3 MB / 2s` peak). Repeated **Gen 2 collections** (`mean 0.33 / 2s`, `max 2 / 2s`) drove **`% Time in GC` to `20.44%` mean / `94%` peak**, yet the post-GC heap floor never dropped back down. Meanwhile `CPU Usage` stayed low (`1.53%` mean, `6.26%` peak).
  - `dotnet-gcdump collect` + `dotnet-gcdump report` (`results/d73_memleak_report.txt`): Captured **`521,362,916` bytes (`497.2 MB`, `8,260,873` objects)** dominated by **`4,119,221` retained `testwebapi.Controllers.Customer` instances**, **`4,122,148` `System.String` objects**, a `33.55 MB` backing `testwebapi.Controllers.Customer[]` array, `List<Customer>`, and `testwebapi.Controllers.CustomerCache`.
- **Root Cause:** Unbounded managed object retention in `CustomerCache` appending `Customer` + string payloads on every request without eviction or expiry, forcing repeated non-reclaiming Gen 2 collections (`94%` time in GC) and eventual `OutOfMemoryException`.
- **Counter Signature:** Monotonically climbing `GC Heap Size` floor + rising `Gen 2 GC Count` + spiking `% Time in GC` (with flat non-GC CPU).

---

## Scenario 3: ThreadPool Starvation (`/api/diagscenario/taskwait`)

- **Workload:** `80` users, `20s` ramp-up, `70s` duration (`results/d73_starvation.jtl`) + burst follow-up verification.
- **Symptom:** App spends almost no CPU (`0.50%` mean) yet requires massive ThreadPool expansion to handle `~130 req/s` (`0.00%` errors, `avg = 512.1 ms`, `p95 = 519.0 ms`, `max = 1,018.0 ms`).
- **Client Evidence:** `N = 9,167`, `TPS = 130.37 req/s`, `avg = 512.1 ms`, `p95 = 519.0 ms`, `max = 1,018.0 ms`.
- **Server Evidence:**
  - `dotnet-counters` (`results/d73_starvation_counters.csv`): `CPU Usage (%)` averaged **`0.50%` (`2.76%` peak)** and `GC Heap` stayed minimal (`1.55 → 10.66 MB`, `0` Gen 2 GCs), while **`ThreadPool Thread Count` surged from `4` to `88` threads** (well past `Worker Min Limit = 14`), `ThreadPool Queue Length` spiked transiently (`max = 2`) under the gradual `20s` ramp.
  - `dotnet-dump collect --type Full` + `dotnet-dump analyze -c "threadpool" -c "clrstack -all"` (`results/d73_starvation_clrstack.txt`): Reported `CPU utilization: 27%`, `Workers Total: 88`, **`Workers Running: 80`**, `Worker Min Limit: 14`, and nearly every active request thread blocked identically at:
    `Monitor.Wait -> ManualResetEventSlim.Wait -> Task.SpinThenBlockingWait -> Task.InternalWaitCore -> testwebapi.Controllers.DiagScenarioController.TaskWait()`.
- **Root Cause:** Classic **sync-over-async** (`Task.Wait()` / `.Result` blocking inside `DiagScenarioController.TaskWait`), tying up a precious ThreadPool worker thread per request while awaiting completion rather than yielding via `async`/`await`. Under sudden arrival bursts faster than ThreadPool hill-climbing (`~1–2 threads/sec`), `ThreadPool Queue Length` backs up and latencies multiply.
  - *Burst follow-up (`150` users, `1s` ramp, `0` think time, `results/d73_starvation_burst.jtl`):* Client `p95` more than doubled from `519 ms` to **`1,243.0 ms`** (`max 2,782.0 ms`, `avg 614.0 ms`), **`ThreadPool Queue Length` spiked to `89`**, and `ThreadPool Thread Count` climbed from `5` to **`174`**, while **`CPU Usage (%)` remained `0.37%` mean (`2.38%` peak)**. Timeline plotted in `reports/day07-timeline-starvation.png`.

---

## Comparison Against Tutorial Source (`DiagnosticScenarios.cs`)

After recording the diagnoses above from telemetry alone, inspecting `apps/DiagnosticScenarios/Controllers/DiagnosticScenarios.cs` confirmed every finding:

1. **`highcpu/{milliseconds}` (`lines 120–134`):** Runs a tight `while (true)` `Stopwatch` spin loop on the request thread until `ElapsedMilliseconds > milliseconds`.
2. **`memleak/{kb}` (`lines 100–109`, `190–218`):** Appends newly allocated `Customer(Guid.NewGuid().ToString())` instances into an unbounded `CustomerCache.cache` `List<Customer>` retained inside a long-lived `Processor` field.
3. **`taskwait` (`lines 139–147`):** Calls `.Result` synchronously on `PretendQueryCustomerFromDbAsync("Dana")` (which awaits `Task.Delay(500)`), confirming sync-over-async ThreadPool blocking (in contrast to `taskasyncwait` on `lines 168–176`, which properly `await`s the `Task`). Also verified `blind/scenarios.txt` contains all four scenarios mapped to `scripts/diag.jmx`.

---

## Self-Check Answer

> **Q:** Show the counter signature that separates a memory leak from normal GC churn.
> **A:**
> - **Normal GC churn:** `GC Heap Size` oscillates in a **sawtooth pattern** with a **flat baseline floor** — `Gen 0/1` collections (and occasional `Gen 2`) repeatedly reclaim allocations back down to roughly the same post-GC MB floor (`e.g. ~22 MB` in `R07-02`), while `% Time in GC` stays low (`< 5–10%`).
> - **Memory leak:** `GC Heap Size` (and `Working Set` / `Private Bytes`) exhibits a **monotonically rising post-GC floor** (`1.55 → 766.75 MB` in `d73_memleak`) despite frequent **`Gen 2 GC Count`** ticks, driving **`% Time in GC`** toward `20–94%+` because live references (`CustomerCache` / `List<Customer>`) prevent Gen 2 from freeing memory.
