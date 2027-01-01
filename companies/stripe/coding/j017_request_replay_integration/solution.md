# j017: Request replay integration, solution

**Clarifying questions:**

- What does one request in the file hold, and is there an expected status beside it?
- Which statuses count as success? The page says 200 OK.
- Is the created id always in the top-level field `id` of the first response?
- Where can the old id appear: the URL path, the body, the query string, the headers?
- Do later requests depend only on the first response, or also on each other?
- Is this a test server, and is it safe to create objects on it?
- May I add tests in the same file?

**Brute force:** Turn the whole file into text and call `text.replace("cus_123", new_id)`. This takes linear time, and it may even pass the given data. It is wrong in two ways. It changes `cus_123` inside `cus_1234`, and it changes the id inside free text such as a note.

**Optimal approach:** Do the three parts in order, and keep each step small.

*Part 1, find the cause:* Load the file, send the requests as they are, and compare what comes back with the 200 that you want.

```python
for number, request in enumerate(load_requests("requests.json"), start=1):
    status = send(request).status
    print(number, request.method, request.path, "expected 200, got", status)
```

The first failure is request 3. Read the error body, then compare the id in its URL with the id in the first response. They differ. The id in the file was true for an older run and was copied in as a fixed value. This run created a customer with a new id, so the old one does not exist. Requests 4 and 5 hold the same old id, and `requests_that_hold` confirms that they are exactly the failing ones. Request 2 uses no customer id, so it works.

*Part 2, take the new id:* Check the status of the first response, parse its body as JSON and read the field `id`. Stop with a clear message when the field is missing. An error body can also hold an `id`, such as a request id, so the status check must come first.

*Part 3, put it into the later requests:* The key insight is to work on parsed parts and not on raw text.

1. In the URL, split the path at `/` and replace a segment only when it equals the old id.
2. In the body, walk through objects and lists and replace a string value only when it equals the old id.
3. Build a new request from both results and send it.

The request with both places shows why one of the two is not enough. With only the URL changed, request 5 still names an unknown customer in its body and returns 404.

The source suggests helpers that change the body in place. That works too, and it is shorter to write:

```python
def replace_in_place(node, old, new):
    items = node.items() if isinstance(node, dict) else enumerate(node)
    for key, value in list(items):
        if value == old:
            node[key] = new
        elif isinstance(value, (dict, list)):
            replace_in_place(value, old, new)
```

It changes the loaded requests. A second run in the same process then finds no old id, so copy the requests first with `copy.deepcopy`. `solution.py` returns a changed copy and leaves the input alone. It also uses a loop with a stack, so a deeply nested body does not hit the recursion limit.

**Why it is optimal:** Let $S$ be the total size of the request file plus the first response. In the worst case, every character of the later requests must be read, because an unread part could hold the old id. So the processing needs $\Omega(S)$ time. The approach visits each part once. The number of calls is one per request, and the task asks for each of them.

**Complexity:** Let $W$ be the total size of the requests that go out. The processing takes $O(S + W)$ time and space. $W$ can be larger than $S$ when a long new id replaces a short one many times. The network time comes on top. For $n$ requests in sequence it is the sum of $n$ round trips, and it is usually far larger than the processing time.

**Variants:** These go beyond the reported round. Do not build them unless the interviewer asks.

1. **Learn ids from every response:** The recorded response and the live response have the same shape. The old id and the new id therefore sit at the same place in the two bodies. Walk both bodies side by side, and store old id to new id in a dictionary at each `id` field. This needs no guess about what an id looks like. For the next request, split each string into words of id characters and look up each word once. `cus_10` is one word, so it does not match `cus_1`. Each word of the original text is looked up once, so a new id that equals another recorded id is never replaced again. For a fixed list of id fields, the processing takes expected $O(S + W)$ time, where $S$ now includes all recorded and live bodies. Each key of a recorded object is also searched for in `id_fields`, which takes up to one comparison per listed name.
2. **Blocked requests:** When a step fails or is blocked, the ids that it should have supplied go into a set of lost ids. A request that contains a lost id is not sent. The report then shows one cause and its effects, and not three equal failures.
3. **Real HTTP:** `http_transport` uses `urllib`. That library raises an exception on a 4xx or 5xx status, so the code catches it and returns a normal response. It also follows redirects by default, so the code turns that off. Otherwise a recorded 302 would be compared with the status of a different page.
4. **Placeholders:** The marked format needs no recorded response. Check every name before the first call, so that a typing mistake in step 9 does not leave eight objects behind on the server. Then fill in each placeholder from the stored body of the named step. A body value that is only a placeholder must keep its type, so that the number 17 does not become the text "17". A value that goes into a path must be percent-encoded, or an id with a slash changes the route.

