# Day 10 Self-Review Question Bank (`D10.6` — Section 15)

> **Scope:** Questions **`1–12`** (concept, tooling, and release-window incident scenarios) are answered and self-checked against Section `15`'s key points below.
> Questions **`13–15`** require actual `release-2` execution telemetry from `D10.2` and remain **pending** until L&D shares the `release-2` package.

---

### Question 1
**Prompt:** Walk through JMeter's execution order and scoping. Where do you put an extractor used by one request?

- **Answer:** Within any scoped controller/thread group, JMeter executes elements in strict hierarchy: **Configuration Elements -> Pre-Processors -> Timers -> Sampler -> Post-Processors -> Assertions -> Listeners**. Config elements, timers, assertions, and listeners apply hierarchically to their siblings and descendant samplers unless placed directly inside a single sampler. A Post-Processor extractor (JSON/Regex/Boundary Extractor) needed by only one HTTP request must be placed **directly as a child of that specific HTTP Sampler** so it runs immediately after that sampler's response and does not needlessly parse or overwrite variables on every other request in the scope.
- **Key-Point Comparison:** Covered exact order (`Config -> Pre-Processors -> Timers -> Sampler -> Post-Processors -> Assertions -> Listeners`) and single-sampler child placement. *Check:* Complete.

---

### Question 2
**Prompt:** A recorded ASP.NET Core form flow fails on replay. What do you check first, and how do you fix it?

- **Answer:** First inspect the failing `POST` response (usually `400 Bad Request` or silent redirect back to login/form) and check for missing cookies and stale `__RequestVerificationToken` antiforgery tokens captured during recording. Fix it cleanly in two steps: (1) add an **HTTP Cookie Manager** at Test Plan / Thread Group scope so session and `.AspNetCore.Antiforgery.*` cookies travel automatically across requests, and (2) add a **CSS Selector or Regex Extractor** as a child of the preceding `GET` form sampler to dynamically extract `__RequestVerificationToken` (`input[name=__RequestVerificationToken]` / `value`), inject `${__RequestVerificationToken}` (URL-encoded if sent as form body) into the `POST` body, and attach a **Response Assertion** verifying the extracted token is not the default error value (and the `POST` redirects/completes without remaining on an error state).
- **Key-Point Comparison:** Covered antiforgery token from rendered form + Cookie Manager + extract, send back, and assert not-default value. *Check:* Complete.

---

### Question 3
**Prompt:** NFR: 50 TPS, 0.5 s response time, 2 s think time. How many users, and which thread group?

- **Answer:** By Little's Law (`N = λ × (R + Z)`), total cycle time per iteration is `0.5 s + 2.0 s = 2.5 s`. Reaching `50 TPS` requires `50 × 2.5 = 125` concurrent users.
  - Use a **closed model** (`Thread Group` / `Concurrency Thread Group` with `125` threads and `2 s` Timer) when emulating a finite active user pool that backs off if response time grows (note: if response time jumps from `0.5 s` to `2.5 s`, throughput drops instead of queueing endlessly).
  - Use an **open model** (`bzm - Arrivals Thread Group` or a `Constant Throughput Timer` / `Precise Throughput Timer` driving `50 req/s` with headroom threads) when the SLA specifically requires holding an external arrival rate of `50 TPS` regardless of whether server response time degrades.
- **Key-Point Comparison:** Covered `50 × 2.5 = 125` users plus exact trade-off between closed model (with think time) and open model (Arrivals / throughput-shaping timer). *Check:* Complete.

---

### Question 4
**Prompt:** p95 rose 15% between two baseline runs with no code change. What do you do?

- **Answer:** Treat a `15%` run-to-run swing on identical builds as **measurement noise, not a regression**, until proven otherwise. First audit run validity: check environment parity (background CPU/Windows updates/sleep), database state growth or uncleaned `tearDown` rows, whether the app process was restarted cleanly between runs (cold JIT/cache vs warm), and load-generator CPU/memory health. Then execute repeat runs (`3+` per build under identical conditions), measure the baseline-to-baseline spread (`max - min / median`), set the real-regression threshold above observed baseline variance (plus requiring candidate runs to dominate all baseline runs cleanly), and never raise a regression defect from a single noisy run.
- **Key-Point Comparison:** Covered treating as noise until proven, checking env/data/restarts/generator, rerunning, deriving threshold from variance, and not calling a regression prematurely. *Check:* Complete.

