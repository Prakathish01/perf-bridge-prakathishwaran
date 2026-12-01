# JWT API Calls Trace (eShop Public API & Conduit API)

HTTP trace of both REST APIs showing JWT authentication, required `Authorization` header formats, and static vs dynamic fields.

---

## 1. eShopOnWeb Public API (`https://localhost:5098`)

### A. Authenticate & Receive Token
- **Request:** `POST /api/authenticate` (`Content-Type: application/json`)
  - Body: `{"username": "<admin-or-pm-user>", "password": "<password>"}` *(Static)*
- **Response (`200 OK`):**
  - `result: true`, `username: "admin@microsoft.com"`
  - `token: "<jwt-token>"` *(**Dynamic** — length 281 chars, expires per token lifetime)*

### B. Calling Protected Endpoints With vs Without Bearer Token
- **Role Check Observed:** In this version of `eShopOnWeb`, `/api/roles` and `/api/users` require the `Administrators` role (`admin@microsoft.com`), while `/api/catalog-items` create/update/delete endpoints require the `Product Managers` role (`productmgr@microsoft.com`).
- **Without `Authorization` header (`POST /api/roles` and `POST /api/catalog-items`):**
  - Observed status: **`401 Unauthorized`**
- **With `Authorization: Bearer <token>` (`curl` verification):**
  - `POST /api/roles` as `admin@microsoft.com` with `{"name":"PerfTesterRole"}` → **`201 Created`**, returning dynamic `role.id` (GUID).
  - `DELETE /api/roles/{id}` with Bearer token → **`204 No Content`**.
  - `POST /api/catalog-items` as `productmgr@microsoft.com` → **`201 Created`**, returning dynamic `catalogItem.id` (`501`).
  - `DELETE /api/catalog-items/501` with Bearer token → **`204 No Content`**.

```bash
# Example curl verification (without token -> 401; with Bearer token -> 201)
curl -k -X POST https://localhost:5098/api/roles \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d "{\"name\":\"PerfTesterRole\"}"
```

### C. eShop Public API Static vs Dynamic Map
| Field | Classification | Source Response | Return Request |
| :--- | :--- | :--- | :--- |
| Base path & endpoints (`/api/authenticate`, `/api/roles`, `/api/catalog-items`) | Static | Swagger / OpenAPI | All API calls |
| Credentials & JSON keys | Static | Test data | `POST /api/authenticate` |
| `token` (JWT) | **Dynamic** | `POST /api/authenticate` (`$.token`) | `Authorization: Bearer ${token}` on protected endpoints |
| `role.id` / `catalogItem.id` | **Dynamic** | `POST /api/roles` (`$.role.id`) / `POST /api/catalog-items` (`$.catalogItem.id`) | `GET` / `PUT` / `DELETE` by ID |

---

## 2. Conduit API (`http://127.0.0.1:5055`)

Swagger (`http://127.0.0.1:5055/swagger`) mounts all endpoints under `/api` and uses the `Authorization` header. Looking at `ServicesExtensions.cs` (`OnMessageReceived`), Conduit explicitly supports **`Authorization: Token <jwt>`** (as well as standard `Bearer <jwt>`).

### A. Traced User & Article CRUD Flow
| Step | Method & Endpoint | Auth Header | Status | Dynamic Values Extracted / Returned |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `POST /api/users` | *(none)* | `201 Created` | Returns `user.token` *(Dynamic)* |
| 2 | `POST /api/users/login` | *(none)* | `200 OK` | Returns `user.token` *(Dynamic, 311 chars)* |
| 3 | `POST /api/articles` | `Authorization: Token <jwt>` | `201 Created` | Returns `article.slug` (`day-2-trace-article`) *(Dynamic)* |
| 4 | `GET /api/articles/{slug}` | `Authorization: Token <jwt>` | `200 OK` | Uses `slug` from Step 3 |
| 5 | `PUT /api/articles/{slug}` | `Authorization: Token <jwt>` | `200 OK` | Updating `title` regenerates **`article.slug`** (`day-2-trace-article-updated`) *(Dynamic!)* |
| 6 | `DELETE /api/articles/{newSlug}` | `Authorization: Token <jwt>` | `204 No Content` | **Important:** Must use the updated `slug` from Step 5 (calling the old `slug` returns `404`) |

### B. Conduit Static vs Dynamic Map
| Field | Classification | Source Response | Return Request |
| :--- | :--- | :--- | :--- |
| `username`, `email`, `password` (when parameterised per iteration) | Static per row / CSV | Generated CSV test data | `POST /api/users`, `POST /api/users/login` |
| `user.token` (JWT) | **Dynamic** | `POST /api/users` or `POST /api/users/login` (`$.user.token`) | `Authorization: Token ${token}` on `POST/PUT/DELETE /api/articles` |
| `article.slug` (initial) | **Dynamic** | `POST /api/articles` (`$.article.slug`) | `GET /api/articles/${slug}`, `PUT /api/articles/${slug}` |
| `article.slug` (after title update) | **Dynamic** | `PUT /api/articles/${slug}` (`$.article.slug`) | `DELETE /api/articles/${newSlug}` |
