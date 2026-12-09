# Day 7 (D7.1) — .NET Runtime, VMs & Infrastructure Concepts

## 1. .NET Runtime Internals & Symptoms Under Load

| Concept | What It Is | Symptom Under Load |
| :--- | :--- | :--- |
| **CPU & Memory** | Process CPU cycles (`% Processor Time`) vs RAM footprint (`Working Set` / `Private Bytes`). | CPU near `100%` causes request queuing and rising p95 even for fast paths; unbounded memory growth leads to heavy GC pauses or OOM restarts. |
| **Managed Heap** | Contiguous virtual memory managed by the .NET CLR where all reference-type objects are allocated. | Steady upward slope across steady-state load (that does not drop after Gen 2 GC) signals retained references / memory leak. |
| **GC Generations 0, 1, 2 & LOH** | Short-lived objects land in Gen 0; survivors promote to Gen 1 then Gen 2 (long-lived). Objects `>= 85,000 bytes` go straight to the **Large Object Heap (LOH)**, which triggers Gen 2 GCs when collected. | Frequent Gen 2 / LOH collections stall application threads ("stop-the-world" pauses), producing periodic latency spikes in p99/max alongside flat throughput. |
| **Allocation Rate & `% Time in GC`** | Bytes allocated per second (`B/sec`) and fraction of execution time spent inside garbage collection. | High allocation rate (`hundreds of MB/s`) drives rapid Gen 0/1 churn; **`% Time in GC > 10%`** steals CPU from request handling and drags throughput down. |
| **Workstation GC vs Server GC** | **Workstation GC** uses 1 GC thread tuned for client UI responsiveness (`small heap`); **Server GC** creates one heap + dedicated GC thread per logical core for high throughput. | Running a multi-core web API accidentally under Workstation GC serializes collections and caps multi-core throughput under heavy allocation load. |
| **ThreadPool & Sync-over-Async Starvation** | Shared pool of worker threads executing async continuations and work items. Calling `.Result` / `.Wait()` / `Thread.Sleep()` blocks threads while awaiting work queued on the same pool. | **Classic signature:** `ThreadPool Queue Length` climbs steeply, `Thread Count` grows slowly (`~1–2 threads/sec` hill-climbing injection), **CPU stays low/moderate**, while request latency explodes and times out. |
| **Exceptions per Second** | Count of thrown CLR exceptions (stack capture + unwind per throw). | Spiking exception rates (`> tens/sec`) burn CPU on stack walking and often indicate upstream failures, bad payloads, or failing DB timeouts cascading across retries. |
| **Kestrel Connection & Request Queues** | Kestrel's socket accept queue, active HTTP connection count, and queued requests waiting for app execution. | Rising `Current Requests` / `Request Queue` with dropping `Requests/sec` means Kestrel accepts sockets faster than handlers complete (downstream bottleneck or ThreadPool starvation). |
| **SQL Connection-Pool Exhaustion** | ADO.NET / `Microsoft.Data.SqlClient` reuses open TCP DB connections up to `Max Pool Size` (default `100`). | Concurrent requests wait for a free connection up to `Connect Timeout` (`15–30s`), then throw `InvalidOperationException: Timeout expired. The timeout period elapsed prior to obtaining a connection from the pool` — causing clustered timeout bursts (`HTTP 500`) while DB CPU stays low. |

---

## 2. VMs, Containers & Infrastructure Concepts

