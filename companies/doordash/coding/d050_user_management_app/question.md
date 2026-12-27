# d050: Full-stack user management app with create, edit, delete and search

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** untagged. **Level:** untagged. **Round:** coding round, about 60 minutes, AI tools not allowed. **Reported month:** untagged. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported DoorDash interview (month untagged). The question page was available, and its hint and solution panels were closed. The report states only the task and a few requirements. The data model, the status codes, the search rule and the paging rule are practice assumptions.

## Problem

Build a user management application with React, Next.js and API Routes. You write both the screen and the backend, and the screen calls the backend to create, read, update and delete users.

**What the report states:**

- The app supports creating, reading, updating and deleting users.
- You implement the frontend and the backend APIs.
- Search and pagination were part of the round. The interviewer said not to worry about finishing pagination.
- A simple data model is fine.
- The round lasted about 60 minutes, and AI tools were not allowed.

**The screen:** It shows a list of users, a form that creates a user, and controls that edit and delete one.

**The backend contract:** A user is `{id, name, email}`, and the server chooses the id.

| Request | Success | Meaning |
|---|---|---|
| `GET /api/users` | 200 `{items, total}` | list or search users |
| `POST /api/users` | 201 with the user | create a user |
| `GET /api/users/{id}` | 200 with the user | read one user |
| `PUT /api/users/{id}` | 200 with the user | replace the name and the email |
| `DELETE /api/users/{id}` | 204 with a `null` body | delete a user |

The list request takes the optional query parameters `q`, `page` and `page_size`.

**What to implement for practice:** The test file checks the backend rules through a Python model of the API.

- `UserApi(initial_users=())` holds the users. It raises `ValueError` for bad starting data.
- `UserApi.handle(method, path, body=None)` returns `{"status": ..., "body": ...}`. The path may carry a query string, and the body is already parsed JSON.
- `validate_user(data)` returns a dict from field name to message, and `{}` for valid input.
- `run_request(payload)` starts from `payload["initialUsers"]` and answers `payload["request"]`.

## Examples

**Example 1 (from the source):**

```text
Input:  {"initialUsers": [], "request": {"method": "GET", "path": "/api/users"}}
Output: {"status": 200, "body": {"items": [], "total": 0}}
```

**Example 2 (from the source, as an acceptance check):**

1. Create `{"name": "Alice", "email": "alice@example.com"}`. She appears in the list.
2. Edit her name. The list shows the new name.
3. Delete her. Reading her afterwards fails.

**Example 3 (ours):**

```text
Users: 1 Alice Smith alice@example.com, 2 Bob bob@ALICE.org
GET /api/users?q=ALICE&page=2&page_size=1
-> 200 {"items": [{"id": 2, "name": "Bob", "email": "bob@ALICE.org"}], "total": 2}
```

## Constraints

The source gives 0 to 100 users for testing and no production target. The other rules here are choices made for practice.

- **Storage:** Data lives in memory and may be lost on restart.
- **Ids:** They are whole numbers from 1, and a deleted id is never used again. Starting users keep their ids, which have at most 18 digits, and new ids are larger than all of them.
- **Name:** It is a string that is not empty after trimming spaces at both ends. The trimmed text is stored.
- **Email:** It is trimmed first. It has no spaces, exactly one `@`, a non-empty part before it, and at least two non-empty parts separated by dots after it. Two users may share an email.
- **Extra fields:** The server ignores them, including a client-sent `id`.
- **Search:** `q` is trimmed and matches as a substring of the name or of the email, ignoring case. An empty `q` matches everyone. A match cannot span both fields.
- **Order:** Users are listed by ascending id.
- **Paging:** Filter first, then cut the page. `total` counts all matches. With neither `page` nor `page_size`, return every match. Otherwise `page` defaults to 1 and `page_size` to 10. A page past the end is empty.
- **Paging values:** Each is a positive whole number in ASCII digits with no leading zero, of at most 18 digits. `page_size` is at most 100. Anything else is a 400.
- **Repeated query parameters:** The first value wins.
- **Id in the path:** It follows the same digit rule. A badly formed id is a 400, and a well formed id with no user is a 404.
- **Errors:** The body is `{"error": message}`. A field validation failure also has `"fields"`, from field name to message. A body that is not an object uses the field name `body`.
- **Routes and methods:** An unknown route is a 404, including a trailing slash. A known route with another method is a 405.
- **Check order for one user:** The server checks the method, then the id format, then that the user exists, then the body.

## Variants

The source shows no variant. Pagination is its one extension, and the contract above includes it.

## Follow-ups

The source shows no follow-up beyond pagination. These are ours.

1. How do you keep the data after a restart?
2. How do you make emails unique?
3. Two people edit the same user at once. What happens, and how do you stop a lost update?
4. The user types fast in the search box. What can go wrong on the screen?
5. There are now ten million users. What changes in search and paging?
6. What would you add before this goes to production?
7. How would you test the whole app?

## Assumptions

- **Data model:** A user has only `id`, `name` and `email`. The source page calls this a practice assumption.
- **Validation:** The source page assumes a non-empty name and a valid email format. The exact trimming and email rules are our choice.
- **Status codes:** 400 and 404 come from the source page's practice assumptions. 201, 204 and 405 are our choice.
- **Update:** `PUT` replaces both fields. There is no `PATCH`.
- **Search and paging:** The source page assumes a case-insensitive substring match, filtering before paging and ascending ids. The parameter names, defaults and limits are ours.
- **Capacity:** A scan of the whole list is acceptable at 100 users.
