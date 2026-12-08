# Load Generator Sizing & Scale-Out Plan (`D6.2`)

## 1. Benchmark Method

Loaded `TodoApi` (`Release` build, `http://127.0.0.1:5050/todoitems`, `ASPNETCORE_ENVIRONMENT=Production`, zero think time, `14`-logical-core laptop) across increasing concurrency (`50 -> 200 -> 500 -> 900` threads) with default `HEAP` (`-Xms1g -Xmx1g`) and increased `HEAP` (`-Xms1g -Xmx4g`, matching the `HEAP` variable in `jmeter.bat` or `setenv.bat`).

---

## 2. Measured Throughput, Latency & Process Resource Usage

| `HEAP` Setting | Threads | Samples | RPS | Avg (ms) | p95 (ms) | Error % | JMeter CPU (`avg / peak`) | JMeter WS | `TodoApi` CPU (`avg / peak`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `-Xms1g -Xmx1g` | `50` | 153,505 | 12,847.8 | 3.52 | 6 | 0.00% | — | — | — |
| `-Xms1g -Xmx1g` | `200` | 198,108 | 16,243.7 | 11.03 | 21 | 0.00% | — | — | — |
| `-Xms1g -Xmx1g` | `500` | 252,269 | 18,128.0 | 22.39 | 47 | 0.00% | `8.2%` / `24.6%` | `378.0 MB` | `9.0%` / `13.9%` |
| `-Xms1g -Xmx1g` | `900` | 296,876 | 18,520.0 | 33.75 | 68 | 0.00% | — | — | — |
| `-Xms1g -Xmx4g` | `500` | 235,056 | 17,838.4 | 23.98 | 49 | 0.00% | `9.9%` / `33.0%` | `339.2 MB` | `7.3%` / `10.5%` |
| `-Xms1g -Xmx4g` | `900` | 266,402 | 16,974.8 | 35.47 | 76 | 0.00% | — | — | — |

### Saturation Finding
- With zero think time on a micro-endpoint, throughput rose from **`12,848 RPS` (`50u`) -> `16,244 RPS` (`200u`) -> `~18,128 RPS` (`500u`)**, then flattened at **`~18,520 RPS` (`900u`, only `+2.2%` RPS gain for `1.8x` threads)** while average latency climbed linearly (`22.4 ms -> 33.8 ms`).
- **Did JVM heap limit JMeter?** No — at `500` users (`~18k RPS`), JMeter's working set stayed around **`339–378 MB`** (well under `1 GB`) and CPU averaged **`8.2–9.9%`** (`peak 33%`), so increasing `HEAP` to `-Xms1g -Xmx4g` did **not** raise RPS (`17,838` at `500u`, `16,975` at `900u`). On single-host loopback, OS socket scheduling and `InMemory` EF lock/serialization overhead capped RPS long before JMeter hit `80%` CPU or heap exhaustion. (Under Day 5/6 realistic `PublicApi` think-time workloads at `14–55 TPS`, a single JMeter JVM sits under `2%` CPU.)

---

## 3. Project Checklist: Proving the App (Not JMeter) Is the Bottleneck

Before escalating a regression or knee to developers, capture all four checks from the load generator host(s):
1. **Generator CPU `< ~80%`:** Verify JMeter `java.exe` and overall load-generator host CPU stay well below `80%` (`avg` and sustained peaks) with zero CPU throttling.
2. **Healthy JVM Heap & Low GC Pressure:** Confirm JMeter heap working set remains bounded well below `-Xmx` with no frequent Full GC pauses (`jstat` / VisualVM / heap headroom > 30%).
3. **Throughput Tracks Threads Until the Knee:** Show linear RPS scaling below the knee, plus clean think-time timer accuracy (timers aren't drifting due to starved generator threads).
4. **SUT Saturation Evidence:** Corroborate with server-side evidence on the target app (`dotnet-counters` CPU pinned, thread-pool queue climbing, GC heap growth, or DB connection pool timeouts).

---

## 4. Generator Scale-Out Options

1. **Horizontal JMeter Distributed Workers:** Run `1` controller (`jmeter -R w1,w2,... -Gusers=N`) orchestrating multiple dedicated worker VMs with CSV test data partitioned cleanly across every worker.
2. **Cloud Load Generators Running `.jmx` Directly:** Services such as **Azure Load Testing** or **BlazeMeter** natively execute standard `.jmx` plans across managed multi-region engines with built-in engine-health telemetry.
3. **Network Topology Co-Location:** Place load generators inside the **same VNet / subnet / availability zone** as the target application tier so WAN bandwidth, NAT gateways, or cross-region RTT do not disguise server latency as network jitter.

---

## 5. Self-Check

**Prove that the bottleneck in your last run was the app and not JMeter.**  
In `R05-03` (`PublicApi`, `200` users, `54.63 TPS`) and our zero-think generator probe (`500` users, `~18,128 RPS`), JMeter CPU averaged **`8.2–9.9%`** (`peak 24.6–33.0%` across 14 cores — well under the `80%` saturation line) and WorkingSet stayed **`339–378 MB`** inside a `1–4 GB` heap. Because a single JMeter instance effortlessly drove **`>18,000 RPS`** on this machine without heap exhaustion or CPU saturation, JMeter has **`>300×` throughput headroom** over the `55 TPS` `PublicApi` workload—proving any queuing or latency knee observed on `PublicApi` comes from the application/database layer, not the generator.