---

### Question 5
**Prompt:** How do you prove the load generator is not the bottleneck?

- **Answer:** Present four pieces of evidence together: (1) load-generator host CPU stayed comfortably below `~80%` (`Process\\% Processor Time` / Task Manager without saturation), (2) JMeter's JVM heap stayed stable without frequent full GC pauses (`jmeter.bat` `-Xms/-Xmx` headroom), (3) client throughput (`TPS`) scaled linearly with active threads up to the saturation knee while think times executed on schedule, and (4) server-side telemetry (API CPU, thread-pool queue length, DB I/O, or connection pool) clearly shows the application reaching a limit. If one generator approaches CPU/heap limits, split load across distributed workers or move generators off the app host onto separate VMs on the same low-latency network.
- **Key-Point Comparison:** Covered generator CPU `< ~80%`, stable JVM heap, throughput tracking threads until the knee, server showing saturation, and distributing workers when needed. *Check:* Complete.

---

### Question 6
**Prompt:** Thread-pool starvation vs high CPU: how do the counters differ?

- **Answer:** Under **thread-pool starvation** (typically sync-over-async `.Result`/`.Wait()` or blocking I/O), `ThreadPool Queue Length` grows rapidly while `ThreadPool Thread Count` rises slowly (~`1–2` threads/sec hill-climbing), host/process **CPU stays moderate or even low** because threads are blocked waiting rather than computing, and request latency spikes as work waits in the queue. Under **high CPU** (tight loops, heavy regex, serialization/hashing, excessive GC), **process CPU pins near `90–100%`** per core while threads are actively executing work, `ThreadPool Queue Length` may stay relatively small unless concurrency exceeds core count, and `dotnet-trace` reveals hot user methods consuming CPU ticks rather than `Monitor.Wait` / `Task.Wait`.
- **Key-Point Comparison:** Covered queue length growth, slow thread climb, moderate CPU vs pinned CPU with low queue. *Check:* Complete.

---

### Question 7
**Prompt:** Response time climbs steadily in a soak test. What separates a memory leak from a growing database?

- **Answer:** Plot client `p95`, `.NET` memory counters (`GC Heap Size`, `Gen 2 GC Count`, `Working Set`), and database duration/row counts on **one aligned timeline**. A **memory leak** shows `GC Heap Size` and `Private Bytes` climbing continuously over the hour even after Gen 2 collections fail to reclaim heap (stair-step/sawtooth floor trending monotonically upward) accompanied by rising `% Time in GC`. A **growing database** shows `GC Heap Size` remaining flat/sawtooth with healthy Gen 2 reclamation while SQL `Query Store` metrics (`avg_duration`, `avg_logical_reads`) and table row counts climb alongside the slow endpoint's `p95` (for example, clustered-index scans reading ever more pages).
- **Key-Point Comparison:** Covered GC heap / Gen 2 / working set trend vs Query Store duration and row counts on one shared timeline. *Check:* Complete.

---

### Question 8
**Prompt:** Timeouts at 100 users; logs say the pool's max size was reached. Explain and recommend.

- **Answer:** This is **SQL connection-pool exhaustion** (`InvalidOperationException` / timeout waiting for a pooled connection before `Connect Timeout`). All connections up to `Max Pool Size` are simultaneously checked out—caused by an artificially tiny `Max Pool Size`, slow/unindexed SQL queries holding connections open too long under load, or undisposed `DbContext`/`SqlConnection` objects leaking connections. Recommend: (1) check/restore `Max Pool Size` sizing alongside concurrency, (2) verify every connection/`DataReader`/`DbContext` is deterministically disposed (`using`), and (3) optimize slow queries holding connections (indexes, `AsNoTracking()`, shorter transaction scopes), then retest at `>= 100` users to verify zero exceptions and recovered `p95`.
- **Key-Point Comparison:** Covered pool exhaustion mechanism, small pool size, long-held queries, undisposed connections, and fix + retest verification. *Check:* Complete.

---

### Question 9
**Prompt:** The Lighthouse score dropped from 92 to 84 on the new release. What do you check before raising a bug?

