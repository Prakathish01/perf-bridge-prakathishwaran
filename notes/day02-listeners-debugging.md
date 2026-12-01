# Listeners and Debugging Notes

Notes from running `scripts/day02-core-lab.jmx` at **5 threads × 20 loops** (100 main iterations + 20 `setUp` + 20 `tearDown` = 740 total samples), defining all Aggregate Report columns, testing Debug elements, and tracing a broken request in `jmeter.log`.

---

## 1. Listeners Tested
- **View Results Tree:** Displays each individual request/response headers, body, and assertion result. Used **only** during 1–5 user debugging; kept disabled under load.
- **Summary Report:** Lightweight table showing sample count, average, min, max, error %, throughput, and KB/sec (lower memory than Aggregate Report because it does not store every sample for percentiles).
- **Aggregate Report:** Calculates full latency percentiles (`90%`, `95%`, `99%`) per sampler/transaction alongside throughput and error rates.
- **Simple Data Writer:** Streams raw sample records directly to a `.jtl` file on disk (`results/day02-simple-writer.jtl`) without rendering UI tables.

### 5 Threads × 20 Loops Sample Run (`TodoApi` Release Mode)
| Sampler Label | # Samples | Errors | Avg (ms) | Min (ms) | p90 (ms) | Max (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `00_POST_/todoitems (Seed)` | 20 | 0 | 9.0 | 1 | 4 | 130 |
| `01_GET_/todoitems?complete=false` | 100 | 0 | 2.2 | 1 | 4 | 10 |
| `02_POST_/todoitems` | 100 | 0 | 1.9 | 1 | 3 | 5 |
| `03_PUT_/todoitems/{id}` | 100 | 0 | 2.6 | 0 | 4 | 57 |
| `04_DELETE_/todoitems/{id}` | 100 | 0 | 2.1 | 0 | 3 | 11 |
| `05_POST_/lab/echo` | 100 | 0 | 1.3 | 0 | 2 | 13 |
| `06_GET_/lab/delay/5000 (2s Timeout)` | 100 | 100 *(expected 2s timeout)* | 2004.9 | 2000 | 2012 | 2020 |
| `07_GET_/lab/payload/500` | 100 | 0 | 11.6 | 3 | 26 | 32 |
| `99_DELETE_/todoitems (Cleanup)` | 20 | 0 | 1.7 | 1 | 3 | 5 |

### Aggregate Report & Summary Report Screenshots
![Day 02 Aggregate Report](./day02-aggregate-report.png)

![Day 02 Summary Report](./day02-summary-report.png)

---

## 2. Aggregate Report Columns Defined

- **# Samples:** Total number of requests executed with that sampler/transaction label.
- **Average:** Arithmetic mean response time (in ms) across all samples for that label.
- **Median:** The 50th percentile (middle value) response time—half the requests were faster, half were slower.
- **90% Line:** The 90th percentile response time—90% of samples finished at or below this value.
- **95% Line:** The 95th percentile response time—95% of samples finished at or below this value (primary SLA/NFR latency metric).
- **99% Line:** The 99th percentile response time—captures severe tail latency experienced by the slowest 1% of requests.
- **Min:** The fastest single response time (ms) observed for that label.
- **Max:** The slowest single response time (ms) observed for that label.
- **Std. Dev.:** Standard deviation (ms)—measures how widely response times are spread around the average (high Std. Dev. means inconsistent latency).
- **Error %:** Percentage of samples that failed (HTTP 4xx/5xx, network timeout, or failed assertion).
- **Throughput:** Requests processed per second (or per minute/hour if very slow) calculated over the test duration.
- **Received KB/sec:** Network download bandwidth consumed from the server in kilobytes per second.
- **Sent KB/sec:** Network upload bandwidth sent from JMeter to the server in kilobytes per second.

---

## 3. Debugging Tools & Broken Request in `jmeter.log`

- **Debug Sampler & Debug PostProcessor:** Added to inspect live thread variables (`${createdTodoId}`), JMeter properties (`${__P(users)}`), and sampler response properties inside View Results Tree without guessing variable state.
- **Log Level:** Raised HTTP logging to `DEBUG` (via Log Viewer / `-Lorg.apache.jmeter.protocol.http=DEBUG -Lorg.apache.http=DEBUG`) to trace exact TCP connection pooling and request dispatch steps.
- **Intentional Failure Trace:** Overrode the target port to an unused port (`-Jport=59999`) so every HTTP request failed cleanly. Inspecting the log (`results/day02-broken2.log` / `jmeter.log`) revealed the exact root cause:
  ```text
  2026-12-01 15:39:29,061 DEBUG o.a.j.p.h.s.HTTPHC4Impl: Start : sample http://127.0.0.1:59999/todoitems method POST
  2026-12-01 15:39:29,144 DEBUG o.a.j.p.h.s.HTTPHC4Impl$JMeterDefaultHttpClientConnectionOperator: Connecting to /127.0.0.1:59999
  2026-12-01 15:39:29,149 DEBUG o.a.j.p.h.s.HTTPHC4Impl: IOException
  org.apache.http.conn.HttpHostConnectException: Connect to 127.0.0.1:59999 [/127.0.0.1] failed: Connection refused
  Caused by: java.net.ConnectException: Connection refused
  ```

### Broken Request & Debug Sampler / Log Viewer Screenshots
![Broken Request in View Results Tree](./day02-broken-request.png)

![Debug Sampler and Log Viewer](./day02-debug-log-viewer.png)

---

## Self-Check
**Why must View Results Tree be disabled under load, and where do results go instead?**
View Results Tree buffers full request and response headers and bodies for every sample in JVM memory, which rapidly exhausts RAM (`OutOfMemoryError`) and starves the load generator's CPU during real tests. Under load, GUI listeners must be disabled and results streamed directly to a lightweight `.jtl` CSV file via the CLI `-l` flag (or `Simple Data Writer`) for post-run HTML dashboard generation (`-e -o` / `-g`).