- **Physical cores vs vCPUs vs hyper-threads; CPU steal & noisy neighbours:** One physical core with hyper-threading exposes two logical vCPUs sharing execution units (`~1.2–1.3x` throughput, not `2x`). On shared hypervisors, **CPU steal** means the host starves your VM for another tenant ("noisy neighbour"), creating erratic p95/p99 spikes even when guest `% Processor Time` looks moderate.
- **Memory — working set, paging & why paging looks like a slow app:** **Working Set** is physical RAM currently mapped to the process; when host RAM runs short, Windows/Linux swaps pages to disk (**hard page faults**). Disk I/O (`ms`) is orders of magnitude slower than RAM (`ns`), so response times jump across every endpoint while CPU drops (threads stalled on page-in).
- **Disk — IOPS, latency (`Avg. Disk sec/Read`), queue length:** **IOPS** measures operations/sec, **latency** (`Avg. Disk sec/Read`, healthy `< 10–15 ms` on SSD) measures service time, and **queue length** counts waiting I/Os. Under SQL Server log/tempdb/table-scan pressure or verbose logging, high queue length + high disk latency stalls DB writes and API logging.
- **Network — bandwidth vs latency; generator placement:** **Bandwidth** is pipe width (`Mbps/Gbps`); **latency** is round-trip time (`ms`). A remote generator across WAN/VPN adds RTT to every chatty API/SQL round trip and reduces achievable per-thread TPS (`Little's Law: X = N/(R+Z)`), misattributing network RTT to app latency. Keep the generator in the same low-latency subnet/region (different host, same LAN/VNet).
- **Load balancers — round robin, sticky sessions, health checks:** Round robin spreads new connections/requests across backend nodes; cookie-based session/antiforgery state without shared DataProtection keys requires **sticky sessions** (which can skew load unevenly onto one node). Misconfigured **health checks** (hitting an expensive DB endpoint or short timeout) can flap healthy instances out of rotation under load, overloading remaining nodes.
- **IIS hosting (in-process vs out-of-process) vs Kestrel alone; app-pool recycling:** **In-process** runs ASP.NET Core inside `w3wp.exe` (`IISHttpServer`, faster — zero local proxy hop); **out-of-process** makes IIS `ANCM` reverse-proxy every request over loopback to `dotnet.exe` (Kestrel), adding latency and port exhaustion risk. Standalone Kestrel avoids IIS overhead and **app-pool recycling** (scheduled or memory-limit recycles drop in-flight requests and cause a cold-JIT latency spike).
- **Containers vs VMs & CPU/memory throttling:** Containers share the host kernel and enforce hard **cgroups/CPU quota** limits and **memory OOM limits**. Hitting a container's CPU quota causes **CPU throttling** (requests freeze for the rest of each `100 ms` CFS period, inflating p99 while host CPU looks low); hitting memory limit triggers an immediate **OOMKill** (`Exit 137`) instead of graceful paging.
- **Autoscaling lag:** Metric polling + cooldown + VM/container spin-up + app cold start (`JIT`/cache warmup) typically takes **2–5+ minutes**. A sudden traffic spike hits saturated existing instances long before new nodes join, causing transient errors/p99 spikes during scale-out.
- **Environment parity (smaller test environment vs production):** A smaller test tier accurately compares **relative changes** (baseline vs candidate release, query plans, memory leaks, ThreadPool deadlocks) and **per-request resource efficiency**, but **cannot** linearly extrapolate absolute maximum concurrent users or production RPS (`2x` vCPUs rarely gives `2x` throughput if SQL Server, locks, or network become the new bottleneck).

---

## 3. Host Counters to Request From Infrastructure Team

Ask the infrastructure team to collect these Windows PerfMon / host-level counters during every load test:

| Host Counter | Purpose | Saturation / Warning Symptom Under Load |
| :--- | :--- | :--- |
| `Processor(_Total)\% Processor Time` | Overall host CPU utilization across all cores | Sustained `> 80–85%` indicates host CPU saturation; latency climbs exponentially past the knee |
| `System\Processor Queue Length` | Threads runnable and waiting for a CPU core | Sustained `> 2 × logical CPUs` confirms CPU queuing / contention |
| `Memory\Available MBytes` | Free physical RAM remaining on the host | Dropping toward `< 5–10%` of total RAM triggers paging (`Pages/sec` jump) and widespread app stalls |
| `PhysicalDisk(_Total)\Avg. Disk sec/Read` | Read I/O latency from storage subsystem | Exceeding `0.015–0.025 s` (`15–25 ms`) signals disk bottleneck impacting DB reads, paging, or logs |
| `Network Interface\Bytes Total/sec` | Total inbound + outbound network throughput | Approaching NIC link capacity saturates bandwidth and adds TCP retransmits / queuing latency |

---

## 4. Self-Check Answer

> **Q:** The test environment has half the vCPUs of production. What can and can't you conclude from your results?
> **A:**
> - **What you *can* conclude:** Relative regressions (`Release N` vs `Baseline` run under identical test conditions), qualitative root causes (ThreadPool starvation, memory leaks, missing SQL indexes, connection-pool leaks, N+1 queries), and per-core / per-request efficiency. You can also state the verified capacity of the *test environment itself*.
> - **What you *cannot* conclude:** You cannot multiply test RPS or max concurrent users by `2x` and claim production will handle `2x` load. Halving CPU fixes one bottleneck while shifting limits elsewhere: once vCPUs double in production, the next bottleneck (SQL Server locks, DB IOPS, network bandwidth, upstream third-party limits, or connection pool defaults) often caps throughput well below `2x`, and hypervisor CPU steal/NUMA topology differs between sizes.
