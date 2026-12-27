# c054: Answer

**Short version:** Use opaque session tokens in a secure cookie, with the sessions table as the source of truth and Redis as a cache. Store passwords with Argon2id. Take the user ID only from the session, and put it in every cart and order query. Move to short JWTs plus refresh tokens when many services or regions must check identity on their own.

**Time plan for 45 minutes:** Spend 5 minutes on scope and scale, 8 on tables, 8 on APIs, 15 on login safety and sessions, 5 on access control, and 4 on operations. Type the schema first, because the report says that schema, APIs and reasons were the focus. The report gives no round length, and the same round held some behavioral questions. If the design slot is shorter, cut the scale and operations parts first.

## 1. Clarify

**Clarify:** I would ask these questions and then state my defaults.

| Question | Default if the interviewer has no preference |
|---|---|
| Who are the clients? | A browser on our own domain comes first. Mobile comes later. |
| Is it one application or many services? | It is one application with a login module. |
| How fast must a revoked session stop? | It stops at once in the normal case, and within 60 seconds in the worst case. |
| Do we handle card data? | We do not. The provider's hosted page does. |
| Can administrators read orders? | They cannot by default. They manage products only. |
| Do guests have carts? | They do not in the first version. |

**Security goals:** The design has five goals.

1. A database leak does not reveal passwords or usable session tokens.
2. Every long-lived credential can be revoked on the server.
3. Changing an ID in a URL or a body never exposes another user's data.
4. Registration, login and reset do not reveal whether an email has an account.
5. Every security action leaves an audit record that holds no secrets.

## 2. Scale

**Scale:** All inputs are assumptions, so the arithmetic matters more than the totals.

| Quantity | Arithmetic | Result |
|---|---|---|
| API requests per day | 1M daily users x 40 requests | 40M |
| Average request rate | 40M / 86,400 s | about 463/s |
| Peak request rate | 463 x 10, rounded up | about 5,000/s |
| Logins per day | 10% of 1M daily users | 100K, or about 1.2/s |
| Planned login peak | chosen for a sale event | 100/s |
| CPU for password hashing | 100/s x 0.1 s per hash | 10 busy cores, so 20 cores at 50% use |
| Memory for hashing | 20 hashes at once x 64 MiB | 1,280 MiB, or 1.25 GiB |
| Live sessions | 3M monthly users x 2 devices | 6M |
| Session rows with indexes | 6M x 600 bytes | 3.6 GB |
| Orders per day | 5% of 1M daily users | 50K |
| Order storage per year | 50K x 365 x 750 bytes | about 13.7 GB |

I draw three conclusions.

- **The session lookup is cheap:** One Redis node can serve simple reads well above 5,000 per second, so the lookup is not a reason to choose JWTs here.
- **Password hashing is the expensive step:** An attacker who sends many logins can use up the CPU. Rate limits must therefore run before the hash.
- **The data fits one relational primary:** Replicas are there for availability and for reads that can be slightly old.

## 3. API

**API:** All paths use TLS and JSON. Errors share one shape: `{"error": {"code": "...", "message": "...", "request_id": "..."}}`.

**Login mechanism:** The server sets this cookie at login.

```text
Set-Cookie: __Host-sid=<256-bit random value>; Secure; HttpOnly; SameSite=Lax; Path=/; Max-Age=1209600
```

`Max-Age` is 14 days, which matches the idle limit in section 6.4. Without it, the browser may drop the cookie when it closes. An administrator cookie has no `Max-Age`.

`HttpOnly` stops page scripts from reading the token. `Secure` limits it to TLS. The `__Host-` prefix makes the browser reject a version of this cookie that another subdomain tries to plant for the whole domain.

### Identity endpoints