**Follow-ups:**

1. **Tests during the round:** I would add four, in this order, and run each one at once. The first sends the five requests to a fake server and expects five times 200. The second checks that `cus_123` inside `cus_1234` stays. The third checks an id that is nested two levels deep in the body. The fourth gives the first response an error status and expects a clear message. I would say why each one exists.
2. **Retry after a timeout:** A timeout does not tell me whether the server did the work. A GET can be sent again. A POST that creates a charge could charge twice. I would send an idempotency key with each POST and use the same key on each retry, provided the API supports it. The key should be new for each replay run, because a key from an older run could return an old stored answer. I would limit the number of retries, wait longer each time with some random delay, and respect a `Retry-After` header.
3. **Integer ids:** The code replaces string values only, because replacing every 17 would also change an amount of 17. The field name must decide in that case. I would replace an integer in a body only under known reference fields such as `customer_id`, and in a path only at a known position such as the segment after `/customers/`. Customer 17 and order 17 are different objects, so the mapping must also know the object type.
4. **An id from a later response:** One variable is then not enough. I would keep a dictionary from old id to new id and add to it after each response. The lookup in the URL and the body stays the same. Variant 1 shows how to fill the dictionary without knowing the old ids.
5. **Speed:** 100,000 calls of 100 ms take about 10,000 seconds in sequence, which is close to 2.8 hours. I would build a dependency graph. Request B depends on request A when B uses an id that A supplied. Calls without a path between them could run at the same time, with a limit on open calls. Ids do not show every dependency. For example, a list call depends on all earlier creates. I would therefore keep the order within one customer and run different customers in parallel. The longest dependency chain still limits the total time.
6. **Wrong body with the right status:** I would store an expected body for each request, put the new id into it and compare it with the live body. Fields that change on each run, such as timestamps and request ids, go on an ignore list. The report should give the path of each differing field.
7. **Requests from production:** I would confirm that the target is a test environment and that the credentials are test keys. I would remove card data, personal data and authorization headers. I would also check for calls with outside effects, such as emails and webhooks. A dry run that prints the rewritten requests is a cheap first step.
8. **Delayed reads:** I would retry only a GET that returns 404 for an id that this run created, with a short limit such as five tries. A 404 for any other id is a real failure. I would also report how many retries were needed, because the delay itself is useful information.

**Pitfalls:**

- Building the variants in a round that asks for a warm-up. Finish the three parts first, with a test for each.
- Plain `str.replace` changes `cus_123` inside `cus_1234`.
- Changing only the URL, or only the body. One of the requests needs both.
- Changing the loaded requests in place and then running the script again.
- Reading the id from a failed response. The body of an error can hold an `id` of its own.
- Writing the new id into the code. That fixes this run and breaks the next one in the same way.
- Forgetting that the response body may be text. `json.loads` must come before the lookup.
- Every run creates real objects on the server. Use a test server, or clean up afterwards.
- The real Stripe API takes form-encoded request bodies. The JSON bodies here follow the page's wording about a JSON body.
- In Variant 1, lists match by position. If the live server returns a list in another order, an id that was first seen in that list is matched wrongly. Ids from create calls are safe, because the first value stays.

**Source check:** The source has no worked example, so there was nothing to check the code against. All expected outputs come from my data and from the rules in Assumptions.

**Practice before the round:** The source advises ready-made helpers for four jobs: read a JSON file, turn a reply body into a dictionary, change a URL path and change a JSON body. Write each one from memory. Then write a script of about ten lines that sends a list of `(method, url, body)` entries to a test API and prints the status codes.

**How to say it in the interview:**

1. "First I load the file and send the five requests as they are. I print what comes back, so I can see where it first goes wrong."
2. "Request 3 is the first failure. Its URL holds `cus_123`, but this run created `cus_900`. The id in the file is an old fixed value."
3. "Requests 4 and 5 hold the same old id, so all three failures have one cause."
4. "I take the id from the first response after I check its status. I will write a test for that now."
5. "I replace whole path segments and whole JSON values, so a longer id or a note that mentions the id stays as it is."
6. "All five requests return 200 now. I kept it small. If later requests also supplied ids, I would keep a dictionary from old to new ids."
