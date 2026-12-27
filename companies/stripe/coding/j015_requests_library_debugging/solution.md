# j015: Python requests library debugging (solution)

**Clarifying questions:**

1. Which tests fail now, and may I assume that the tests are correct?
2. Must a partly read stream resume where the caller left it? The third source test says yes.
3. What should happen when a body cannot be read twice?
4. May I add a private field to the prepared request?
5. Do you want a small repair for each bug, or also a new regression test?

**Brute force:** Read the stream into bytes at prepare time and send those bytes on every hop. With $B$ body bytes and $k$ redirects that keep the body, this sends $(k+1)B$ bytes and holds $O(B)$ extra memory. It makes the tests for the echoed text pass. It is a bad repair, because people pass a stream to avoid loading a large file.

**Optimal approach:** Compare the passing test with its failing neighbor. Only the body type differs, so the fault is in stream handling. Then follow the stream through the library.

The key insight is that a stream has a cursor, and every send moves it. The first send leaves the cursor at the end. The redirected request shares the same stream object, so it reads `b''`. Its `Content-Length` still promises the old length, so the server waits for bytes and the client waits for an answer. The test sees only `ReadTimeout`.

The repair has one idea in three places:

1. `PreparedRequest.prepare_body` records the cursor before anything reads the stream.
2. `PreparedRequest.copy` carries that number to the new request. The stream itself is shared.
3. `Session._resolve_redirects` (`resolve_redirects` in the real library) seeks back to that number before it sends again. In this model the line is in its helper `_next_request`.

The starter holds four bugs. Bug 1 is from the source, and this bank added the others.

| # | Bug | Symptom | Repair |
|---|---|---|---|
| 1 | The start of the stream is not recorded, not copied and not restored | Example 2 raises `ReadTimeout` on the second request | The three steps above |
| 2 | `super_len` returns the total size | Examples 3 and 4 raise `ReadTimeout` on the first request | Return the end minus the current position, and at least 0 |
| 3 | The history list is rebuilt on every hop | A loop never ends once the limit is 2 or more, and `history` keeps one entry | Create the list once, before the loop |
| 4 | A redirect that drops the body keeps the headers that describe it | Example 6 raises `ReadTimeout`, even with a string body | Remove the three body headers with the body |

Bugs 1 and 2 overlap. After you repair only bug 1, example 2 passes and example 3 still fails. Do not undo a correct repair because a second test is still red.

**Why it is optimal:** The transport here reads the whole body on every request, so $k$ redirects that keep the body need at least $(k+1)B$ bytes in total. This repair reads and sends exactly that many. A real server that answers early can need fewer bytes. It adds one integer of state and one `seek` for each kept hop, so it needs no copy of the body.

**Complexity:** For a chain of $h$ redirects, of which the first $k$ keep the body, the time is $O((k+1)B + h^2)$. The $h^2$ term comes from the history list that each response owns, and $h$ is at most `max_redirects`. The extra memory is $O(1)$ for the stream and $O(h^2)$ references for the histories. String and form bodies are encoded once and take $O(B)$ memory.

**Variants:**

1. **307 and 308:** Both codes keep the method and the body, so one set, `KEEP_BODY_CODES`, serves both.
2. **Infinite loop on 301:** This is bug 3. A limit on the count is enough to stop every loop. A set of visited addresses is weaker, because a server may redirect to the same address once to set a cookie and then answer normally.

**The same repair in the real library:** I wrote this sketch from memory of the library, and I did not run it. Check the names against the checkout you receive.

