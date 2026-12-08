# Client-Side Metrics Reference (`D6.3`)

Concrete definitions and verified measurements from our Day 5 `PublicApi` (`R05-01`–`R05-03`) and `Conduit` (`W1-challenge`) load runs.

---

## 1. Per-Request Timing Breakdown: Elapsed vs. Latency vs. Connect Time

| Metric (`.jtl` column) | Definition | Measured Example from Day 5 |
| :--- | :--- | :--- |
| **`Connect` (Connect Time)** | Time to open the TCP socket + complete the TLS handshake (`SYN/ACK` + HTTPS cert exchange). High only on first connection per user when HTTP `Keep-Alive` is on. | In `R05-01` (`day05-smoke.jtl`), `01_POST_/api/authenticate` incurred `27–537 ms` `Connect` for initial TLS setup; subsequent keep-alive calls on `02_GET`–`05_PUT` showed `Connect = 0 ms`. |
| **`Latency` (TTFB)** | Elapsed time from sending the request until the **first byte** of the response arrives at JMeter (includes `Connect` + server processing + first packet return). | In `day05-smoke.jtl`, `01_POST_/api/authenticate` (`thread 1-1`) had `Elapsed = 943 ms`, `Latency = 935 ms` (`8 ms` to finish reading the `1,663`-byte JSON body). |
| **`elapsed` (Response Time)** | Total duration from just before sending the request until the **last byte** of the response finishes downloading (`elapsed >= Latency >= Connect`). | `02_GET_/api/catalog-items` in `R05-03` (`200u`) averaged `1,012.5 ms` `elapsed` (`1,000 ms` `Task.Delay` + DB query + full JSON page download). |

*Why this matters:* If `Connect` jumps under load, suspect ephemeral port/socket exhaustion, TLS handshake storms, or Keep-Alive disabled. If `Latency` rises while `(elapsed - Latency)` is near zero, the bottleneck is server processing or DB queries; if `(elapsed - Latency)` is large, payload size or network bandwidth is saturating.

---

## 2. Central Tendency vs. Tail Percentiles: Average, Median, p90, p95, p99

| Metric | Definition | Day 5 Example & Interpretation |
| :--- | :--- | :--- |
| **Average (`Mean`)** | Arithmetic sum of all `elapsed` values divided by sample count. Easily pulled by extreme outliers or bimodal splits. | `R05-03` (`200u`) reported an overall `Total Average = 527.0 ms` across `17,938` samples—a number matching **zero** real endpoints (`GetItem` averaged `2.1 ms` while `ListCatalog` averaged `1,012.5 ms`). |
| **Median (`p50`)** | Middle value (`50%` of requests are faster, `50%` slower). Resistant to top-end spikes. | In `W1-challenge`, `TX_02_CreateArticle` had `Median = 4.0 ms` vs. `Avg = 50.1 ms`—half of article creates were fast, hiding occasional SQLite write locks. |
| **`p90` / `p95` / `p99`** | The latency ceiling below which `90%`, `95%`, or `99%` of requests completed (`10%`, `5%`, `1%` worst tail). | In `W1-challenge`, `TX_02_CreateArticle` stayed `4.0 ms` at median but reached **`p90 = 166.0 ms`**, **`p95 = 318.0 ms`**, and **`p99 = 490.0 ms`** (`Max = 939 ms`), proving write-lock queuing affected the slowest ~10% of users. |

---

## 3. Aggregate Health: Throughput, Error Rate & APDEX

| Metric | Formula / Meaning | Day 5 Observed Example |
| :--- | :--- | :--- |
| **Throughput (TPS / RPS)** | Completed requests (or business transactions) per second: $\text{Samples} / (t_{\text{last end}} - t_{\text{first start}})$. | `PublicApi` scaled linearly across concurrency: `13.67 TPS` (`50u`, `R05-01`) -> `27.38 TPS` (`100u`, `R05-02`) -> `54.63 TPS` (`200u`, `R05-03`). |
| **Error Rate (`Error %`)** | $\frac{\text{Failed samples (HTTP error or failed assertion)}}{\text{Total samples}} \times 100$. | `0.00%` across all `31,417` HTTP requests in `R05-01`–`R05-03` and `4,474` requests in `W1-challenge` (smoke check earlier caught `400` header error on GETs and `404` delete race before load runs). |
| **APDEX** | User-satisfaction score in `[0, 1]`: $\frac{\text{Satisfied} (\le T) + 0.5 \times \text{Tolerating} (T < t \le F)}{N}$ (default `T=500 ms`, `F=1500 ms`). | In `R05-03`, `TX_01/03/04/05` all scored **`1.000`** (`p95 <= 117 ms`), while `TX_02_ListCatalog` scored **`0.500`** (`1,002–1,243 ms` due to `Task.Delay(1000)`), pulling overall APDEX to **`0.741`**. In `W1-challenge`, overall APDEX was **`0.998`**. |

---

## 4. The Saturation Curve (Knee of the Curve)

As virtual users increase from zero:
1. **Linear Zone (Below the Knee):** Throughput climbs proportionally with users ($\lambda \approx N / (R + Z)$) while response time stays flat. *Example:* `R05-01` -> `R05-02` -> `R05-03` doubled users (`50 -> 100 -> 200`), doubled TPS (`13.67 -> 27.38 -> 54.63`), and held flat `p95` (`1,019 -> 1,018 -> 1,019 ms`).
2. **Knee / Saturation Point:** A shared bottleneck (CPU, thread pool, DB connection pool, or write lock) hits `100%` capacity.
3. **Congestion Zone (Beyond the Knee):** Throughput flattens or drops while `p95`/`p99` climbs steeply and errors begin appearing (`D6.6` extends load to `400u` to locate this knee).

---

## 5. Self-Check

**Using your own data, why does `p95` tell you more than the average?**  
In `W1-challenge`, `TX_02_CreateArticle` averaged **`50.1 ms`**, which sounds completely healthy under a `100 ms` SLO—yet **`p95` was `318.0 ms`** (`6.3x` higher than the mean) and **`p99` hit `490.0 ms`** because concurrent SQLite write serialization stalled the slowest ~10% of requests. Conversely, on `R05-03`, the overall average **`527.0 ms`** falsely implied moderate speed when in reality ~48% of calls finished in `<= 11 ms` while `51.8%` (`ListCatalog`) took **`p95 = 1,020 ms`**. Per-transaction `p95` exposes the true worst experience for 1 in 20 users without distortion from averaging mixed endpoints.