| Endpoint | Request | Success | Errors |
|---|---|---|---|
| `POST /v1/auth/register` | `{email, password, display_name}` | `202` with the same text for every email | `400` bad format, `422` weak password, `429` |
| `POST /v1/auth/verify-email` | `{token, password}` | `201`, account created | `400 INVALID_LINK` |
| `POST /v1/auth/login` | `{email, password, device_label?}` | `200 {user, csrf_token, refresh_after}` and the cookie | `401 INVALID_CREDENTIALS`, `429` with `Retry-After` |
| `POST /v1/auth/refresh` | cookie | `200 {csrf_token, refresh_after}` and a new cookie | `401 SESSION_INVALID` |
| `POST /v1/auth/logout` | cookie | `204`, cookie cleared, safe to repeat | none for an expired session |
| `POST /v1/auth/logout-all` | cookie | `204`, every session revoked | `401` |
| `GET /v1/auth/sessions` | cookie | `200`, list of devices | `401` |
| `DELETE /v1/auth/sessions/{id}` | cookie | `204` | `401`, `404` |
| `POST /v1/auth/password/forgot` | `{email}` | `202` with the same text for every email | `429` |
| `POST /v1/auth/password/reset` | `{token, new_password}` | `204`, every session revoked | `400 INVALID_LINK`, `422` |
| `POST /v1/auth/password/change` | `{current_password, new_password}` | `204` and a new cookie, every other session revoked | `401`, `422` wrong current password or weak new one, `429` |
| `GET /v1/me` | cookie | `200 {id, email, display_name, roles, csrf_token}` | `401` |

### Shop endpoints

| Endpoint | Request | Success | Errors |
|---|---|---|---|
| `GET /v1/products` | `?q=&cursor=` | `200`, public | `400` |
| `GET /v1/cart` | cookie | `200 {items, version, total_cents}` | `401` |
| `PUT /v1/cart/items/{product_id}` | `{quantity}` | `200`, new cart | `401`, `404`, `422` |
| `DELETE /v1/cart/items/{product_id}` | cookie | `204` | `401` |
| `POST /v1/orders` | header `Idempotency-Key`, body `{cart_version, expected_total_cents}` | `201 {order_id, status, payment_status, payment_url}` | `401`, `409 CART_CHANGED`, `409 PRICE_CHANGED`, `422 EMPTY_CART`, `422 KEY_REUSED` |
| `GET /v1/orders` | `?cursor=` | `200`, own orders, newest first | `401` |
| `GET /v1/orders/{id}` | cookie | `200` | `401`, `404` |
| `POST /v1/admin/products` | product fields | `201` | `401`, `403`, `422` |
| `PATCH /v1/admin/products/{id}` | changed fields, `version` | `200` | `401`, `403`, `404`, `409` |
| `DELETE /v1/admin/products/{id}` | cookie | `204`, marks it inactive | `401`, `403`, `404` |

I would say three rules out loud.

- **No user ID in customer requests:** The server reads the user from the session. No customer endpoint accepts a `user_id`.
- **`401`, `403` and `404` have separate meanings:** `401` means that we do not know who you are. `403` means that your role cannot use this route. `404` covers both a missing order and another user's order, so the reply does not confirm that the order exists.
- **`PUT` sets a quantity:** A repeated `PUT` gives the same cart. A repeated "add one" request would not.

## 4. Data model

**Data model:** This is a relational schema in PostgreSQL style. Money is stored as integer cents.

