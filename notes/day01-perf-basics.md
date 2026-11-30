# Performance Engineering Foundations

Notes covering core performance testing principles, terminology, lifecycle, and hand calculations.

## 1. Why Performance Testing Matters
We test performance to make sure our systems behave reliably before real users hit production:
- **Speed:** Responses need to be quick enough so users don't drop off or get frustrated.
- **Stability:** The application should run smoothly over long hours without crashing, slowing down, or leaking resources.
- **Scalability:** As user traffic doubles or triples, adding resources (CPU/RAM or extra instances) should handle the increase predictably.
- **Capacity:** Knowing the upper ceiling—how many users or requests per second the current architecture can take before violating SLAs.

---

## 2. Test Types and Questions Answered

- **Smoke test:** Does the script and basic plumbing run without obvious errors for 1–2 users?
- **Load test:** Can the application handle expected peak traffic while staying within acceptable response times?
- **Stress test:** At what load level does the system break, how does it fail, and does it recover gracefully once traffic drops?
- **Spike test:** How does the app react when traffic suddenly jumps 3x or 5x in seconds, and how fast does it settle down?
- **Soak (endurance) test:** Are there slow memory leaks, database connection pool leaks, or gradual performance degradation over 8 to 24 hours?
- **Volume test:** How does the system perform when tables are filled with realistic production-scale data (millions of rows) rather than an empty database?
- **Scalability test:** If we add more CPU cores or web instances, does throughput scale up proportionally?
- **Capacity test:** What is the maximum throughput (TPS) our current hardware can deliver before response times blow past our thresholds?
- **Baseline test:** What are the baseline metrics under minimal load against which future code changes will be compared?
- **Benchmark test:** How does our application compare against an industry standard or a competing product?

---

## 3. Performance Testing Lifecycle

1. **Requirements:** Identify critical business journeys and establish measurable targets (NFRs).
2. **Planning:** Define scope, test environment requirements, tools, risks, and entry/exit criteria.
3. **Workload Model:** Calculate arrival rates, concurrency, transaction mix (e.g. 70% browse, 30% checkout), and pacing using Little's Law.
4. **Scripting:** Record user flows, correlate dynamic values (tokens, cookies, IDs), parameterise test data, add think times and assertions.
5. **Environment & Test Data:** Ensure production-like infrastructure and prepare isolated test data (CSV files, database seed data).
6. **Execution:** Run tests via command line (non-GUI mode) using unique Run IDs.
7. **Monitoring:** Track client-side numbers (response times, TPS, errors) and server-side metrics (CPU, memory, threads, DB queries).
8. **Analysis:** Identify bottlenecks by correlating response time spikes with server resource constraints.
9. **Reporting:** Present clear, decision-oriented findings comparing actual numbers against NFRs.
10. **Tuning & Retest:** Work with development to address root causes and re-run tests to verify the fix.

---

## 4. NFR, SLA, SLO, and KPI

- **NFR (Non-Functional Requirement):** Technical requirement tested by the engineering team.
  - *Example:* "p95 response time of Checkout must be ≤ 800 ms at 50 TPS with < 1% errors."
- **SLA (Service Level Agreement):** Formal agreement with customers or business partners, usually with financial penalties if breached.
  - *Example:* "Monthly availability ≥ 99.9% with checkout response time < 2.0 s."
- **SLO (Service Level Objective):** Internal goal set stricter than the SLA so teams can catch problems before breaking the customer promise.
  - *Example:* "Internal engineering target: availability ≥ 99.95% with checkout response time ≤ 600 ms."
- **KPI (Key Performance Indicator):** Business metric tracked over time.
  - *Example:* "Total successful orders processed per hour" or "Average server hosting cost per 1,000 transactions."

---

## 5. Core Vocabulary

- **Virtual User (Thread):** An independent simulated user executing script steps one after another.
- **Concurrency:** How many virtual users are actively making requests or holding open connections at any given instant.
- **Transaction:** A complete business step (e.g. `TX_01_Login` or `TX_03_Checkout`) grouping one or more HTTP calls.
- **TPS (Transactions Per Second):** Number of completed business transactions per second.
- **Think Time:** The pause between actions simulating a human reading or typing.
- **Pacing:** Delay added at the end of an iteration to make sure iterations start on a regular schedule regardless of latency.
- **Ramp-Up:** Time taken to gradually spin up all virtual users to prevent an artificial spike right at the start.
- **Steady State:** The duration during which all virtual users are running and the test is at full load.
- **Response Time:** Time from the first byte sent by client to the last byte received back from the server.
- **Throughput:** Requests or transactions processed per second by the system.
- **Error Rate:** Percentage of total requests that failed: `(Failed / Total) * 100`.
- **Percentile:** Percentage of requests that completed within this duration (e.g. p95 = 500 ms means 95% of requests took 500 ms or less).
- **Bottleneck:** The slowest component (CPU, database locks, thread pool, network) holding back the whole system.

---

## 6. Hand Calculation: Response Times & What They Hide

Given 10 response times (ms): `120, 130, 125, 140, 135, 128, 132, 138, 127, 2400`

### Sorted in ascending order:
`120, 125, 127, 128, 130, 132, 135, 138, 140, 2400`

### Calculations:
- **Average:**
  $$\frac{120 + 125 + 127 + 128 + 130 + 132 + 135 + 138 + 140 + 2400}{10} = \frac{3475}{10} = 347.5\text{ ms}$$
- **Median (50th percentile):**
  Middle two values are 130 and 132:
  $$\frac{130 + 132}{2} = 131\text{ ms}$$
- **p90 (90th percentile):**
  9th value in the sorted list = **140 ms**

### What Each Value Hides:
- **Average hides:** The average is completely skewed by the 2400 ms outlier; it makes normal 130 ms requests look almost 3x slower (347.5 ms), while hiding how bad that one 2.4s request really was.
- **Median hides:** The median completely ignores tail latency; it reports a clean 131 ms and hides the fact that one user had to wait 2.4 seconds.
- **p90 hides:** The 90th percentile hides the worst 10% of users; here it says 140 ms, throwing away the 2400 ms outlier completely (only p95 or p99 would catch it).

---

## 7. USE vs RED Methods

- **USE Method (Brendan Gregg — for hardware & server resources):**
  - **Utilisation:** How busy is the resource over time (e.g. CPU at 75%).
  - **Saturation:** How much work is waiting in line (e.g. CPU run queue or thread pool queue length).
  - **Errors:** Error events reported (e.g. dropped network packets, disk write failures).

- **RED Method (Tom Wilkie — for software services & microservices):**
  - **Rate:** How many requests per second the service receives (throughput).
  - **Errors:** How many requests fail per second.
  - **Duration:** How long each request takes (latency distribution / percentiles).

---

## 8. Self-Check (Closed Notes)

**Which test type answers 'Will it handle peak traffic?', 'Does memory leak overnight?', and 'Where does it break?' — and what NFR would each need?**

- *"Will it handle peak traffic?"* -> **Load Test**.
  - **NFR:** "At peak load of 100 users (30 TPS), checkout p95 must be ≤ 800 ms with error rate < 0.1% over 1 hour."
- *"Does memory leak overnight?"* -> **Soak (Endurance) Test**.
  - **NFR:** "Under continuous load of 20 TPS over 12 hours, memory usage must stabilize within 10% after steady state with zero unhandled out-of-memory errors."
- *"Where does it break?"* -> **Stress Test**.
  - **NFR:** "The application must withstand incremental load up to 200% peak capacity before degrading; when saturated, it must return 429/503 without process crash and recover to normal within 2 minutes of load reduction."
