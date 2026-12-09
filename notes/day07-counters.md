# Day 7 (D7.2) — Live .NET Counters & Windows PerfMon (`100` Users)

## 1. Test Execution & Commands Used

Ran `eShopOnWeb.PublicApi` (`Release`, `ASPNETCORE_ENVIRONMENT=Production`) directly via `dotnet PublicApi.dll --urls https://localhost:5099` and drove `100` virtual users (`scripts/eshop-api-main.jmx`, `30s` ramp + `120s` steady, Run ID `R07-01`, `0.00%` errors, `ListCatalog` p95 `1,026 ms`, `CreateItem` p95 `35.5 ms`, `GetItem` p95 `8.2 ms`).

1. **Discover PID (`dotnet-counters ps`):** Because launching `dotnet PublicApi.dll` registers the executable name as `dotnet` rather than `PublicApi`, we inspected `dotnet-counters ps` (captured PID `4684` pointing to `PublicApi.dll`) and attached using `-p`:
   ```powershell
   dotnet-counters ps
   dotnet-counters monitor -p <PID> --counters System.Runtime,Microsoft.AspNetCore.Hosting,Microsoft-AspNetCore-Server-Kestrel
   ```
2. **Collect counters to CSV (`reports/day07-counters.csv`, 2s interval across 165s):**
   ```powershell
   dotnet-counters collect -p <PID> --refresh-interval 2 --duration 00:02:45 --format csv -o reports/day07-counters.csv --counters System.Runtime,Microsoft.AspNetCore.Hosting,Microsoft-AspNetCore-Server-Kestrel
   ```
   *(Note: on .NET 9/10 runtimes, `System.Runtime` resolves to the `System.Diagnostics.Metrics` Meter by default; adding `EventCounters\System.Runtime` captures instantaneous `cpu-usage`, `gc-heap-size`, `threadpool-queue-length`, and `threadpool-thread-count` EventCounters instead of per-interval rate deltas.)*
3. **Collect Windows PerfMon process & host counters (`typeperf`, 2s interval, 82 samples):**
   ```powershell
   typeperf "\Processor(_Total)\% Processor Time" "\System\Processor Queue Length" "\Memory\Available MBytes" "\PhysicalDisk(_Total)\Avg. Disk sec/Read" "\Network Interface(*)\Bytes Total/sec" "\Process(dotnet*)\% Processor Time" "\Process(dotnet*)\Private Bytes" -si 2 -sc 82 -f CSV -o results/day07-perfmon.csv -y
   ```

---

## 2. Observed `dotnet-counters` Metrics (`reports/day07-counters.csv`, 82 Intervals)

