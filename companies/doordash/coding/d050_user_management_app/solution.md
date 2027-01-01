# d050: Solution

The source's hint and solution panels were closed, so everything here is our own work.

**Clarifying questions:**

- Which fields does a user have, and which are required?
- Must emails be unique?
- Is in-memory storage acceptable?
- Which fields does search look at, and does case matter?
- Is pagination required, or should I leave it until the end?
- Do you want the App Router or the Pages Router?
- May I look up Next.js syntax?

**Brute force:** Keep users in an array. Each read, edit or delete walks the array, so it costs $O(n)$. Making ids from `length + 1` is a bug, because creating after a delete can repeat an id.

**Optimal approach:** Keep a map from id to user and a counter for the next id. A map finds one user without a walk. It also keeps the order of insertion. New ids only grow, so the insertion order is the id order and listing needs no sort. Search scans every user, then the page is cut from the matches.

**Why it is optimal:** A read, edit or delete takes expected constant time in the number of users, which cannot be improved in order of growth. A substring search with no prebuilt index must look at every user to report an exact `total`, because any user it skips could be a match. Returning $m$ users takes at least $m$ steps.

**Complexity:** Let $n$ be the number of users and $L$ the length of the longest name or email. Create, read, edit and delete are expected $O(1)$ in the number of users, plus $O(L)$ to check and copy text. A simple bound for listing is $O(n \cdot L \cdot |q|)$ in the worst case, and it usually behaves like $O(n \cdot L)$. Space is $O(n \cdot L)$.

**Variants:**

- **Pagination:** Apply the filter first and then slice from $(page - 1) \cdot size$. Report the number of matches as `total`, so the screen can compute the page count.
- **Partial update:** A `PATCH` would validate only the fields that were sent, and would reject an empty body.

**Follow-ups:**

1. **Persistence:** I would use PostgreSQL with `id BIGINT GENERATED ALWAYS AS IDENTITY`. The route handlers keep their contract, and the storage code changes to queries.
2. **Unique emails:** I would add a unique index on `lower(email)` and return 409 on a conflict. A check in application code alone lets two concurrent creates both pass.
3. **Concurrent edits:** The last write wins today. I would add a `version` column, send it with each edit, and update only where the version still matches. A miss returns 409, and the screen reloads the row.
4. **Fast typing:** An old response can arrive after a newer one and overwrite the list. I cancel the earlier request with `AbortController`, and I wait about 250 ms after the last key.
5. **Ten million users:** I would search in the database with a trigram index, such as `pg_trgm` in PostgreSQL, or in a search service. I would page by cursor with `WHERE id > :last_id ORDER BY id LIMIT :size`. Offset paging reads and discards all the skipped rows.
6. **Production:** I would add authentication and a permission check on every request, reads included. I would also add length limits, rate limits, logging without email addresses, and CSRF protection if cookies carry the session.
7. **Testing:** I would unit test the store and the validator, and call the route handlers with real `NextRequest` objects, because the list handler reads `request.nextUrl`. One browser test would create, edit, search and delete a user.

**Pitfalls:**

- Route parameters are strings, so `"1"` does not equal the number `1` in a JavaScript `Map`.
- `request.json()` throws on bad JSON, and that must become a 400.
- A 204 response must have no body, so the client must not parse it.
- `fetch` does not throw on 400 or 404, so the client must check `response.ok`.
- A module-level store can be reset or duplicated by development reloads. Storing it on `globalThis` helps within one server process. Several server instances still do not share it.
- Validation in the form is only a convenience. The server must validate again.
- Deleting the last user on a page can leave an empty page.
- Python's `casefold` and JavaScript's `toLowerCase` differ for some letters, such as the German sharp s.

**How to say it in the interview:**

1. "I will fix the contract first: the user shape, five requests and their status codes."
2. "I will write the store and the validator, then the two route files, and try them with a request."
3. "Next comes the list and the create form, so one full path works early."
4. "Then I add edit and delete, and I show server errors on the screen."
5. "Then I add search, and I guard against old responses."
6. "Pagination is last. I will filter first and then slice. After that I can talk about a database."

## The real code (not run)

The code below was not run, type checked or built. It assumes the App Router of Next.js 15, where `params` is a promise. The Python files in this folder are the tested model of the same rules. The code does not reproduce every edge rule of the model. For example, Next.js handles trailing slashes and wrong methods itself.

`lib/users.ts`

```ts
export type User = { id: number; name: string; email: string };

type Store = { users: Map<number, User>; nextId: number };
const g = globalThis as unknown as { userStore?: Store };
export const store: Store = (g.userStore ??= { users: new Map(), nextId: 1 });

const EMAIL = /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/;

export function parseUser(data: unknown) {
  if (typeof data !== "object" || data === null || Array.isArray(data)) {
    return { fields: { body: "expected a JSON object" } };
  }
  const raw = data as Record<string, unknown>;
  const name = typeof raw.name === "string" ? raw.name.trim() : "";
  const email = typeof raw.email === "string" ? raw.email.trim() : "";
  const fields: Record<string, string> = {};
  if (!name) fields.name = "name is required";
  if (!EMAIL.test(email)) fields.email = "email is not valid";
  return Object.keys(fields).length ? { fields } : { value: { name, email } };
}

// ASCII digits, no leading zero. Fifteen digits stay exact in a JavaScript number.
export function positiveInt(text: string): number | null {
  return /^[1-9][0-9]{0,14}$/.test(text) ? Number(text) : null;
}

export const fail = (status: number, error: string, fields?: object) =>
  Response.json(fields ? { error, fields } : { error }, { status });
```

