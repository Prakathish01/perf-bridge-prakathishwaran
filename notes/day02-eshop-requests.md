# eShopOnWeb Request Flow Trace

End-to-end HTTP trace of the `eShopOnWeb` store (`https://localhost:5001`) covering login, catalog filtering, adding an item to the basket, and checkout, with every parameter classified as static or dynamic.

## 1. Request-by-Request Trace

| Step | Method | URL | Status | Cookies Sent (`Cookie`) | Cookies Received (`Set-Cookie`) | Form / Query Fields |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `GET` | `/` | `200` | *(none)* | `.AspNetCore.Antiforgery.<hash>` | *(none)* |
| 2 | `GET` | `/Identity/Account/Login` | `200` | `.AspNetCore.Antiforgery.<hash>` | Clears `Identity.External`, `CookieTempDataProvider` | Returns hidden `<input name="__RequestVerificationToken">` (155 chars) |
| 3 | `POST` | `/Identity/Account/Login` | `302` → `/` | `.AspNetCore.Antiforgery.<hash>` | **`EshopIdentifier`** *(auth cookie)* | `Input.Email` *(static)*, `Input.Password` *(static)*, `Input.RememberMe` *(static)*, `__RequestVerificationToken` *(dynamic)* |
| 4 | `GET` | `/?BrandFilterApplied=2` | `200` | `.AspNetCore.Antiforgery.<hash>`, `EshopIdentifier` | *(none)* | Query: `BrandFilterApplied=2` *(static)*; Body returns new `__RequestVerificationToken` (198 chars) |
| 5 | `POST` | `/Basket` | `302` → `/Basket` | `.AspNetCore.Antiforgery.<hash>`, `EshopIdentifier` | *(none)* | `id=1` *(static/dynamic)*, `name`, `pictureUri`, `price`, `__RequestVerificationToken` *(dynamic)* |
| 6 | `GET` | `/Basket` | `200` | `.AspNetCore.Antiforgery.<hash>`, `EshopIdentifier` | *(none)* | Body returns `Items[0].Id` *(dynamic)* and fresh `__RequestVerificationToken` (198 chars) |
| 7 | `GET` | `/Basket/Checkout` | `200` | `.AspNetCore.Antiforgery.<hash>`, `EshopIdentifier` | *(none)* | Body returns fresh `__RequestVerificationToken` (198 chars) |
| 8 | `POST` | `/Basket/Checkout` | `302` → `/Basket/Success` | `.AspNetCore.Antiforgery.<hash>`, `EshopIdentifier` | *(none)* | `__RequestVerificationToken` *(dynamic)* |

### Chrome DevTools Network Trace (`Keep log` Enabled)
![eShopOnWeb DevTools Network Trace](./day02-devtools-network.png)

---

## 2. Dynamic Values & Correlation Map

| Dynamic Value | Type | Where Created (Source Response) | Where Sent Back (Return Request) | If Hard-Coded / Omitted |
| :--- | :--- | :--- | :--- | :--- |
| `.AspNetCore.Antiforgery.<hash>` | Cookie (`HttpOnly`) | `Set-Cookie` header of `GET /` (Step 1) | `Cookie` header on all form `POST` requests (Steps 3, 5, 8) | Server rejects form submissions with `400 Bad Request` |
| `__RequestVerificationToken` (Login) | Hidden HTML Input | HTML response body of `GET /Identity/Account/Login` (Step 2) | Form field `__RequestVerificationToken` in `POST /Identity/Account/Login` (Step 3) | Login `POST` fails antiforgery validation (`400 Bad Request`) |
| `EshopIdentifier` *(customised name for `.AspNetCore.Identity.Application` in this build)* | Auth Cookie (`HttpOnly`, `Secure`) | `Set-Cookie` header on `302` response of `POST /Identity/Account/Login` (Step 3) | `Cookie` header on all authenticated requests (`/?BrandFilterApplied=2`, `/Basket`, `/Basket/Checkout`) | User remains unauthenticated; `/Basket/Checkout` redirects (`302`) back to `/Identity/Account/Login` |
| `__RequestVerificationToken` (Add to Basket) | Hidden HTML Input | HTML response body of `GET /` or `GET /?BrandFilterApplied=2` (Step 4) | Form field `__RequestVerificationToken` in `POST /Basket` (Step 5) | Add-to-basket fails with `400 Bad Request` |
| `Items[0].Id` | Hidden HTML Input | HTML response body of `GET /Basket` (Step 6) | Form field `Items[0].Id` if updating basket quantities (`POST /Basket/Update`) | Wrong or missing basket item gets updated |
| `__RequestVerificationToken` (Checkout) | Hidden HTML Input | HTML response body of `GET /Basket/Checkout` (Step 7) | Form field `__RequestVerificationToken` in `POST /Basket/Checkout` (Step 8) | Checkout fails with `400 Bad Request` |

---

## 3. Static vs Dynamic Classification

- **Static Values:** Host/Port (`localhost:5001`), form field names (`Input.Email`, `Input.Password`, `BrandFilterApplied`), test user credentials (`demouser@microsoft.com`), fixed filter IDs (`BrandFilterApplied=2`).
- **Dynamic Values:** `.AspNetCore.Antiforgery.<hash>` cookie, `EshopIdentifier` (Identity auth cookie), every form's `__RequestVerificationToken`, `Items[0].Id`, and `catalogItemId` when chosen dynamically from catalog results.

---

## Self-Check
**Pick one dynamic value: where is it created, where is it sent back, and what breaks if you hard-code it?**
`__RequestVerificationToken` for login is created inside the HTML `<input type="hidden">` of `GET /Identity/Account/Login` and paired with the `.AspNetCore.Antiforgery.*` cookie. It is sent back in the form body of `POST /Identity/Account/Login`. If you hard-code an old recorded value, it does not match the current antiforgery cookie, so ASP.NET Core rejects the login `POST` with `400 Bad Request`.
