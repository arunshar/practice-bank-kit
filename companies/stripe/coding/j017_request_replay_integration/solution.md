# j017: Request replay integration, solution

The source gives only a short summary. This answer solves the practice version in question.md, so expect a different log format in a real round.

**Clarifying questions:**

- What does one log entry hold? Does it include the recorded response, or only the request?
- Is an id marked in some way, or do I have to find it by comparing the old response with the new one?
- What counts as a failure: any status outside 2xx, or a status that differs from the recorded one?
- Do ids come only from the first response, or can any response supply one?
- Where can an id appear: path, query string, body, headers?
- After a failure, should I stop, continue, or skip only the requests that depend on it?
- Is this a test server, and is it safe to create objects on it?

**Brute force:** Keep a list of (old id, new id) pairs. For each request, turn it into text and call `str.replace` once for every pair. With $K$ ids and $L$ total characters of requests, this takes $O(K \cdot L)$ time. It is also wrong in two ways. It changes `cus_1` inside `cus_10`. It can also replace a value twice, because a new id may equal another recorded id that comes later in the list.

**Optimal approach:** The recorded response and the live response have the same shape. The old id and the new id therefore sit at the same place in the two bodies. That gives the mapping without any guess about what an id looks like.

1. Send the request, after its known ids are replaced.
2. Compare the live status with the recorded status.
3. If they are equal, walk the two bodies side by side. At each `id` field, store old id to new id in a dictionary.
4. If the step failed or was blocked, put the ids it should have supplied into a set of lost ids.
5. For the next request, split each string into words and look up each word once. If a word is in the lost set, do not send the request.

The split into words fixes both brute force errors. A word is a maximal run of id characters, so `cus_10` is one word and it does not match `cus_1`. Each word of the original text is looked up once, so a new id is never replaced again.

`replay(log, send, learn_from=1)` is Part 2, and the default is Part 3. Part 1 is a separate short loop, because it must send the requests untouched. Part 4 is `http_transport`, which uses `urllib`. That library raises an exception on a 4xx or 5xx status, so the code catches it and returns a normal response. It also follows redirects by default, so the code turns that off. Otherwise a recorded 302 would be compared with the status of a different page.

**Why it is optimal:** Let $S$ be the total size of all request text and all response bodies. In the worst case, a replay must look at every character of the requests, because an unread character could be part of an id. It must also read the response fields, because an unread field could hold a needed id. That gives a lower bound of $\Omega(S)$ in the worst case. For a fixed list of id fields, the approach takes expected $O(S + W)$ time, where $W$ is the total size of the rewritten requests. A long new id that replaces a short one many times can make $W$ much larger than $S$. The number of calls is one per request that is not blocked, and the task asks for each of those to be sent.

**Complexity:** Let $F$ be the number of names in `id_fields`, which is 1 by default. For a fixed $F$, the expected processing time is $O(S + W)$, because dictionary and set lookups take expected constant time per word plus the time to hash it. Each key of a recorded response object is also searched for in `id_fields`, which takes up to $F$ comparisons when `id_fields` is a list or a tuple. The space is $O(K)$ words for the map and the lost set, plus the returned steps, which hold the rewritten requests and live responses in $O(S + W)$. The network time comes on top of the processing time. For $n$ requests that run one after another, the network time is the sum of $n$ round trips. It is usually far larger than the processing time.

**Variants:**

- **Placeholders:** The marked format needs no recorded response. Check every name before the first call, so that a typo in step 9 does not leave eight objects behind on the server. Then fill in each placeholder from the stored body of the named step. Two details matter. A body value that is only a placeholder must keep its type, so that the number 17 does not become the text "17". A value that goes into a path must be percent-encoded, or an id with a slash changes the route.
- **Ids from the first response only:** This is the wording of the source. It is enough when every later request depends on one created object. The example shows where it stops working: the refund needs the charge id, which comes from the second response.

**Follow-ups:**

1. **Retry after a timeout:** A timeout does not tell me whether the server did the work. A GET can be sent again. A POST that creates a charge could charge twice. I would send an idempotency key with each POST and use the same key on each retry, provided the API supports it. The key should be new for each replay run, because a key copied from the log could return an old stored answer. I would limit the number of retries, wait longer each time with some random delay, and respect a `Retry-After` header.
2. **Integer ids:** The current code ignores them, because replacing every 17 would also change an amount of 17. The field name must decide in that case. I would replace an integer in a body only under known reference fields such as `customer_id`, and in a path only at a known position such as the segment after `/customers/`. The map key should include the object type, because customer 17 and order 17 are different objects. String ids that look like plain numbers have the same risk in the current code.
3. **Speed:** 100,000 calls of 100 ms take about 10,000 seconds in sequence, which is close to 2.8 hours. I would build a dependency graph. Request B depends on request A when B uses an id that A supplied. Calls without a path between them could run at the same time, with a limit on open calls. Ids do not show every dependency. For example, a list call depends on all earlier creates. I would therefore keep the order within one customer and run different customers in parallel. The longest dependency chain still limits the total time.
4. **Wrong body with the right status:** I would rewrite the recorded response with the id map and compare it with the live body. Fields that change on each run, such as timestamps and request ids, go on an ignore list. The report should give the path of each differing field.
5. **Production log:** I would confirm that the target is a test environment and that the credentials are test keys. I would remove card data, personal data and authorization headers from the log. I would also check for calls with outside effects, such as emails and webhooks. A dry run that prints the rewritten requests is a cheap first step.
6. **Delayed reads:** I would retry only a GET that returns 404 for an id that this run created, with a short limit such as five tries. A 404 for any other id is a real failure. I would also report how many retries were needed, because the delay itself is useful information.

**Pitfalls:**

- Plain `str.replace` changes `cus_1` inside `cus_10`.
- Replacing one pair after another can swap an id twice. The test with ids `a` and `b` that trade places catches this.
- The body of a failed call can also hold an `id`, such as a request id. It must not enter the map.
- Sending requests with an old id after a failure creates noise. The reader then sees three failures and cannot tell which one is the cause.
- Lists match by position. If the live server returns a list in another order, an id that was first seen in that list is matched wrongly. Ids from create calls are safe, because the first value stays. A stable field such as an email would be a better match key.
- When a failing call is the first one to show an id that also exists outside the log, the code marks that id as lost and blocks later requests that use it. This choice avoids false calls, but it can block a request that would have worked.
- `urllib` raises `HTTPError` on 4xx and 5xx, and that error still holds the status and the body. Code that treats it as a crash loses the message that explains the failure.
- Part 1 creates real objects on the server. Use a fresh server, or clean up, before Part 2.
- The real Stripe API takes form-encoded request bodies. The JSON bodies here are a choice of the practice version.

**Source check:** The source has no worked example, so there was nothing to check the code against. All expected outputs come from the rules in Assumptions.

**How to say it in the interview:**

1. "First I will print the log and send the first two requests by hand, so that I know the format before I write any logic."
2. "I will put the network behind one `send` function. Then I can test the replay logic with a fake server."
3. "Part 1 sends everything unchanged. I expect the first create to work and everything that uses its id to fail, which shows that old ids are the cause."
4. "The old and new responses have the same shape, so I walk them together and map each old id to the new one."
5. "I replace whole words with one lookup each, so `cus_1` does not touch `cus_10`, and nothing is replaced twice."
6. "If a create call fails, I skip the requests that need its id and mark them as blocked. The report then points to the real cause. Next I would add retries with idempotency keys."
