# Day 4 Self-Check (D4.0 - D4.8)

Closed-notes answers covering every Day 4 topic, observed behaviors from running the scripts, and SOP 7.2 design choices.

## 1. Speed-Script Warm-Up: What did you build first, and why? (D4.0)

I built the global test scaffolding first: `User Defined Variables` (`host`, `port`), `HTTP Request Defaults`, and the root `HTTP Header Manager` (`Content-Type: application/json` and `Authorization: Token ${authToken}`), followed immediately by `01_POST_/api/users` and `02_POST_/api/users/login` with JSON Extractors and `NOT_FOUND` checks. Getting base routing, authentication, and header injection verified first means every downstream authenticated request (`GET /api/user`, `PUT /api/user`) works on the first run instead of failing with `401 Unauthorized` across the whole plan.

---

## 2. Show a `200 OK` that is a failure. Why does that matter in a load test? (D4.1)

In `scripts/day04-assertions-lab.jmx` (`Part B`), `07_FAIL_ResponseAssertion_200OK_SoftError` receives HTTP **`200 OK`** with body `{"error":"not found"}`, and `08_FAIL_JSONAssertion_200OK` receives **`200 OK`** with `{"status":"failed","count":0}`, yet both are marked **`success = false`** by the `Response Assertion` and `JSON Assertion`. Similarly, `09_FAIL_DurationAssertion` (`516 ms` > `150 ms` limit) and `10_FAIL_SizeAssertion` (`2,048` bytes when `< 500` expected) both returned HTTP `200 OK` and were flagged as failures.

This matters because APIs and web pages frequently return `200 OK` for application-level errors (validation pages, `"Login"` redirects, soft JSON error objects, or truncated responses). Without content, JSON, size, and duration assertions, a broken test script runs faster and reports **`0%` errors** while failing every real user transaction.

---

## 3. Which timer gives a fixed TPS, and does it still work when the app is slower than the pacing? (D4.2)

`Constant Throughput Timer` (target specified in samples per minute) and `Precise Throughput Timer` (Poisson arrival schedule at fixed samples per second/period) control target TPS by adding dynamic client-side delays between iterations.

**No—it stops maintaining target TPS when the app is slower than the pacing interval.** Timers can only *wait* between requests; they cannot force a slow server to respond faster or spawn new users past the Thread Group's thread limit. If `10` threads target `10 TPS` (`1 s` pacing) and server response time rises to `2.5 s`, every thread stays blocked inside the HTTP call, wait time drops to `0 ms`, and throughput caps at $10 / 2.5 = 4\text{ TPS}$.

---

## 4. What does `Generate parent sample` on a `Transaction Controller` change in the report? (D4.3)

- **When `Generate parent sample` is checked (`parent = true`):** JMeter hides individual child HTTP samplers from top-level summary tables and rolls them up into **one aggregated business transaction row** (e.g., `TX_07_CreateAndReadTodo`), whose elapsed time equals the sum of its child samplers (`07a_POST` + `07b_GET`), excluding timers when `Include duration of timer...` is unchecked. Reports focus cleanly on business steps (`TX_01_Browse`, `TX_05_Checkout`) instead of raw HTTP plumbing.
- **When unchecked (`parent = false`):** Each child HTTP request appears individually alongside an extra synthetic transaction row, inflating total sample counts (`TOTAL`) in Aggregate/Summary reports.

---

## 5. Why Groovy and not BeanShell, and what do `vars`, `props`, and `prev` give you? (D4.4)

- **Why Groovy (`JSR223` + `Cache compiled script` checked) over BeanShell:** Groovy compiles scripts to JVM bytecode once and caches the compiled class across thousands of thread iterations (via `cacheKey`), executing orders of magnitude faster with much lower GC/CPU pressure on the load generator. BeanShell interprets scripts slowly on every call, leaks memory under high concurrency, and easily becomes the load-generator bottleneck before the app even breaks a sweat.
- **What the core JSR223 objects give you:**
  - `vars` (`JMeterVariables`): Read/write variables private to the current thread (`vars.get('sentTitle')`, `vars.put('slug', ...)`).
  - `props` (`Properties`): Read/write JVM-global JMeter properties shared across all threads and Thread Groups (e.g., passing `d44_email` registered in `setUp` to the main users).
  - `prev` (`SampleResult`): Inspect the previous sampler's HTTP response body (`prev.getResponseDataAsString()`), status code (`prev.getResponseCode()`), latency, or headers inside PostProcessors and Assertions.

---

## 6. Why model browsers and buyers separately instead of one long script? (D4.5)

In real e-commerce workloads, only a small fraction of traffic finishes checkout while most traffic reads the catalog (`70%` Browse vs. `30%` Buy). Putting everything in one monolithic linear script forces `100%` of users through Login, Basket writes, and Checkout—overloading write/payment database locks unrealistically while under-testing catalog queries and caches. Separating them via `Throughput Controller`s preserves real read/write database ratios, models accurate concurrency (`70` Browse vs. `30` Checkout transactions per `100` iterations), and keeps step-level `p95` SLA checks independent.

---

## 7. How should a `429` and a `500` each appear in your report, and what does each tell the team? (D4.6)

Both **`429`** and **`500`** must show up as **assertion/status failures** in Error % and be broken out by HTTP status code in the Top Errors table—never hidden:
- **`429 Too Many Requests`:** Shows that a configured rate-limiting policy (like our `10` requests / `10 s` fixed window on `TodoApi`) actively shed excess traffic (`2.3 ms` fast rejections). Tells the team either the test traffic exceeded realistic per-user/IP thresholds or production rate limits are tighter than business TPS targets.
- **`500 Internal Server Error`:** Shows an unhandled server crash (exception, DB deadlock, pool exhaustion). Tells the team the application broke functionally under load and needs stack-trace/log fixes before release.

---

## 8. The login form changes in the next release. How many files do you change? (D4.7)

With modular scripts built from reusable `Test Fragment`s and `Module Controller`s (`scripts/suite/eshop-suite.jmx`), you only update **1 place—the `TF_Login` fragment** (or single `frag-login` module file). Every scenario or mix (`Browse`, `Buy`, smoke suite, load suite) that invokes Login via a `Module Controller` picks up the change automatically without copying selectors or correlation extractors across multiple files.