```python
# models.py, PreparedRequest.__init__
self._body_position = None

# models.py, stream branch of PreparedRequest.prepare_body, after body = data
if getattr(body, "tell", None) is not None:
    try:
        self._body_position = body.tell()
    except OSError:
        self._body_position = object()      # a stream that cannot be rewound

# models.py, PreparedRequest.copy
p._body_position = self._body_position

# sessions.py, resolve_redirects, just before self.send(...)
if prepared_request._body_position is not None and prepared_request.body is not None:
    rewind_body(prepared_request)

# utils.py
def rewind_body(prepared_request):
    seek = getattr(prepared_request.body, "seek", None)
    if seek is None or not isinstance(prepared_request._body_position, int):
        raise UnrewindableBodyError("Unable to rewind request body for redirect.")
    try:
        seek(prepared_request._body_position)
    except OSError:
        raise UnrewindableBodyError("An error occurred when rewinding request body.")
```

In this sketch a generator has no `tell`, so its position stays `None` and nothing is raised. The second request would then carry an empty chunked body. The model in `solution.py` is stricter and raises an error for a generator.

**Follow-ups:**

1. **Which bytes to send:** Every request carries only the unread part. Going back to position 0 is wrong, because the caller may have read a header or a prefix first. In example 3, position 0 would send `hello world`. The request promised 6 bytes, and the caller never asked to send `hello`.
2. **Why not copy the stream:** Bytes in memory cost $O(B)$ for every upload, even though most uploads see no redirect. A deep copy of an open file or a socket does not work in general. One integer is enough here.
3. **Generator or socket:** Send it once with chunked encoding. If a 307 arrives, raise `UnrewindableBodyError` before the second request. A silent empty body is worse than an error, because with chunked encoding the server accepts it. The caller can pass a seekable stream or bytes.
4. **Two causes, one symptom:** Look at which request timed out, and compare its `Content-Length` with the bytes that it sent. In bug 2 the first request is wrong. In bug 1 the second request is a `POST` with an empty stream. In bug 4 the second request is a `GET` whose body is `None`, but the length header is still there.
5. **Retries:** Rewinding is necessary and not sufficient. After a connection error the server may have processed the first `POST` already. The client needs an idempotency key, and it must send the same key on every attempt. A 307 is different, because the first server answered and asked for the repeat.
6. **Two threads:** They share one cursor, so their reads mix and both bodies are wrong. Give each thread its own stream, or send bytes. A lock would have to cover the whole send.
7. **Broken debugger:** Set a limit of about two minutes. Then say so aloud and switch to `python -m pdb`, `breakpoint()` or `pytest --pdb`. One reported candidate spent about 15 minutes on a package conflict and later got negative feedback. Before the interview, start the debugger on a real project and check that a breakpoint stops.
8. **Tests without the service:** Start a small `http.server` on a local port that answers 307 and then echoes the body. For a faster unit test, mount a fake adapter on the session that reads the body and records it. Cover bytes, a full stream, a partly read stream, two redirects in a row and a body that cannot be rewound.

**Pitfalls:**

- Recording the cursor at redirect time is too late, because the first send has already moved it.
- A repair that forgets `copy` still fails, because each hop sends a copy.
- `super_len` moves the cursor to find the end, so it must put it back.
- A cursor past the end gives a negative length unless you clamp it to 0.
- After a 303 the start position has to go with the body. Otherwise the code tries to rewind `None`.
- A server may answer before it has read the whole body. Seeking to a recorded position handles that case, but seeking back by the content length does not.
- Do not raise the test timeout. The server is waiting for bytes that do not exist.

**How to say it in the interview:**

1. "I will run the suite first and list the failures. The string test passes and the stream test times out, so I suspect the stream handling."
2. "I will put a breakpoint where the request is sent. On the second send the stream is at its end, but `Content-Length` is still 4."
3. "So the cause is a shared cursor. The first send used the stream up, and nobody put it back."
4. "I will record the position at prepare time, keep it in `copy`, and seek to it before the second send. I will not use 0, because the caller may have read part of the stream."
5. "The second test is green. The partly read test still fails, and now it fails on the first request, so this is a separate bug in the length calculation."
6. "I will run the whole suite after each repair, name the root cause, and add a case for 308 and for a body that cannot be rewound."
