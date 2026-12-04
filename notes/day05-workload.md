# Day 05 - Workload Modelling (`D5.2`)

## 1. Little's Law & Concurrency Sizing

$$N = \lambda \times (R + Z)$$

- $N$: Concurrent virtual users
- $\lambda$: Target throughput (Requests or Transactions per Second)
- $R$: Average response time (seconds)
- $Z$: Think time between actions (seconds)

**Target Workload Calculation:**
Given target throughput $\lambda = 20\text{ TPS}$, average response time $R = 1\text{ s}$, and think time $Z = 4\text{ s}$:

$$N = 20 \times (1 + 4) = 100\text{ concurrent virtual users}$$

Without think time ($Z = 0$), the same 100 virtual users would attempt $100 / 1 = 100\text{ RPS}$ (a 5x overload). Think time is mandatory in realistic closed-loop tests so thread count reflects real user pacing rather than artificial request flooding.

---

## 2. Target Mix Table (`20 TPS` at `60 / 25 / 15`)

| Flow | Endpoint(s) | Mix % | Target TPS | Target RPM |
| :--- | :--- | :---: | :---: | :---: |
| List Catalog Items | `GET /api/catalog-items` | 60% | 12.0 | 720 |
| Get Item by ID | `GET /api/catalog-items/{id}` | 25% | 5.0 | 300 |
| Create + Update Item | `POST /api/catalog-items` + `PUT /api/catalog-items` | 15% | 3.0 | 180 |
| **Total** | | **100%** | **20.0** | **1,200** |

*Note:* The 15% write transaction executes both `POST` and `PUT` inside one iteration of the 15% branch (`3.0` transaction cycles/sec = `3.0` Create + `3.0` Update HTTP requests/sec when counted individually). In `scripts/eshop-api-main.jmx`, `ThroughputController` uses `percentThroughput` (`60.0` / `25.0` / `15.0`, `perThread=false`) to enforce this distribution.

---

## 3. Closed vs. Open Workload Models

| Aspect | Closed Workload Model | Open Workload Model |
| :--- | :--- | :--- |
| **Control Variable** | Number of active virtual users ($N$) | Arrival rate ($\lambda$, requests/sec) |
| **Real-World Analogy** | Bounded office staff, kiosk operators, logged-in portal users | Public storefront, unthrottled REST APIs, webhook bursts |
| **Under Slowdowns ($R \uparrow$)** | Throughput drops ($\lambda = N / (R + Z)$) — coordinated omission risk | Throughput attempts to hold $\lambda$, concurrency queues up ($N \uparrow$), exposing true saturation |
| **JMeter Elements** | Thread Group, Concurrency Thread Group, Ultimate Thread Group | Arrivals Thread Group, Throughput Shaping Timer + Concurrency Thread Group |

Because `CatalogItemListPagedEndpoint` contains an explicit `Task.Delay(1000)` (~1s per list call) and our script uses 2–4s think time, a closed `ConcurrencyThreadGroup` caps per-user throughput around $0.2\text{–}0.25\text{ TPS/user}$ in steady state until the server saturates.

---

## 4. Load Test Phases

1. **Ramp-Up:** Gradually adds users in steps (e.g., 5 steps over 30s) to avoid thundering-herd login spikes (`POST /api/authenticate`), warm .NET JIT / DB connection pools, and check early stability.
2. **Steady State (`Hold` >= 300s):** Holds target concurrency long enough for p90/p95/p99 percentiles and GC cycles to stabilize rather than skewing metrics with startup noise.
3. **Ramp-Down:** Allows in-flight transactions to complete cleanly without artificial socket resets (`Connection reset` errors at test teardown).

---

## 5. Thread Group & Timer Plugin Verification (`TodoApi`)

Verified installed JMeter plugins (`jmeter-plugins-casutg-3.1.1` and `jmeter-plugins-tst-2.6`) in a short non-GUI probe against `TodoApi` (`0.00%` error across 340 samples in 17s):

| Label | Plugin Element | Config Summary | Samples | OK | Fail | Span (ms) | Avg (ms) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `01_ConcurrencyTG_GET_/lab/delay/100` | `ConcurrencyThreadGroup` | `Target=10`, `RampUp=2s`, `Steps=2`, `Hold=2s` | 192 | 192 | 0 | 3,929 | 110.2 |
| `02_UltimateTG_GET_/lab/delay/100` | `UltimateThreadGroup` | `Threads=8`, `Startup=1s`, `Hold=2s`, `Shutdown=1s` | 111 | 111 | 0 | 3,716 | 108.2 |
| `03_ArrivalsTG_GET_/lab/delay/50` | `ArrivalsThreadGroup` | `Target=5/s`, `Hold=3s`, `ConcurrencyLimit=20` | 15 | 15 | 0 | 2,796 | 59.9 |
| `04_ShapingTimer_GET_/lab/delay/50` | `VariableThroughputTimer` + Thread Group | `5->10->5 RPS` across `3s` | 22 | 22 | 0 | 3,497 | 60.5 |

- `ConcurrencyThreadGroup` gives clean stepped ramp-ups without creating unused thread objects up front.
- `UltimateThreadGroup` cleanly models multi-wave spikes/soaks on one timeline.
- `ArrivalsThreadGroup` held exact `5/s` arrival pacing (`15` requests over `~2.8s`) independent of response latency.
- `Throughput Shaping Timer` (`VariableThroughputTimer`) is best paired with `ConcurrencyThreadGroup` (with enough spare threads) to keep a schedule-driven RPS ceiling.

---

## 6. Closed-Notes Check

- **Which thread group for a step-up load test vs. a fixed-TPS test, and why?**  
  Use **`ConcurrencyThreadGroup`** for step-up closed load tests because `RampUp` + `Steps` + `Hold` cleanly add concurrent threads in controlled plateaus without allocating all threads upfront. Use **`ArrivalsThreadGroup`** (or **`ConcurrencyThreadGroup` + `VariableThroughputTimer` / Throughput Shaping Timer**) for fixed-TPS tests because arrival rate ($\lambda$) stays pinned to a requests-per-second schedule regardless of response-time slowdowns.

- **Why is "50 concurrent users" NOT the same as "50 RPS"?**  
  Because RPS depends on both response time ($R$) and think time ($Z$) via Little's Law ($\lambda = N / (R + Z)$). Fifty concurrent users only produce 50 RPS if every user finishes a request and immediately starts the next one in exactly 1.0 second total cycle time ($R + Z = 1\text{ s}$). With a 1-second server response and 4 seconds of think time, 50 concurrent users generate $50 / (1 + 4) = 10\text{ RPS}$; if response time degrades to 9 seconds, the same 50 users drop to $50 / (9 + 4) \approx 3.85\text{ RPS}$.