- **Answer:** First confirm whether the drop is real measurement variance or reproducible: (1) take the **median of at least 5 runs** (not a single noisy run) using the **exact same Lighthouse version, preset (desktop vs mobile), and idle machine**, (2) inspect **which weighted metric drove the drop** (`TBT` `30%`, `LCP` `25%`, `CLS` `25%`, `FCP` `10%`, `Speed Index` `10%`), (3) separate **TTFB** (`document-latency-insight` / back-end delay pushing FCP and LCP later) from **front-end execution** (new JS blocking `TBT`, unoptimized hero image delaying `LCP`, missing dimensions causing `CLS`), and (4) correlate any TTFB increase with back-end load/API telemetry before filing the bug with exact component attribution.
- **Key-Point Comparison:** Covered median of 5, same version & settings, identifying which metric moved (LCP/TBT/CLS), separating TTFB vs front end, and back-end correlation. *Check:* Complete.

---

### Question 10
**Prompt:** Lab vs field data: what is the difference, and which do you have on this project?

- **Answer:** **Lab data** (such as Lighthouse CLI / DevTools) captures simulated page loads on one machine with controlled network/CPU throttling—reproducible for CI/debugging regressions, **cannot directly measure INP** on a static load (using **TBT** as the lab proxy, unless scripted with Puppeteer **timespan** interactions). **Field data** (RUM / Chrome User Experience Report **CrUX** / PageSpeed Insights field panel) measures real users across real devices, networks, and caches at the 75th percentile, including true **INP**. On this local internal project (`eShopOnWeb` / `TodoApi` on localhost), there is no public CrUX traffic, so we **only have lab data** (5-run Lighthouse medians + Lighthouse user-flow `timespan` for logged-in INP/TBT).
- **Key-Point Comparison:** Covered Lighthouse simulated single loads (lab) vs CrUX/RUM real users (field), plus why INP requires field data or a timespan flow and which exists on this project. *Check:* Complete.

---

### Question 11
**Prompt:** The test environment has half of production's capacity. How do you report results?

- **Answer:** Explicitly document the smaller capacity in **Limitations** and **Environment** and **never extrapolate capacity linearly** (2x vCPUs does not automatically yield 2x TPS due to locks, DB I/O, GC, and shared pool bottlenecks). Instead: (1) compare **Baseline vs Release on the same environment** under identical test setup to detect relative latency/resource regressions, (2) report **which resource saturated first** at the smaller environment's knee (`CPU`, DB I/O, memory, or thread pool), and (3) state clearly what can be signed off (absence of regressions, scaling shape, query plans) vs what cannot be proven (exact production peak RPS).
- **Key-Point Comparison:** Covered stating the limitation, no linear extrapolation, baseline-vs-release comparison on identical hardware, and naming the limiting resource. *Check:* Complete.

---

### Question 12
**Prompt:** At 08:40 in the release window the error rate hits 12%. Walk through the next 10 minutes.

- **Answer:**
  1. **Abort & Preserve (`08:40–08:42`):** Stop the load test per stop criteria (`>= 5%` error breach) while preserving the partial `.jtl`, `dotnet-counters` CSV, and stdout/stderr logs before killing or restarting the app.
  2. **Triage Error Layer (`08:42–08:46`):** Inspect `.jtl` failure messages (`401/403` vs `404` vs `500` vs connection reset), check server logs for stack traces (`SqlException` / pool timeouts), verify generator CPU `< 80%`, and verify environment parity (DB reachable, seeded rows intact, right build/connection string).
  3. **Communicate & Plan (`08:46–08:50`):** Send a `STOPPED` status block (`[PERF] <release> — STOPPED — 08:40`) to the Release Manager and Dev Lead citing affected transactions, `12%` error rate, HTTP error/log evidence, and next action (escalate code/env fault or clean test data/script and schedule rerun before verdict deadline).
- **Key-Point Comparison:** Covered stopping per criteria, preserving/capturing evidence, checking env/data/script, sending status + escalating to Dev Lead / Release Manager, and deciding on rerun. *Check:* Complete.

---

### Questions 13–15 (Analysis — Pending `release-2` Package)

| # | Question | Status |
| :---: | :--- | :--- |
| **13** | Analysis (your own `release-2` run): what happened, and when? | `[PENDING: Requires release-2 runs in D10.2]` |
| **14** | Analysis: which server metric explains it, and how confident are you? | `[PENDING: Requires release-2 dotnet-counters / Query Store / logs]` |
| **15** | Analysis: what do you tell the dev lead, in two sentences? | `[PENDING: Requires release-2 root cause from D10.2–D10.4]` |