```sql
CREATE TABLE users (
  id            UUID PRIMARY KEY,
  email         TEXT NOT NULL,              -- as typed, used to send mail
  email_norm    TEXT NOT NULL UNIQUE,       -- trimmed and lowercased, used for lookup
  display_name  TEXT,
  status        TEXT NOT NULL CHECK (status IN ('active','locked','disabled')),
  auth_version  BIGINT NOT NULL DEFAULT 1,  -- grows on password change and logout-all
  created_at    TIMESTAMPTZ NOT NULL,
  updated_at    TIMESTAMPTZ NOT NULL
);

CREATE TABLE pending_registrations (
  id            UUID PRIMARY KEY,
  email_norm    TEXT NOT NULL,              -- not unique on purpose
  password_hash TEXT NOT NULL,
  display_name  TEXT,
  token_hash    BYTEA NOT NULL UNIQUE,
  expires_at    TIMESTAMPTZ NOT NULL
);

CREATE TABLE password_credentials (
  user_id             UUID PRIMARY KEY REFERENCES users(id),
  password_hash       TEXT NOT NULL,        -- holds algorithm, parameters, salt and hash
  password_changed_at TIMESTAMPTZ NOT NULL,
  must_reset          BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE roles (
  id   SMALLINT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE                 -- customer, admin
);
CREATE TABLE role_permissions (
  role_id    SMALLINT REFERENCES roles(id),
  permission TEXT NOT NULL,                 -- for example product:write
  PRIMARY KEY (role_id, permission)
);
CREATE TABLE user_roles (
  user_id    UUID REFERENCES users(id),
  role_id    SMALLINT REFERENCES roles(id),
  granted_by UUID REFERENCES users(id),
  granted_at TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (user_id, role_id)
);

CREATE TABLE sessions (
  id               UUID PRIMARY KEY,        -- safe to show in the device list
  user_id          UUID NOT NULL REFERENCES users(id),
  token_hash       BYTEA NOT NULL UNIQUE,   -- SHA-256 of the cookie value
  prev_token_hash  BYTEA UNIQUE,            -- the token before the last rotation
  prev_valid_until TIMESTAMPTZ,
  device_label     TEXT,
  ip_prefix        TEXT,
  user_agent       TEXT,
  created_at       TIMESTAMPTZ NOT NULL,
  last_seen_at     TIMESTAMPTZ NOT NULL,    -- at most hourly for customers, each minute for admins
  idle_expires_at  TIMESTAMPTZ NOT NULL,
  abs_expires_at   TIMESTAMPTZ NOT NULL,
  revoked_at       TIMESTAMPTZ,
  revoke_reason    TEXT
);
CREATE INDEX sessions_live_by_user ON sessions (user_id) WHERE revoked_at IS NULL;

CREATE TABLE password_reset_tokens (
  token_hash BYTEA PRIMARY KEY,
  user_id    UUID NOT NULL REFERENCES users(id),
  expires_at TIMESTAMPTZ NOT NULL,          -- 30 minutes
  used_at    TIMESTAMPTZ
);

CREATE TABLE auth_events (                  -- append only, partitioned by month
  id         UUID NOT NULL,
  at         TIMESTAMPTZ NOT NULL,
  user_id    UUID,                          -- null when the email is unknown
  session_id UUID,
  actor_id   UUID,                          -- differs from user_id for staff actions
  type       TEXT NOT NULL,                 -- login_ok, login_failed, session_revoked
  ip_prefix  TEXT,
  detail     JSONB,                         -- never a password or a token
  PRIMARY KEY (at, id)
);

CREATE TABLE outbox (                       -- mail and audit work sent after commit
  id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  topic      TEXT NOT NULL,
  payload    JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL,
  sent_at    TIMESTAMPTZ
);

CREATE TABLE products (
  id          UUID PRIMARY KEY,
  name        TEXT NOT NULL,
  price_cents BIGINT NOT NULL CHECK (price_cents >= 0),
  currency    CHAR(3) NOT NULL,
  active      BOOLEAN NOT NULL,
  version     BIGINT NOT NULL DEFAULT 1,
  updated_by  UUID REFERENCES users(id)
);
CREATE TABLE carts (
  user_id    UUID PRIMARY KEY REFERENCES users(id),  -- one cart per user
  version    BIGINT NOT NULL DEFAULT 1,
  updated_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE cart_items (
  user_id    UUID REFERENCES carts(user_id),
  product_id UUID REFERENCES products(id),
  quantity   INT NOT NULL CHECK (quantity BETWEEN 1 AND 99),
  PRIMARY KEY (user_id, product_id)
);
CREATE TABLE orders (
  id              UUID PRIMARY KEY,
  user_id         UUID NOT NULL REFERENCES users(id),
  idempotency_key TEXT NOT NULL,
  request_hash    BYTEA NOT NULL,
  status          TEXT NOT NULL,            -- placed, cancelled, fulfilled
  payment_status  TEXT NOT NULL,            -- pending, paid, failed, refunded
  payment_ref     TEXT UNIQUE,              -- provider reference, no card data
  total_cents     BIGINT NOT NULL,
  currency        CHAR(3) NOT NULL,
  created_at      TIMESTAMPTZ NOT NULL,
  UNIQUE (user_id, idempotency_key)
);
CREATE INDEX orders_by_user ON orders (user_id, created_at DESC, id DESC);
CREATE TABLE order_items (
  order_id         UUID REFERENCES orders(id),
  product_id       UUID REFERENCES products(id),
  name_at_purchase TEXT NOT NULL,
  unit_price_cents BIGINT NOT NULL,
  quantity         INT NOT NULL,
  PRIMARY KEY (order_id, product_id)
);
```

