# j015: Python requests library debugging (BugSquash)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** onsite debugging round (bug squash) | **Difficulty:** hard | **Reported month:** Sep 2026 | **Mentions:** 4

**Source:** a reported Stripe interview (Sep 2026). The source gives the task, one bug in detail and the three tests behind examples 1 to 3. It does not show the starter archive or describe the other planted bugs. The one-file starter, bugs 2 to 4 and examples 4 to 8 are this bank's own.

## Problem

You receive a checkout of the Python `requests` library with bugs planted in it. Some tests fail. Run them, trace each failure into the library, explain the cause and repair it. The format is the same as the older Mako debugging round, and only the code base is new.

One reported bug works like this. A client sends a `POST` and the server answers with HTTP 307. The client must send the `POST` again to the new address with the same body. This works when the body is a plain string. When the body is a seekable stream, the call times out. The repair must also work for a stream that the caller has already read in part. Both the first request and the redirected request must then carry only the unread part.

**The practice version:** The real tests call an outside echo service. This folder replaces the network with a function, so everything runs offline. `buggy_starter.py` is a small model of the library with four separate bugs. One is the reported bug, and this bank added three.

```bash
cp buggy_starter.py exercise.py
practicebank test j015
practicebank blank j015 --force     # bring back the blank exercise
```

**The API:** Keep these names and parameters.

- `Session(transport, max_redirects=30)` has `request(method, url, *, data, headers, params, allow_redirects=True)`, `get(url, ...)`, `post(url, data, ...)` and `send(prepared, allow_redirects=True)`. Each one returns the final `Response`.
- `PreparedRequest()` has `prepare(method, url, headers, data, params)`, `prepare_body(data)` and `copy()`. Its fields are `method`, `url`, `headers` and `body`.
- `Response` has `status_code`, `headers`, `content`, `url`, `request`, `history` and the property `is_redirect`.
- `super_len(data)` returns the number of bytes that a body will send, or `None` when that is unknown. It expects a body that is already bytes or a stream. `prepare_body` turns a string or a form into bytes before it calls `super_len`, so a raw string gives `None`.
- The errors are `ReadTimeout`, `TooManyRedirects` and `UnrewindableBodyError`.

**The transport:** `transport(request)` takes a `PreparedRequest` and returns a `Response`. It reads the body from its current position to its end. It then compares the bytes with `Content-Length`, unless `Transfer-Encoding` is `chunked`. It raises `ReadTimeout` when bytes are missing, because a real server would wait for them. The transport in `test_solution.py` is correct.

## Examples

Examples 1 to 3 come from the source. Each one posts to an address that answers 307 and points at an echo address. Each expects final status 200, a first `history` entry with status 307 and `is_redirect` true, and the echoed text below. The original tests also set a timeout of 5 seconds.

| # | Body | Echoed text |
|---|---|---|
| 1 | `'test'` | `'test'` |
| 2 | `BytesIO(b'test')` | `'test'` |
| 3 | `BytesIO(b'hello world')` after the caller read 5 bytes | `' world'`, with the leading space |

Examples 4 to 8 are this bank's own.

| # | Call | Result |
|---|---|---|
| 4 | POST `BytesIO(b'hello world')` after 6 bytes were read, with no redirect | echo `'world'`, `Content-Length` is `5` |
| 5 | `max_redirects=3` and a server that always answers 301 to itself | `TooManyRedirects` after 4 requests |
| 6 | POST `'test'` with headers `content-type` and `X-Id: 7`, answered by 303 | a `GET` with no body, and `X-Id` is its only header |
| 7 | POST `'x'` through 307, 308 and 302 | `history` statuses are `[307, 308, 302]`, and the methods sent are POST, POST, POST, GET |
| 8 | POST a generator that yields `b'te'` and `b'st'` | echo `'test'` without a redirect, `UnrewindableBodyError` with a 307 |

## Constraints

- The source gives no size limits and no round length.
- Repair the library. Do not change the tests or the transport.
- A body can be large, so do not load a stream into memory. The transport must receive the caller's own stream object.
- Use the standard library only.

## Variants

The source page shows no variants. Two short mentions in the same source are related.

1. **307 and 308:** A listing title asks for the same repair on both status codes. The tests here cover both.
2. **HTTP redirect library (Q1 2026):** A trend report names a debugging round with the keywords 301 redirect, cursor and infinite loop. It is not confirmed that it used the same code. Example 5 is this bank's guess at the infinite loop part.

## Follow-ups

The source shows no follow-ups. These are likely questions that this bank added.

1. The caller has already read a prefix of the stream. Which bytes should each request carry, and why?
2. Why not read the whole stream into memory, or copy the stream?
3. What should happen when the body is a generator or a socket?
4. A string body and a stream body can both end in `ReadTimeout` here. How do you tell the causes apart?
5. Would the same repair make automatic retries after a connection error safe?
6. Two threads send the same prepared request. What goes wrong?
7. Your debugger does not start in the interview. What do you do?
8. How would you test this repair in the real library without the outside service?

## Assumptions

1. **Status codes:** 301, 302, 303, 307 and 308 are redirects when a `Location` header is present. Without it, the answer is final.
2. **Method:** 303 and 302 turn every method except `HEAD` into `GET`. 301 turns only `POST` into `GET`. 307 and 308 keep the method.
3. **Body:** Only 307 and 308 keep the body. After any other redirect the body is gone for the rest of the chain, along with `Content-Length`, `Content-Type` and `Transfer-Encoding`. A `PUT` answered by 301 therefore stays a `PUT` without a body.
4. **Limit:** `max_redirects` is the number of redirects that may be followed. A chain of exactly that length works, and one more raises `TooManyRedirects`. Zero is allowed. A negative number, a bool or another type raises `ValueError`.
5. **History:** It holds the earlier answers, oldest first. Each answer in it has its own shorter history.
6. **Start of a stream:** It is the position at the time of `prepare`. Moving the stream between `prepare` and `send` is a caller error.
7. **Used-up streams:** A stream at its end, or past its end, sends `Content-Length: 0`.
8. **Unknown length:** The request uses `Transfer-Encoding: chunked`.
9. **Bodies that cannot be read twice:** They work when no second send is needed. A 307 or 308 raises `UnrewindableBodyError` before the second request goes out.
10. **Empty bodies:** `None`, `''`, `b''`, `{}` and `[]` mean no body. The request then carries `Content-Length: 0`, except for `GET` and `HEAD`.
11. **Text:** A string is sent as UTF-8, and the length counts bytes. A text-mode stream raises `ValueError`. A type that is not a body raises `TypeError`.
12. **Headers:** Names are stored in title case, and the transport returns them that way. A length header from the caller is replaced.
13. **Authorization:** It is removed when the scheme, the host or the port changes.
14. **No redirects:** `allow_redirects=False` returns the first answer and leaves the stream where the send left it.
15. **Time:** The model has no clock, so it takes no `timeout` argument. The transport raises `ReadTimeout` at once.
