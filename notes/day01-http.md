# HTTP Essentials Under Load

Notes on HTTP concepts, status codes under stress, authentication differences, and values requiring correlation in performance testing scripts.

## 1. Status Codes in Load Tests

- **401 Unauthorized:** Credentials are missing or invalid. In a load test, this usually means an authentication token wasn't extracted, was sent in the wrong header format, or expired under load.
- **403 Forbidden:** The server authenticated the user, but the user doesn't have permission, or an antiforgery (CSRF) token failed verification.
- **404 Not Found:** Resource doesn't exist. Often caused by broken relative URLs, missing query parameters, or trying to operate on an ID (e.g. an article or product) that failed creation earlier in the flow.
- **429 Too Many Requests:** The application's rate limiter kicked in because incoming requests exceeded the configured limit. The server is protecting itself from being overwhelmed.
- **500 Internal Server Error:** An unhandled exception occurred in the application (such as database deadlocks, connection pool exhaustion, or null references).
- **503 Service Unavailable:** The server has run out of resources (threads, sockets, or memory) or an upstream service crashed. It is saturated and rejecting new work.

---

## 2. Cookies & Sessions vs JWT Bearer Tokens

- **Cookie-Based Sessions:**
  - Stateful on the server. The server stores user session data in memory or a cache and sends back a session ID via the `Set-Cookie` header.
  - The browser automatically attaches this cookie to every following request.
  - In JMeter, you must add an **HTTP Cookie Manager** so virtual users maintain sessions across requests.
- **JWT Bearer Tokens:**
  - Stateless on the server. The server signs a token containing user identity and returns it in the response body (JSON).
  - The client must explicitly send it on each request in the `Authorization: Bearer <token>` header.
  - In JMeter, you use a **JSON Extractor** to capture the token into a variable, then pass it using an **HTTP Header Manager**.

---

## 3. Network and Transport Behavior Under Load

- **Keep-Alive:** Keeps the underlying TCP socket open so multiple HTTP requests can reuse it. Disabling keep-alive creates thousands of new connections, quickly exhausting available ports (TIME_WAIT socket starvation).
- **TLS Handshake Cost:** Setting up an HTTPS connection requires multiple round trips and heavy CPU encryption operations. Reusing connections avoids paying this penalty on every request.
- **Caching:** Browsers cache static files (CSS, JS, images). In performance tests, static requests are either filtered out or simulated with `If-Modified-Since` headers to prevent unrealistic server pounding.
- **Compression (gzip/brotli):** Reduces payload size across the wire, saving bandwidth at the cost of slight CPU overhead on server and client.
- **Redirects:** In JMeter, configure requests to **Follow Redirects** so JMeter follows HTTP 301/302 redirects while still recording each step and allowing extractors to capture cookies and tokens.
- **OpenAPI / Swagger:** Gives the scripter the complete API contract: exact URL paths, methods, request schemas, status codes, and required headers.

---

## 4. Values That Will Be Dynamic in My Scripts

These server-generated values change on every request/session and must never be hard-coded:
- `__RequestVerificationToken` (antiforgery token from forms)
- `.AspNetCore.Identity.Application` (authentication cookie)
- `token` (JWT bearer token from login responses)
- `id` / `catalogItemId` (dynamic IDs from catalog queries or creation)
- `slug` (dynamic article identifiers in Conduit)
- `commentId` (generated when comments are posted)
- `basketId` (user-specific shopping cart ID)
- `orderId` (order confirmation numbers generated on checkout)

---

## 5. Self-Check (Closed Notes)

**How does cookie authentication differ from bearer-token authentication, and what does each mean for your script?**

- **Differences:**
  - Cookie auth is server-stateful; the server tracks sessions in memory or database and receives the session ID automatically in request headers.
  - Bearer auth is server-stateless; the client holds the cryptographically signed JWT and must explicitly send it in the `Authorization: Bearer <token>` header.
- **What it means for JMeter scripts:**
  - For Cookie auth: Add an **HTTP Cookie Manager** at Test Plan or Thread Group level. It manages and transmits session cookies automatically.
  - For Bearer auth: Add a **JSON Extractor** to extract the token from the login response into `${token}`, then add an **HTTP Header Manager** to inject `Authorization: Bearer ${token}` into subsequent requests.