I would explain four choices.

- **Credentials sit in their own table:** Ordinary profile queries never load a password hash. The database can also give that table to the login module only.
- **The session table stores hashes of tokens:** Someone who reads the database cannot replay a session. A fast SHA-256 is enough here, because the token holds 256 random bits and cannot be guessed. A password is guessable, so it needs a slow hash.
- **The cart has no ID of its own:** Its key is the user, so there is no cart ID for an attacker to change.
- **Order items copy the name and the price:** A later product edit does not change an old order.

## 5. Architecture

**Architecture:** The shop is one application with clear modules. The login module owns the identity tables.

```text
 Browser
    |  TLS, __Host-sid cookie, X-CSRF-Token
    v
 CDN / WAF ---> Load balancer
                    |
                    v
 +-------------------------------------------------+
 | Shop application (stateless, N copies)          |
 |                                                 |
 |  session middleware --> principal               |
 |        |                {user_id, permissions,  |
 |        |                 session_id}            |
 |        v                                        |
 |  auth module | cart | orders | products | admin |
 +-----|--------------|----------------|-----------+
       |              |                |
       |              v                v
       |        PostgreSQL primary --> replicas
       |        (source of truth)      (product reads)
       |              |
       +--> Redis     +--> outbox --> email, audit store, alerts
       |    session cache, rate-limit counters
       |
       +--> hashing pool (bounded Argon2id workers)

 Payment provider -- signed webhook --> orders module
```

**One protected request:** The steps are the same on every protected route.

1. The middleware reads the cookie and computes its SHA-256.
2. It looks up the hash in Redis. On a miss it reads the primary database and fills the cache for 60 seconds.
3. It checks revocation, both expiry times and the user's status.
4. It builds a principal, which is the trusted record of who is calling.
5. The route checks the permission. The query then checks ownership.

## 6. Deep dives

**Deep dives:** I would offer the first four without being asked.

### 6.1 Password storage

- **Algorithm:** I use Argon2id, because it is slow and needs memory, which raises the cost of guessing on GPUs. I would start at 64 MiB and tune the passes until one hash takes about 100 ms on our servers. Bcrypt and scrypt are acceptable choices as well.
- **Salt:** Each password gets its own random salt. Two users with the same password then have different hashes, and precomputed tables are useless.
- **Pepper:** The server can also mix in a secret key that lives outside the database. This helps only when the database leaks and the key does not.
- **Password rules:** I require a minimum length, allow long phrases, and reject passwords from known breach lists. I do not force regular changes.
- **Upgrades:** The stored string names its parameters. After a successful login, the server rehashes when those parameters are old.

### 6.2 The login path

1. Normalize the email and reject oversized input.
2. Add one to the rate-limit counters before checking the password. Parallel guesses then cannot slip past the limit.
3. Load the credential and note `auth_version`. If the email is unknown, use a fixed dummy hash with the same parameters.
4. Run Argon2id in the bounded pool.
5. On failure, return `401 INVALID_CREDENTIALS` with one shared message.
6. On success, open a transaction and lock the user row. Check that the user is active, that `auth_version` has not changed and that `must_reset` is false. If `must_reset` is true, return the same `401` and mail a reset link, because the person typing may be the thief. Otherwise, insert a new session and an audit event, then commit.
7. Set the cookie with a fresh random token.

**Password guessing:** I limit by IP, by account, and by the pair of both. After 10 failures in 15 minutes for one account, new devices wait longer or must pass a challenge. I avoid a hard lock, because an attacker could then lock out any customer on purpose. A device that logged in before gets its own allowance. I also watch the global failure rate, since password spraying tries one password on many accounts and stays under each account limit.

**Account enumeration:** Four places can leak whether an email exists.

