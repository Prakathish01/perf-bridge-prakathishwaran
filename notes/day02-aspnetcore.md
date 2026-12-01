# ASP.NET Core Concepts That Affect Performance

Notes covering how ASP.NET Core handles requests, worker threads, and database connections under load.

## 1. Kestrel and Hosting Behind IIS
Kestrel is the built-in, cross-platform web server that receives HTTP requests and executes the .NET application code. In production Windows environments, IIS typically sits in front of Kestrel as a reverse proxy to handle ports 80/443, SSL termination, and process lifetime management. In-process hosting runs the app directly inside the IIS worker process (`w3wp.exe`), whereas out-of-process hosting forwards requests over local loopback to a separate Kestrel process.
**Effect under load:** Misconfigured IIS proxy timeouts, connection queue limits, or the extra loopback hop in out-of-process mode can trigger `502 Bad Gateway` or `503 Service Unavailable` errors before Kestrel itself runs out of CPU.

## 2. The Middleware Pipeline and Why Order Matters
Every incoming HTTP request passes sequentially through registered middleware components (such as Exception Handling, HTTPS Redirection, Static Files, Routing, CORS, Rate Limiting, Authentication, and Authorization) in the exact order defined in `Program.cs`, and responses flow back in reverse order. Placing expensive middleware like Authentication, Session state, or Response Compression too early forces static asset requests or rejected requests to pay unnecessary CPU costs.
**Effect under load:** Incorrect ordering wastes CPU cycles and adds latency to every single request per second; placing static files, response caching, and rate limiting early short-circuits wasted work immediately.

## 3. `async`/`await` vs `.Result` or `.Wait()`
Asynchronous code using `async`/`await` releases the worker thread back to the .NET ThreadPool while waiting on slow I/O operations such as SQL queries or external HTTP calls, allowing that thread to serve other incoming users. Calling `.Result` or `.Wait()` forces the thread to block and sit idle until the I/O finishes.
**Effect under load:** Blocking calls pin down worker threads until the ThreadPool runs empty and only injects replacement threads slowly, causing **thread-pool starvation** where latency spikes to tens of seconds even when CPU utilization looks low.

## 4. EF Core: Tracking vs `AsNoTracking`, `Include`, and N+1 Queries
By default, Entity Framework Core tracks every entity it loads in memory so it can detect property changes on `SaveChanges()`. For read-only endpoints, `.AsNoTracking()` skips creating those change-tracking snapshots. Separately, accessing navigation properties inside a loop without eager loading causes an **N+1 query** problem (1 query to fetch $N$ parent rows, followed by $N$ extra database queries for child rows), whereas `.Include()` or `.Select()` projections load what is needed in a single query.
**Effect under load:** Missing `AsNoTracking()` wastes memory and triggers frequent Garbage Collection pauses under heavy read traffic, while N+1 queries multiply database round-trips by $N \times \text{concurrent users}$ and saturate SQL Server and connection pools.

## 5. Connection Pooling
Opening a brand-new SQL Server TCP connection, performing TLS handshake, and authenticating is expensive. ADO.NET and EF Core use connection pooling (default max pool size = 100) to keep connections open and reuse them across requests as soon as a `DbContext` or `SqlConnection` is disposed.
**Effect under load:** Long-running queries, missing indexes, or leaking/undisposed connections drain the 100-connection pool, causing incoming requests to queue until the connection timeout expires and throw `Timeout expired` errors.

## 6. Authentication (Cookie vs JWT Bearer) and Antiforgery Tokens
Cookie authentication issues an encrypted session cookie (`.AspNetCore.Identity.Application`) that browsers transmit automatically; if backed by a session store, the server performs a lookup per request. JWT bearer authentication is stateless—the client passes `Authorization: Bearer <token>`, and the API validates the cryptographic signature in memory. HTML forms also require a paired `__RequestVerificationToken` (form field + antiforgery cookie) to prevent CSRF attacks.
**Effect under load:** Session-backed cookies add cache/DB I/O on every call, JWTs add slight signature verification CPU and larger request headers, and antiforgery validation rejects requests with `400 Bad Request` if tokens are stale or mismatched across load test threads.

## 7. Caching and Rate Limiting (`429`)
Caching (`IMemoryCache`, Redis, or HTTP response caching) stores frequently read, slowly changing data in fast memory instead of querying SQL Server on every request. Rate limiting middleware restricts how many requests a client or endpoint can accept per window (e.g., Fixed Window), rejecting excess traffic early with HTTP `429 Too Many Requests`.
**Effect under load:** Proper caching dramatically lowers DB load and increases throughput, while rate limiting prevents full server crashes during traffic spikes—appearing in load test reports as intentional `429` rejections once traffic exceeds the configured threshold.

## 8. Release vs Debug, Development vs Production, and Logging Level
`Debug` builds disable JIT compiler optimizations such as method inlining and keep debug symbols intact, while `Release` compiles fully optimized machine code. The `Development` environment activates Developer Exception Pages, user secrets, and detailed diagnostics that `Production` turns off. Similarly, leaving logging at `Trace`, `Debug`, or `Information` (especially console/file logging on every SQL query) turns memory-speed work into synchronous I/O.
**Effect under load:** Testing a `Debug` build or `Development` environment with verbose logging creates synthetic CPU and I/O bottlenecks, producing artificially slow response times and misleading capacity numbers.

---

## Self-Check
**Why does `.Result` hurt under load but not with one user?**
With one user, the ThreadPool has plenty of idle threads available, so blocking a single thread for 50 ms finishes unnoticed. Under 100–200 concurrent users, hundreds of requests block threads simultaneously waiting on I/O, exhausting the ThreadPool faster than .NET can inject new threads (~1–2 per second), which forces new requests to wait in a queue for seconds.
