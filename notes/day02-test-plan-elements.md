# JMeter Test Plan Elements, Scoping and Execution Order

## 1. The 10 Core Test Plan Elements

1. **Test Plan:** The root container holding the entire test script, global variables, and execution settings. *Example:* `eShop Core Lab` with `User Defined Variables`.
2. **Thread Group:** Defines a group of virtual users, ramp-up period, and loop count/duration. *Example:* 10 users, 10s ramp-up, 5 loops.
3. **Sampler:** Sends an actual request to the system under test and records timing and status. *Example:* `HTTP Request` calling `GET /todoitems`.
4. **Logic Controller:** Controls the flow, branching, looping, or grouping of child samplers. *Example:* `Transaction Controller` or `Throughput Controller`.
5. **Config Element:** Configures shared defaults, headers, cookies, or CSV data before requests run. *Example:* `HTTP Request Defaults`, `HTTP Cookie Manager`, `CSV Data Set Config`.
6. **Pre-Processor:** Runs immediately before a sampler to prepare data or modify the request. *Example:* `JSR223 PreProcessor` generating a JSON payload.
7. **Post-Processor:** Runs immediately after a sampler to parse its response and save values into variables. *Example:* `JSON Extractor` capturing `authToken`.
8. **Timer:** Pauses a thread before executing a sampler to simulate human think time or control pacing. *Example:* `Uniform Random Timer` (2000–5000 ms).
9. **Assertion:** Validates that a response meets functional and timing expectations (otherwise marks it failed). *Example:* `Response Assertion` checking HTTP `200` and expected text.
10. **Listener:** Collects, displays, or writes sample results to disk. *Example:* `View Results Tree` (debug only) or `Simple Data Writer` (`.jtl` output).

---

## 2. Scoping Rules
JMeter elements are either **hierarchical** (applied to their parent and all siblings/descendants below them in the tree) or **ordered** (executed sequentially top-to-bottom within a Thread Group):
- **Samplers and Logic Controllers** execute in top-to-bottom tree order.
- **Config Elements, Timers, Pre-Processors, Post-Processors, Assertions, and Listeners** apply to all Samplers at their own level and any nested child levels inside the same container. Placing an element as a **direct child of a single Sampler** restricts its scope strictly to that Sampler.

---

## 3. Execution Order Within a Sampler Scope
For every Sampler in scope, JMeter strictly executes elements in this order:
```text
1. Config Elements
2. Pre-Processors
3. Timers
4. Sampler (executes the request)
5. Post-Processors
6. Assertions
7. Listeners
```
*(Notice that Timers execute **before** the Sampler they are scoped to, not after.)*

---

## Self-Check
**One Constant Timer sits inside sampler A and another at Thread Group level. Which samplers are delayed, and by how much?**
Timers are **additive** within their scope. If the Thread Group Constant Timer is $T_{\text{group}}$ and Sampler A's child Constant Timer is $T_A$:
- **Sampler A** is delayed by **$T_{\text{group}} + T_A$** before it runs (both timers are in its scope).
- **Every other sampler** in the Thread Group is delayed by **$T_{\text{group}}$** before it runs.
