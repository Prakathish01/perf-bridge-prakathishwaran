# Error Handling: HTTP 500, Timeouts, Rate Limiting (429), and Loop Recovery (D4.6)

Notes and live test measurements for handling server errors (`500`), timeouts (`SocketTimeoutException`), ASP.NET Core rate-limiting (`429 Too Many Requests`), and `Result Status Action Handler` loop restarts in JMeter against `TodoApi` (`Release` build on `http://127.0.0.1:5050`).

## 1. Error Scenarios Tested & Observed

### A. HTTP 500 Internal Server Error + Result Status Action Handler (`Start Next Thread Loop`)
- **Endpoint:** `GET /lab/status/500` followed by `GET /lab/status/200` (`02_SHOULD_SKIP_After500`), running `2` iterations under `ResultAction` configured to **`Start Next Thread Loop`** (`action = 4`).
- **Observed:** `01_GET_/lab/status/500` failed both iterations with HTTP `500` (`14 ms` avg), caught by the `Response Assertion` (`Expected 200 OK`). Because `Result Status Action Handler` interrupted the iteration immediately on error, `02_SHOULD_SKIP_After500` executed **`0` times** instead of crashing into downstream requests with broken state.
- **Why this matters in projects:** When `Login` or `Create Basket` fails mid-journey, continuing to `Checkout` or `Logout` floods the report with misleading cascading `401`/`404` failures. Using `Result Status Action Handler -> Start Next Thread Loop` stops the broken iteration cleanly and lets the virtual user start a fresh session on the next loop.

### B. Client Timeout & Latency SLA Failure (`/lab/delay/3000`)
- **Configuration:** `HTTP Request Defaults` with `response_timeout = 1500 ms` + `Duration Assertion <= 2000 ms` calling `GET /lab/delay/3000`.

- **Observed:** JMeter aborted waiting at **`1,503 ms`** with `Non HTTP response code: java.net.SocketTimeoutException` (`Read timed out`, `success = false`).
- **Why this matters:** Never leave JMeter's `Response Timeout` blank in real load tests—otherwise hanging backend threads freeze virtual users indefinitely until the test plan stalls. Setting bounded connect (`2–5 s`) and response timeouts (`10–15 s`) turns stuck connections into visible timeout errors, while `Duration Assertion` enforces tighter business SLAs (for example `<= 2000 ms`) even when the HTTP socket succeeds.

### C. ASP.NET Core Rate Limiting (`429 Too Many Requests`)
- **Code added to `apps/TodoApi/Program.cs`:** Registered ASP.NET Core's built-in rate limiter (`AddRateLimiter` with `RejectionStatusCode = 429` and a fixed window `"fixed"` allowing `10` requests per `10 seconds`, `QueueLimit = 0`) applied to `/lab/ratelimit`.
- **Workload:** Hit `GET /lab/ratelimit` with **`20` threads × `2` loops (`40` requests total in `< 2 s`)**.
- **Observed:**
  - `10` requests succeeded with **`200 OK`** (`4.8 ms` avg).
  - `30` requests were rejected immediately by Kestrel middleware with **`429 Too Many Requests`** (`2.3 ms` avg), caught by the `200 OK` Response Assertion.
  - Because rejected requests hit the lightweight rate-limiter middleware before touching database or application handlers, `429` responses are fast (`2.3 ms`)—another case where inspecting error codes matters more than looking at fast average latency alone.

---

## 2. Error Comparison Summary

| Scenario | Samples | Response / Exception | Avg Time | How Caught |
|---|---:|---|---:|---|
| `GET /lab/status/500` (with `ResultAction`) | 2 (downstream skipped: 0 run) | `500` | `14 ms` | `Response Assertion` + `Start Next Thread Loop` |
| `GET /lab/delay/3000` (`1500 ms` socket timeout) | 1 | `SocketTimeoutException` | `1,503 ms` | HTTP `response_timeout` + `Duration Assertion` |
| `GET /lab/ratelimit` (`20×2` burst vs `10/10s`) | 40 (`10` OK, `30` rejected) | `200` / `429` | `4.8 ms` / `2.3 ms` | `Response Assertion` (`Expected 200`) |

---

## 3. Self-Check

**How should a `429` and a `500` each appear in your report, and what does each tell the team?**

Both **`429`** and **`500`** must appear as **failed requests (counted in Error % and grouped separately by HTTP status code in the Top Errors table)**—never swallowed or ignored. However, they tell the engineering and ops team completely different things:
- **`429 Too Many Requests`** tells the team that a **protective throttling gate / API gateway / rate limiter fired intentionally** because client request rate exceeded configured quotas (or that the load test exceeded per-user/IP rate limits expected in production). The app stayed healthy and shed excess load fast (`2.3 ms`). If unexpected during normal target TPS, either the limit is set too low or test traffic isn't distributed across enough client IPs/tokens.
- **`500 Internal Server Error`** indicates an **unhandled server crash or backend failure** (unhandled exception, database deadlock, exhausted connection pool, null reference) under load. It is a product stability defect that requires server logs/stack traces and code fixes before release.
