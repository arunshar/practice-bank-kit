# r008: REST service for a question and answer site

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** not reported. **Round:** Web API round, 75 minutes. **Reported month:** not stated, with no report between May and October 2026. **Mentions:** 4 (medium frequency).

**Source:** Reported Rippling interviews. Only a two-sentence summary was available. It names a runnable REST service in your own framework, a question product in the style of Stack Overflow or Quora, create, query and voting operations, and a closing talk on backend topics. A trend guide adds that a round with AI-driven changes to an existing codebase (r006) took its place. Every endpoint, field, limit and example below is my own standard completion of that summary.

## Problem

Build a REST service that runs, for a site where people ask questions, answer them and vote. You may choose the framework. This bank uses the Python standard library so that the tests need no install.

The service speaks JSON. The header `X-User-Id` names the caller, and every write needs it.

| Request | Body | Success |
|---|---|---|
| `POST /questions` | `title`, `body`, optional `tags` | 201, the question, and a `Location` header |
| `GET /questions?sort=&limit=` | none | 200, `{"items": [...], "next_cursor": ...}` |
| `GET /questions/{id}` | none | 200, the question |
| `POST /questions/{id}/answers` | `body` | 201, the answer, and a `Location` header |
| `GET /questions/{id}/answers` | none | 200, `{"items": [...]}` |
| `PUT /questions/{id}/vote` | `value` | 200, `{"score": ..., "my_vote": ...}` |
| `PUT /answers/{id}/vote` | `value` | 200, `{"score": ..., "my_vote": ...}` |

- **Question object:** It has `id`, `author`, `title`, `body`, `tags`, `score`, `answer_count` and `accepted_answer_id`.
- **Answer object:** It has `id`, `question_id`, `author`, `body`, `score` and `accepted`.
- **Vote:** The value is 1 (up), -1 (down) or 0 (no vote). A user holds at most one vote on a post, and a new request replaces the old vote. The score is the sum of the current votes.
- **Question order:** `sort=newest` is the default. `sort=score` puts the highest score first, and the newer question wins a tie.
- **Answer order:** The highest score comes first, and the older answer wins a tie.
- **Errors:** Every error has the body `{"error": {"code": ..., "message": ...}}` and a fitting status code.

Write it in two layers:

- `QAService()` starts empty. Its method `handle(method, target, body=None, user=None, idempotency_key=None)` returns a `Response(status, body, headers)`. The body argument is the decoded JSON value, and `close()` releases the storage.
- `make_wsgi_app(service)` returns a WSGI application (the standard Python web server interface) that serves it over HTTP.

## Examples

All four examples are mine, because the source shows none. The id numbers only illustrate.

**Example 1:** Create a question and read it back.

```text
POST /questions   X-User-Id: ann
{"title": "How do I reverse a list?", "body": "In Python.", "tags": ["Python", "list"]}
201   Location: /questions/1
{"id": 1, "author": "ann", "title": "How do I reverse a list?", "body": "In Python.",
 "tags": ["list", "python"], "score": 0, "answer_count": 0, "accepted_answer_id": null}
```

**Example 2:** Ann owns the question. These votes arrive in order.

```text
bob  1  -> {"score": 1,  "my_vote": 1}
bob  1  -> {"score": 1,  "my_vote": 1}
bob -1  -> {"score": -1, "my_vote": -1}
cat  1  -> {"score": 0,  "my_vote": 1}
bob  0  -> {"score": 1,  "my_vote": 0}
bob  0  -> {"score": 1,  "my_vote": 0}
```

**Example 3:** A question gets answers x, y and z in that order. Cat votes z up and x down. The answers come back as z, y, x.

**Example 4:** Questions a, b and c are created in that order, and a has one upvote. `GET /questions?sort=score&limit=2` returns a and c with a cursor. The same request with that cursor returns b, and its `next_cursor` is null.

## Constraints

The source gives no limits. These are my choices, and the module exposes them as constants.

- A title has 1 to 200 characters, and a post body has 1 to 10,000 characters.
- A question has at most 5 tags of at most 30 characters each.
- A page holds 1 to 100 questions, and the default is 20.
- A user id has 1 to 64 characters, and an idempotency key has 1 to 200 characters.
- An HTTP request body has at most 200,000 bytes.
- Requests can arrive on several threads at once.

## Variants

The source reports no variants. These four are common extensions that I added.

1. **Paging:** `GET /questions?cursor=...` continues after the page that returned the cursor, for both sort orders. A question created between two requests must not shift the next page.
2. **Tag filter:** `GET /questions?tag=sql` returns only the questions with that tag, and it combines with sorting and paging.
3. **Accepted answer:** `PUT /questions/{id}/accepted-answer` with `{"answer_id": 7}` or `{"answer_id": null}` returns the question. Only the asker may call it. An accepted answer is listed first, whatever its score is.
4. **Safe retries:** A client may send an `Idempotency-Key` header with a POST. A retry with the same key must not create a second post.

## Follow-ups

The source names only the themes: databases, security, networking and scaling. The concrete questions are mine.

1. **Database:** Show the schema and the indexes. Why is the score stored, when it can be computed from the votes?
2. **Database:** Two requests from one user vote on the same post at the same time. What can go wrong?
3. **Security:** How would you replace the trusted user header, and which attacks matter here?
4. **Networking:** Why is a vote a PUT and a new question a POST? What happens when the client times out?
5. **Networking:** What happens between typing the address and seeing the question list?
6. **Scaling:** Reads grow to 100 times the writes. What do you change first?
7. **Scaling:** One question goes viral and receives thousands of votes per second. What breaks?
8. **Search:** How would you add search over titles and bodies?

## Assumptions

- **Answers:** The summary says "question system" and does not list answers separately. I include them, because the named products have them.
- **Ids:** An id is a positive integer, and a later post of the same kind has a larger id. The path form has no sign and no leading zero. Any other form, and any unknown id, returns 404.
- **User identity:** The header is trusted, and no user table exists. A write with a missing, blank or overlong user id returns 401. Reads are open.
- **Order of checks:** The service checks the path (404), then the method (405 with an `Allow` header), then the user (401), then the body (400), then the post (404), then permission (403). The accepted-answer request has one more check at the end. It returns 400 when a non-null `answer_id` names no answer to this question.
- **Own posts:** A vote on your own post returns 403, and this includes the value 0.
- **Vote values:** Only the integers -1, 0 and 1 are valid. The values `true`, `1.0` and `"1"` return 400.
- **Text:** A blank title or body returns 400. The title is trimmed before its length is checked, and the body is stored as sent. Text that has no UTF-8 form returns 400.
- **Tags:** Tags are trimmed, put in lower case, deduplicated and returned in sorted order. No alphabet is assumed, so `c++` is a valid tag.
- **Query string:** A bad `sort`, `limit`, `tag` or `cursor` returns 400, and so does a repeated parameter. Unknown parameters and unknown body fields are ignored.
- **Cursor:** The client treats it as opaque. A cursor from the other sort order returns 400. The last page has a null cursor, also when it is exactly full.
- **Changing scores:** A question whose score changes between two page requests may be repeated or missed under `sort=score`.
- **Answer list:** It is not paged in this version.
- **Accepted answer:** The caller may accept their own answer. An `answer_id` that is missing, malformed or from another question returns 400.
- **Retry keys:** A key belongs to one user. The same key with the same request returns the first response unchanged. The same key with a different request returns 409. A failed request does not use up its key. An empty or overlong key returns 400.
- **No edits:** Editing, deleting, comments and timestamps are out of scope.