- **Login message:** An unknown email and a wrong password give the same status, body and headers.
- **Login timing:** The dummy hash makes both paths do the same slow work.
- **Rate limits:** The counters use the submitted email, even when no account exists. A `429` therefore reveals nothing.
- **Registration and reset:** Both return `202` with the same text and send mail in the background. If the account exists, the owner gets a mail that says so. Registration hashes the password in both cases, so the timing matches.

**Taking over a registration:** An attacker could register a victim's email with the attacker's own password and hope that the victim clicks the link. For this reason `verify-email` asks for the password again, and the user row is created only then. The victim does not know the attacker's password, so the attempt fails. The cost is one more form field.

**Session fixation:** The server never upgrades an existing session. A successful login always creates a new random token, and the server ignores a token that it did not issue. The `__Host-` prefix also stops a weaker subdomain from planting the cookie.

**CSRF:** The browser attaches the cookie by itself, so another site could try to send a request for the user. `SameSite=Lax` blocks most of these requests. Every request that changes state must also carry a CSRF token tied to the session and a matching `Origin` header. Login itself checks `Origin`, because an attacker may try to log the victim in to the attacker's account.

### 6.3 Cookie sessions or JWTs

| Point | Opaque session in a cookie | Short JWT plus refresh token |
|---|---|---|
| Check on each request | One cache lookup | Local signature check |
| Logout and revocation | Takes effect on the next request | Access token lives until it expires, unless a denylist exists |
| Role change | Visible as soon as the cache entry changes | Old role stays in the token until it expires |
| Moving parts | One session table and one cache | Signing keys, key rotation, refresh rotation, reuse detection |
| Many services or regions | Needs a shared store or a gateway | Works well, since services need only public keys |
| Failure of the store | Hurts every request | Hurts refresh and login only |

**My choice:** I choose opaque sessions. This shop has one application, one region and about 5,000 requests per second at peak. The lookup costs about a millisecond, and in return logout works at once. A JWT would save a lookup that we can afford and would make revocation harder.

**What would change my mind:** I would switch when several teams run separate services, when services in other regions must check identity locally, or when outside clients call the API. A middle step also exists. The gateway can check the opaque cookie and give internal services a JWT that lives for about one minute. Browsers never see that token.

**The JWT design, if the interviewer prefers it:**

- The access token lives 10 minutes and carries `sub`, `sid`, `aud`, `iss`, `exp` and a key ID. Services accept one fixed algorithm and fetch public keys from a cached key endpoint.
- The refresh token is an opaque random value in a `Secure`, `HttpOnly` cookie. The server stores only its hash, with a `family_id`, an expiry and a `replaced_by` link.
- Each refresh marks the old token as used and issues a new one in the same transaction.
- A used token that appears again means that two parties hold the same chain. The server revokes the whole family and alerts the user.
- Logout revokes the family. Sensitive routes also check a small denylist of `sid` values, and each entry lasts only 10 minutes.
- Page scripts keep the access token in memory. They never put it in `localStorage`, because any injected script could read it there.

### 6.4 Session lifetime, refresh and revocation

- **Lifetime:** A customer session ends after 14 idle days and after 90 days in every case. An administrator session ends after 30 idle minutes and after 8 hours.
- **Refresh:** The login response includes `refresh_after`, which is one day. The client then calls `/refresh`, and the server rotates the token and extends the idle limit. A daily refresh is too slow for the 30-minute administrator limit. Administrator routes already read the primary database, so an administrator request also moves `idle_expires_at` forward, at most once per minute.
- **Two tabs at once:** The rotation is one conditional update that matches the old `token_hash`, so only one request wins. The old token stays valid for 60 seconds as `prev_token_hash`. The losing request gets a `200` and no new cookie, because the winner's reply sets the new cookie in the same browser. The server also overwrites the old token's cache entry with its new end time. That write is a small atomic script that skips a "revoked" marker, so a slow rotation cannot undo a logout.
- **Old token after 60 seconds:** The server revokes the session, because a stolen copy is one likely cause. A browser that never received the new cookie must also log in again. That case is rare, and I accept it. The row remembers only the latest old token, so an older one gets a plain `401`. Detecting reuse of every past token would need a history table.
- **Logout:** The server sets `revoked_at` in the database and then writes a "revoked" marker to Redis under the token hash and the previous token hash.
- **Several devices:** Each login has its own row. The user can list devices, end one of them, or end them all.

