# Day 1 Self-Check (Closed Notes)

Answers written without looking at reference material.

## 1. Cookie Authentication vs Bearer-Token Authentication

- **How they work:**
  - **Cookie Authentication:** Stateful on the server. When the user logs in, the server stores session info in memory or a cache (like Redis) and gives the browser a session ID via the `Set-Cookie` header. The browser automatically sends this cookie on every subsequent call. In JMeter, an **HTTP Cookie Manager** is required so threads hold onto their session cookie across requests.
  - **Bearer-Token Authentication:** Stateless on the server. The server issues a cryptographically signed JSON Web Token (JWT) containing user claims. The server doesn't keep session state in memory; it verifies the signature on CPU for each request. The client must manually send the token in the `Authorization: Bearer <token>` header on every call. In JMeter, a **JSON Extractor** captures the token and an **HTTP Header Manager** passes it.

- **Impact under load:**
  - Cookie sessions consume server memory and can cause session contention across clustered nodes if sticky sessions or distributed caches aren't properly configured.
  - Bearer tokens are stateless and scale well across many web nodes, but large tokens add extra bytes to every HTTP request.

---

## 2. Test Types for the Three Questions

1. *"Will it handle peak traffic?"* -> **Load Test**
   - **NFR:** Under peak load of 100 users (30 TPS), checkout p95 must be ≤ 800 ms with error rate < 0.1% over a 1-hour sustained period.
2. *"Does memory leak overnight?"* -> **Soak (Endurance) Test**
   - **NFR:** Running continuously at 20 TPS for 12 hours, memory usage (Private Bytes/GC heap) must stabilize within 10% after steady state with zero unhandled out-of-memory errors.
3. *"Where does it break?"* -> **Stress Test**
   - **NFR:** The system must handle incremental load up to 200% of peak capacity before failing; when overloaded, it should reject excess requests cleanly (returning 429/503) without the process crashing, and recover to normal latency within 2 minutes once load drops.

---

## 3. Why Debug Builds or Development Environment Give Misleading Numbers

1. **No Compiler Optimizations:** In Debug mode, the compiler skips method inlining, loop unrolling, and dead-code elimination. The application runs much slower than in Release mode, giving artificially high latency.
2. **Diagnostic Overhead:** Development mode turns on verbose logging, developer exception pages, and detailed diagnostic middleware. This eats up CPU and memory buffers that are absent in Production.
3. **Chasing the Wrong Bottlenecks:** Profiling a Debug build wastes time fixing synthetic compiler and logging slowdowns rather than real database, network, and concurrency constraints.

---

## 4. Why Connection Strings Go in User Secrets and How Production Gets Them

- **Why User Secrets:**
  - `user-secrets` keeps sensitive credentials (database passwords, usernames) stored on the local developer machine (`%APPDATA%\Microsoft\UserSecrets\`), completely outside Git. This ensures credentials are never accidentally pushed to a public or team repository.
  - User secrets only load when `ASPNETCORE_ENVIRONMENT=Development`.
- **How Production Gets Them:**
  - In `Production`, user secrets are ignored. Connection strings are passed securely via:
    1. **Environment Variables:** e.g. `ConnectionStrings__CatalogConnection` (double underscore matches the colon in ASP.NET Core configuration).
    2. **Secret Managers / Vaults:** Services like Azure Key Vault or AWS Secrets Manager that inject values at container/process startup.