`app/api/users/route.ts`

```ts
import { NextRequest } from "next/server";
import { fail, parseUser, positiveInt, store } from "@/lib/users";

export async function GET(request: NextRequest) {
  const params = request.nextUrl.searchParams;
  const q = (params.get("q") ?? "").trim().toLowerCase();
  const rawPage = params.get("page");
  const rawSize = params.get("page_size");
  const page = rawPage === null ? 1 : positiveInt(rawPage);
  const size = rawSize === null ? 10 : positiveInt(rawSize);
  if (page === null || size === null || size > 100) return fail(400, "bad paging value");

  const matches = [...store.users.values()].filter(
    (u) => u.name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q),
  );
  const paged = rawPage !== null || rawSize !== null;
  const items = paged ? matches.slice((page - 1) * size, page * size) : matches;
  return Response.json({ items, total: matches.length });
}

export async function POST(request: NextRequest) {
  const parsed = parseUser(await request.json().catch(() => null));
  if (!parsed.value) return fail(400, "invalid input", parsed.fields);
  const user = { id: store.nextId++, ...parsed.value };
  store.users.set(user.id, user);
  return Response.json(user, { status: 201 });
}
```

`app/api/users/[id]/route.ts`

```ts
import { fail, parseUser, positiveInt, store, User } from "@/lib/users";

type Context = { params: Promise<{ id: string }> };

// Returns the user, or the error response to send.
async function find(context: Context): Promise<User | Response> {
  const id = positiveInt((await context.params).id);
  if (id === null) return fail(400, "bad id");
  return store.users.get(id) ?? fail(404, "user not found");
}

export async function GET(_request: Request, context: Context) {
  const found = await find(context);
  return found instanceof Response ? found : Response.json(found);
}

export async function PUT(request: Request, context: Context) {
  const found = await find(context);
  if (found instanceof Response) return found;
  const parsed = parseUser(await request.json().catch(() => null));
  if (!parsed.value) return fail(400, "invalid input", parsed.fields);
  // The user may have been deleted while the body was being read.
  if (!store.users.has(found.id)) return fail(404, "user not found");
  const updated = { id: found.id, ...parsed.value };
  store.users.set(found.id, updated);
  return Response.json(updated);
}

export async function DELETE(_request: Request, context: Context) {
  const found = await find(context);
  if (found instanceof Response) return found;
  store.users.delete(found.id);
  return new Response(null, { status: 204 });
}
```

`app/page.tsx` (search and paging buttons included, styling left out)

```tsx
"use client";
import { FormEvent, useEffect, useState } from "react";
import type { User } from "@/lib/users";

const SIZE = 10;
const EMPTY = { name: "", email: "" };

export default function Page() {
  const [users, setUsers] = useState<User[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [form, setForm] = useState(EMPTY);
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0); // bump to reload the list
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const query = new URLSearchParams({ q, page: String(page), page_size: String(SIZE) });
        const res = await fetch(`/api/users?${query}`, { signal: controller.signal });
        if (!res.ok) throw new Error();
        const data = await res.json();
        const last = Math.max(1, Math.ceil(data.total / SIZE));
        if (page > last) return setPage(last); // the page emptied after a delete
        setUsers(data.items);
        setTotal(data.total);
        setError(""); // an earlier load error no longer applies
      } catch {
        if (!controller.signal.aborted) setError("Could not load users");
      }
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [q, page, version]);

  function reset() {
    setEditing(null);
    setForm(EMPTY);
  }

  async function send(url: string, method: string, body?: object) {
    setBusy(true);
    setError("");
    try {
      const res = await fetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: body ? JSON.stringify(body) : undefined,
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        setError(Object.values(data.fields ?? {}).join(", ") || data.error || "Request failed");
        return false;
      }
      setVersion((v) => v + 1);
      return true;
    } catch {
      setError("Network error");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    const url = editing === null ? "/api/users" : `/api/users/${editing}`;
    if (await send(url, editing === null ? "POST" : "PUT", form)) reset();
  }

  async function remove(id: number) {
    if ((await send(`/api/users/${id}`, "DELETE")) && editing === id) reset();
  }

  return (
    <main>
      <form onSubmit={submit}>
        <input aria-label="Name" placeholder="Name" value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <input aria-label="Email" placeholder="Email" value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <button disabled={busy}>{editing === null ? "Create" : "Save"}</button>
        {editing !== null && <button type="button" onClick={reset}>Cancel</button>}
      </form>
      {error && <p role="alert">{error}</p>}
      <input aria-label="Search" placeholder="Search" value={q}
        onChange={(e) => { setQ(e.target.value); setPage(1); }} />
      <ul>
        {users.map((u) => (
          <li key={u.id}>
            {u.name} ({u.email})
            <button onClick={() => { setEditing(u.id); setForm({ name: u.name, email: u.email }); }}>
              Edit
            </button>
            <button disabled={busy} onClick={() => remove(u.id)}>Delete</button>
          </li>
        ))}
      </ul>
      <button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
      <button disabled={page * SIZE >= total} onClick={() => setPage(page + 1)}>Next</button>
    </main>
  );
}
```