**The stale cache race:** A slow request can read a live session from the database just before a logout. It could then write that old value into Redis after the logout. I prevent this with two rules. A cache fill uses "set only if absent", so it cannot replace a revoked marker. The marker lives for 120 seconds, which is longer than any request may take. If the marker write fails, the entry still expires within 60 seconds, because a cache hit never extends it.

**Sensitive actions:** Placing an order, changing a password and every administrator route read the session from the primary database. Revocation there has no delay.

**The password reset race:** An attacker may start a login with the old password just before the owner resets it. The reset raises `auth_version` and revokes all sessions. Step 6 of the login then finds a different version under the row lock and stops. Without that check, the attacker could get a new session after the reset.

### 6.5 Access control

**Two checks on every route:** The permission check answers "may this role use this route?" The ownership check answers "does this row belong to this user?" Many real leaks come from code that does only the first check.

```sql
SELECT id, status, payment_status, total_cents, created_at
FROM orders
WHERE id = :order_id AND user_id = :principal_user_id;
```

- **Put ownership in the query:** The data-access functions for carts and orders require a principal argument. A developer then cannot forget the filter without changing the function.
- **Deny by default:** A route with no declared permission fails a test at build time.
- **Second layer:** Row-level security in PostgreSQL can enforce the same rule inside the database.
- **Administrators:** The admin role holds `product:write`. It does not hold `order:read_any` or any payment permission. Admin accounts need a second factor, and each product change records who made it.

### 6.6 Creating an order

1. Start a transaction and lock the user's cart row.
2. Look for an order with the same user and idempotency key. Return it if the request hash matches, or return `422` if it differs.
3. Check `cart_version`, read current prices, and compare the total with `expected_total_cents`.
4. Insert the order and its items. Reserve stock here, as c055 describes.
5. Empty the cart, raise its version and commit.
6. Create the payment at the provider with the order ID as the provider's idempotency key.

If the payment call in step 6 fails, the reply still returns the order, with `payment_url` set to null. A retry with the same key creates the payment again safely.

The key lookup comes after the lock, so two copies of one request run in turn and return the same order. The payment call happens after the commit, so a slow provider does not hold a database lock. A signed webhook later moves `payment_status` from `pending` to `paid` or `failed`. The update names the expected old status, so a repeated webhook changes nothing. A periodic job asks the provider about orders that stay `pending`.

### 6.7 Response to a stolen credential

1. In one transaction, revoke all sessions, cancel unused reset tokens, raise `auth_version` and set `must_reset`.
2. Write the revoked markers to Redis.
3. Notify the user through the known email, and list the recent devices and orders.
4. Require a reset, and ask for a second factor on the next login if one exists.
5. Search the audit events for the same IP range or device across other accounts.

If the whole database leaks, the token hashes are useless to the attacker. The password hashes can still be guessed slowly, so I would force resets, rotate the pepper as users log in, and end every session.

### 6.8 Scaling the login service

- **Stateless servers:** Any copy can serve any request, so I add copies behind the load balancer.
- **A bounded hashing pool:** Hashing has its own workers and a short queue. When the queue is full, the server returns `503` quickly. Cart and product traffic stays healthy during a login attack.
- **Database load from sessions:** A visit has about 40 requests over 10 minutes. With a 60-second cache, that is at most about 10 database reads per visit, or 25% of requests. The peak is then about 1,250 indexed reads per second, which one primary can serve.
- **Audit off the critical path:** The login transaction writes a small outbox row. A worker copies it to the audit store, so a slow audit store cannot block a login.
- **Next step:** Sessions can be split by token hash if the table outgrows one primary. The hash is spread evenly, but logout-all then needs an index from user to sessions.

## 7. Trade-offs

**Trade-offs:** Each choice below gives something up.

