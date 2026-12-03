# JMeter Timers: Think Time vs. Pacing (D4.2)

Notes and experimental measurements comparing all 7 JMeter timers against `TodoApi` (`GET /lab/delay/50`, Release build, `http://127.0.0.1:5050`).

## 1. Think Time vs. Pacing

- **Think Time:** The pause placed **between user actions** inside an iteration (for example, waiting 2–5 seconds after loading the catalog page before clicking Add to Basket). It models a real person reading the screen before clicking next. Without think time, one virtual user hammers endpoints back-to-back like a tight loop, inflating per-user request rate unrealistically.
- **Pacing:** Controlling the **total duration of a whole iteration** (or arrival interval between iterations) so virtual users hit a target transaction rate (TPS) even when response times vary. Example: if pacing is `10 s` and an iteration finishes in `1.5 s`, the thread waits `8.5 s` before starting the next iteration.
- **Important Transaction Controller Rule:** Keep **`Include duration of timer and pre-post processors in generated sample`** unchecked (`includeTimers=false`) on `Transaction Controller` so user think time stays separate from server response time metrics (`p95`).

---

## 2. All 7 JMeter Timers Tested & Observed

Tested each timer in JMeter CLI against `GET /lab/delay/50` (~`58–63 ms` server latency):

| Timer | Configuration Tested | Samples | Observed Avg Resp | Measured Span | Effective TPS | Behavior Observed |
|---|---|---:|---:|---:|---:|---|
| **Constant Timer** | `300 ms` fixed delay (`2` threads × `5` loops) | 10 | `61.2 ms` | `1,860 ms` | `4.84/s` | Every thread pauses an identical `300 ms` before each request; creates robotic, lock-step traffic |
| **Uniform Random Timer** | `200 ms` offset + `0–300 ms` random (`200–500 ms` pause) | 10 | `60.7 ms` | `2,600 ms` | `3.46/s` | Delays spread evenly between `200 ms` and `500 ms`, breaking lock-step synchronization |
| **Gaussian Random Timer** | `300 ms` offset + `100 ms` std deviation | 10 | `60.1 ms` | `2,159 ms` | `4.17/s` | Delays cluster naturally around `300 ms` bell curve with occasional shorter/longer pauses |
| **Poisson Random Timer** | `300 ms` offset + `100 ms` lambda | 10 | `58.4 ms` | `2,354 ms` | `3.82/s` | Exponential/Poisson tail distribution; slightly right-skewed occasional longer gaps |
| **Synchronizing Timer** | `groupSize = 5`, `timeout = 5000 ms`, `2s` ramp-up | 5 | `63.4 ms` | `2 ms` | Burst (`~2000/s` release) | Held all 5 threads until everyone arrived, then released all 5 within `2 ms` to simulate a flash spike |
| **Constant Throughput Timer** | Target `300.0/min` (`5.0 TPS`), `all active threads in current thread group` | 20 | `62.0 ms` | `3,183 ms` | `5.97/s` | Throttled 5 fast threads down near ~5–6 TPS instead of running unconstrained (~80 TPS) |
| **Precise Throughput Timer** | `5.0` samples / `1 s` period, `duration = 4 s` (`5` threads) | 20 | `60.3 ms` | `965 ms` | `19.69/s` | Schedules samples as a Poisson arrival process across the configured `throughputPeriod` + `duration`; requires matching `duration` and loop count so surplus requests don't bunch up |

Note across all runs: timers pause **between** requests on the JMeter client side, so individual HTTP response times stayed flat (`58.4–63.4 ms`) while **throughput** and total span changed directly according to the timer.

---

## 3. Recommended Timer Choices (3 Scenarios)

1. **Realistic User Think Time -> `Uniform Random Timer`** (or `Gaussian Random Timer`)
   - **Why:** Real shoppers do not click every `300 ms` on the dot. `Uniform Random Timer` (e.g., `2000 ms` constant delay + `3000 ms` random range = `2–5 s` pause) is predictable to reason about in Little's Law (`mean = 3.5 s`) while avoiding artificial concurrency waves. Use `Gaussian Random Timer` when empirical user-pause logs show a tight bell curve around a mean.
2. **Simultaneous Concurrency Burst (Flash Sale / Exam Submit) -> `Synchronizing Timer`**
   - **Why:** In our test across a 2-second ramp-up, `Synchronizing Timer` (`groupSize = 5`) blocked earlier threads at a rendezvous barrier and fired all 5 requests within **`2 ms`**, exposing lock contention, deadlocks, or race conditions (such as simultaneous basket checkout) that normal staggered traffic misses. Always set a finite `timeoutInMs` so partial thread counts never hang forever if another thread errors out.
3. **Fixed Target Throughput (Pacing to SLA Rate) -> `Precise Throughput Timer`** *(or `Constant Throughput Timer` for simple cases)*
   - **Why:** `Precise Throughput Timer` models realistic randomized Poisson arrivals (instead of periodic bursts each minute) and supports fractional TPS and ramp schedules accurately over longer steady-state runs, provided `Test Duration` and thread pool size are configured cleanly. For quick constant-rate caps where strict minute-level pacing suffices, `Constant Throughput Timer` (`target * 60` per minute, shared across all active threads) is simple to set up.

---

## 4. Self-Check

**Which timer gives a fixed TPS, and does it still work when the app is slower than the pacing?**

`Constant Throughput Timer` (and `Precise Throughput Timer`) target a fixed TPS by adding variable pauses between iterations. **No—it cannot maintain the target TPS when the application becomes slower than the pacing budget:** timers can only **add delay** (slow threads down); they can never speed up a slow server or invent extra virtual users in a Closed Thread Group once all threads are busy waiting on responses. For example, with `10` threads trying to hit `10 TPS` (`1 s` pacing), if server response time climbs to `2.5 s`, max achievable throughput drops to $10 / 2.5 = 4\text{ TPS}$ regardless of timer settings. To hold arrival rate independent of server slowdown, you need extra thread headroom or an Open Model (`Arrivals Thread Group`).