| Provider | Counter | Observed Min / Mean / Max | Meaning & Health Assessment |
| :--- | :--- | :---: | :--- |
| `System.Runtime` | `dotnet.process.cpu.count` | `14` logical CPUs | Host CPU count exposed to the .NET runtime (`test host`). |
| `System.Runtime` | `dotnet.process.cpu.time (user + sys / 2s)` | Mean `0.420 s` / Max `4.640 s` | CPU time consumed per 2s window (`~1.5%` average across 14 cores; `~16.6%` peak during initial JIT + 100-user auth). |
| `System.Runtime` | `dotnet.process.memory.working_set` | `149.2 → 220.8 → 239.7 MB` | Physical RAM mapped to the API process; stabilized cleanly after warm-up (`~221–240 MB`). |
| `System.Runtime` | `dotnet.gc.last_collection.memory.committed_size` | `21.6 → 56.9 → 73.6 MB` | Committed GC managed heap across all generations (no unbounded growth). |
| `System.Runtime` | `dotnet.gc.last_collection.heap.size` (Gen 0/1/2/LOH) | Mean `0.18 / 8.19 / 8.82 / 9.29 MB` | Gen 2 stayed small (`3.0–10.4 MB`) with `0` Gen 2 collections (`gen0 mean 0.235 / 2s`, `gen1 0.012 / 2s`). |
| `System.Runtime` | `dotnet.gc.pause.time` | Mean `2 ms / 2s`, Max `17 ms` | Negligible GC pause impact (`< 0.1%` time in GC). |
| `System.Runtime` | `dotnet.gc.heap.total_allocated` | Mean `7.78 MB / 2s` (`~3.9 MB/s`), Max `11.44 MB / 2s` | Healthy steady allocation rate for `~28 tx/s` JSON serialization + EF Core. |
| `System.Runtime` | `dotnet.thread_pool.queue.length` (2s delta) | `min -1 / mean 0.0 / max 1` | Zero backlog waiting on ThreadPool worker threads. |
| `System.Runtime` | `dotnet.thread_pool.work_item.count` | Mean `544 / 2s`, Max `926 / 2s` | Steady async continuation throughput with zero queuing. |
| `Microsoft.AspNetCore.Hosting` | `http.server.active_requests` (`GET`, `POST`) | GET mean `13.4` (max `23`), POST mean `0.31` (max `7`) | Expected concurrency (`~14` in-flight GETs from `Task.Delay(1000)` at `~14.6 req/s`). |
| `Microsoft-AspNetCore-Server-Kestrel` | `Current Connections` | Mean `83.6`, Max `101` | Reused HTTP keep-alive connections from the 100 JMeter threads. |
| `Microsoft-AspNetCore-Server-Kestrel` | `Connection Queue Length` / `Request Queue Length` | `0` / `0` throughout | Kestrel accepted and dispatched every request immediately with zero queuing. |

---

## 3. Observed PerfMon Host & Process Counters (`results/day07-perfmon.csv`)

| PerfMon Counter | Min | Mean | Max | Interpretation |
| :--- | :---: | :---: | :---: | :--- |
| `\Process(dotnet)\% Processor Time` *(multi-core sum)* | `0.0%` | `20.59%` | `218.60%` | Startup/auth JIT burst hit ~2.2 cores briefly, then settled around `~0.2` cores (`~1.5%` of host). |
| `\Process(dotnet)\Private Bytes` | `60.7 MB` | `108.5 MB` | `122.4 MB` | Committed private process memory plateaued cleanly at `~110–122 MB` (no leak). |
| `\Processor(_Total)\% Processor Time` | `18.02%` | `39.47%` | `65.48%` | Shared machine CPU (including JMeter + IDE + OS) stayed comfortably below the `80%` threshold. |
| `\System\Processor Queue Length` | `0` | `0.67` | `10` | Brief startup queue; steady mean `< 1` (`<< 2 × 14` cores). |
| `\Memory\Available MBytes` | `17,449 MB` | `17,750 MB` | `18,145 MB` | Over `17 GB` free RAM — zero paging. |
| `\PhysicalDisk(_Total)\Avg. Disk sec/Read` | `0.0000 s` | `0.0002 s` | `0.0006 s` | Sub-millisecond NVMe disk reads (`< 1 ms` vs `15 ms` warning). |
| `\Network Interface(Wi-Fi)\Bytes Total/sec` | `0.11 MB/s` | `6.36 MB/s` | `15.13 MB/s` | Loopback API traffic doesn't touch Wi-Fi; background NIC well within limits. |

---

## 4. Self-Check Answer

> **Q:** Which counter tells you requests are waiting for a thread, and what value would worry you?
> **A:** **`System.Runtime` → `ThreadPool Queue Length` (`threadpool-queue-length`)**, paired with **`Microsoft-AspNetCore-Server-Kestrel` → `Request Queue Length`**. Any brief transient `1–2` can occur during a burst, so I look for **sustained non-zero values** — specifically `ThreadPool Queue Length` climbing continuously or staying **`>= 1–2 × logical core count`** (e.g. `> 10–30+` queued work items on a multi-core API while `Thread Count` creeps up slowly and CPU stays low/moderate). That combination proves incoming work items are waiting for blocked worker threads (ThreadPool starvation) rather than running immediately.