| Choice | Gain | Cost |
|---|---|---|
| Opaque sessions | Logout works at once, and the design is simple | Every request depends on a shared store |
| 60-second session cache | About four times fewer database reads | Up to 60 seconds of delay if a marker write fails |
| Slow delays in place of hard locks | An attacker cannot lock out customers | A patient attacker gets some guesses every day |
| Same reply for every registration | No account leak | A user with an old account learns about it only by mail |
| `404` for another user's order | No proof that the order exists | Support staff need the audit log to explain it |
| Permissions in tables | New roles need no code change | Two more joins on a cache miss |
| One application | Fewer failures between parts | Login and shop code are deployed together |

## 8. Failure modes and monitoring

**Failure modes and monitoring:** I would describe each failure with what users see.

| Failure | Behavior |
|---|---|
| Redis is down | The middleware reads sessions from the primary, which is sized for 5,000 indexed reads per second. Revocation stays exact, because the database is the source of truth. |
| Rate-limit counters are down | Each server uses a stricter local limit. Logins never run without a limit. |
| The primary database is down | Product pages still work from replicas and the CDN. Login, cart and checkout return `503` until failover. |
| A replica is behind | Session checks never use replicas, so an old replica cannot revive a session. |
| The mail provider is down | The outbox keeps the messages and retries. The API reply stays the same. |
| A payment webhook is lost | The periodic job asks the provider and fixes the status. |

**Metrics:** I track these signals.

- **Login health:** I track success rate, p50 and p99 latency, and hashing queue length.
- **Attack signs:** I track failures by IP range, distinct accounts per IP, reuse of old session tokens, and the rate of `429`.
- **Access control:** I alert when one session gets many `404` replies on order IDs, because someone may be trying IDs.
- **Sessions:** I track cache hit rate, failed marker writes and the delay from revocation to effect.
- **Admin actions:** I alert on every role grant.

**Tests that matter:** One test creates two users and calls every customer route of user A with the IDs of user B. Another runs a reset during a login. A third checks that logs contain no password, cookie or token.

## 9. Follow-ups

**Follow-ups:** These answer the practice probes in `question.md`.

1. **Login during a password reset:** The old password cannot create a session, because `auth_version` changed. Section 6.4 gives the steps.
2. **Two tabs refresh together:** One tab rotates the token. The other tab uses the 60-second grace period, and both continue.
3. **The cache goes down:** Users stay logged in through the database. A revoked session cannot come back there, because the row holds `revoked_at`. After a short outage, an old cache entry can live for at most 60 seconds.
4. **Mobile and many services:** A mobile app keeps a refresh token in the system's secure storage and uses short access tokens. I would use the JWT design from section 6.3 at that point, preferably through a standard OAuth flow with PKCE.
5. **Guest carts:** A guest gets a separate random cart cookie that grants no account access. Login creates a new session token, merges the guest cart into the user's cart in one transaction, and deletes the guest cart.
6. **A stronger hash:** The server rehashes after each successful login. For inactive accounts, it can wrap the old hash inside the new one, so no weak hash stays in the database.
7. **Support access:** I add a support role with `order:read_any` on a separate route. The agent enters a reason, access ends after a short time, and every read is recorded. Payment details stay hidden.
8. **Second factor:** After the password step, login returns a short-lived challenge in place of a session. The session is created only after a passkey or a one-time code succeeds. I would require this for administrators first.

## 10. What a strong answer shows at each level

**What a strong answer shows at each level:**

- **Intern:** The candidate gives clean tables with keys, names the main APIs, and stores salted slow hashes. They take the user ID from the session, explain logout, and choose sessions or JWTs with a reason.
- **New grad:** The candidate also covers enumeration, fixation, CSRF, idempotent orders and refresh rotation. They separate the permission check from the ownership check.
- **Mid level:** The candidate also sizes the hashing cost, places rate limits before the hash, and explains cache behavior on revocation. They describe what users see when each part fails.
- **Senior:** The candidate finds the races, such as login during a reset or a late cache fill. They say when the session choice should change, and they define metrics, tests and an incident plan.

**Common mistakes:** Weak answers put the user ID in the request body, keep tokens in `localStorage`, or hash passwords with plain SHA-256. They also claim that deleting a cookie revokes a JWT. Some spend most of the time on product search, although the prompt is about login.
