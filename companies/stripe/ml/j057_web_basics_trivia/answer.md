# j057: Answer bank

Everything here is our own answer, because the report names only topics. Say the one-breath answer first and then stop. Use the rest only when the interviewer asks for more. The JavaScript snippets in Concepts 1 to 4 were run in Node, and the outputs shown are from that run. The React snippet, the CSS and the HTTP examples were not run.

## The four answers in about four minutes

1. **Async race:** JavaScript runs one piece of code at a time, but the order in which async work finishes is not fixed. If I request A and then B, A can come back last and overwrite B. I fix it by cancelling the old request, and by checking that a response is still current before I use it.
2. **CSS classes:** A class is a reusable label on an element, and `.name` selects every element that has it. An element can have many classes. When normal rules of the same origin and layer conflict, higher specificity wins, and the later rule wins a tie.
3. **HTTP verbs:** GET reads, POST creates or triggers an action, PUT replaces, PATCH changes part of a resource and DELETE removes. GET is safe. GET, PUT and DELETE are idempotent, so a client can retry them. POST is not, so a payment POST needs an idempotency key.
4. **Motivation:** Give one reason about the work, one piece of evidence and one honest gap. See Concept 8.

**Answers to the practice examples:** The button text is green, because `.btn.primary` has two classes and beats both single-class rules. After the dropped connection, the client retries the POST with the same idempotency key, because it cannot know whether the first charge happened.

## Concept 1: The event loop

**One-breath answer:** JavaScript runs one task to completion, then drains all the microtasks, and then takes the next task. Promise callbacks and code after `await` are microtasks. Timers and user events are tasks.

**Example:**

```js
console.log("1 script start");
setTimeout(() => console.log("5 timeout"), 0);
Promise.resolve().then(() => console.log("4 microtask"));
(async () => {
  console.log("2 async body");
  await null;
  console.log("4b after await");
})();
console.log("3 script end");
```

It prints `1 script start`, `2 async body`, `3 script end`, `4 microtask`, `4b after await` and `5 timeout`. An async function runs synchronously until its first `await`, so line 2 comes before line 3.

**The math:** Let the current task take time $c$ and let the queued microtasks take $m_1, \dots, m_k$. A timer set at time 0 with delay $d$ cannot fire before

$$
t_{\text{fire}} \ge \max\Big(d,\; c + \sum_{i=1}^{k} m_i\Big)
$$

So a delay is a minimum wait, and it is not a promise of the exact time.

**Intuition:** One cook works through a list of orders. A microtask is a small step that must be finished before the cook takes the next order.

**Next follow-up: Can microtasks freeze the page?** Yes. If each microtask queues another one, the queue never empties, so the browser cannot handle a click or paint. A long synchronous loop has the same effect. I split long work into tasks or move it to a Web Worker.

## Concept 2: The async race condition

**One-breath answer:** A race condition means that the result depends on the timing of events that I do not control. In JavaScript it happens between tasks, usually across an `await`, because other code can run while mine is paused.

**Two common shapes:**

- **Stale response:** An older request finishes after a newer one and overwrites it.
- **Lost update:** Two functions read the same value, both wait, and both write back. One of the writes is lost.

```js
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let balance = 100;

async function add(amount) {
  const seen = balance;      // read
  await sleep(5);            // other code can run here
  balance = seen + amount;   // write a value based on an old read
}

await Promise.all([add(10), add(20)]);
console.log(balance);        // 120, and the correct value is 130
```

**The math:** Request A starts at $s_A$ with latency $L_A$, and request B starts later at $s_B = s_A + d$ with latency $L_B$. The stale write happens exactly when

$$
s_A + L_A > s_B + L_B \iff L_A - L_B > d
$$

As a simple model, let both latencies be independent and exponential with mean $\mu$. Then

$$
P(\text{stale}) = \tfrac{1}{2} e^{-d/\mu}
$$

With $d = 10$ ms and $\mu = 100$ ms this gives about 0.452, and a simulation of one million pairs also gave 0.452. The bug is common when a user clicks quickly. A gap of 500 ms gives about 0.003, so slow manual testing can miss it.

**Intuition:** I send two letters and the first one arrives last. If I always believe the latest arrival, I believe the older letter.

**Next follow-up: If JavaScript has one thread, why do I need any protection?** A single thread protects only the code between two pauses. No other code can interrupt a synchronous block. Every `await` is a point where the state may change, so I must check my assumptions again after it.

## Concept 3: Fixing the race

**One-breath answer:** I give each request an identity and let only the latest one update the state. With `fetch`, I create one `AbortController` per request, abort the old one when a new one starts, and check the signal before I write.

```js
function makeLoader(fetchImpl, render) {
  let current = null;
  return async function load(id) {
    current?.abort();                       // cancel the older request
    const controller = new AbortController();
    current = controller;
    render({ status: "loading", id });
    try {
      const response = await fetchImpl(`/api/resources/${id}`, {
        signal: controller.signal,
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (controller.signal.aborted) return;  // an old request changes nothing
      render({ status: "done", id, data });
    } catch (error) {
      if (controller.signal.aborted) return;  // an abort is not a user error
      render({ status: "error", id, message: error.message });
    }
  };
}
```

With latencies of 100 ms for A and 40 ms for B, the states are loading A, loading B and done B. The result is the same when the fake `fetch` ignores the signal, because the check before the write is enough for correctness.

**The math:** Give each request a sequence number $n$, and let $N$ be the latest number issued. A response may update the state only when

$$
n = N
$$

Because $N$ only grows, a request that has become old can never become current again.

**Intuition:** The check makes the screen correct. The abort saves work. I want both, and the check is the one I cannot drop.

**Choosing a fix:**

| Situation | Fix |
|---|---|
| Only the latest answer matters, such as search or tabs | Abort the old request and check the identity |
| Every write matters, such as a balance | Run the writes in order, or update atomically on the server |
| The same read is requested twice at once | Share one promise for both callers |
| A user double-clicks Pay | Disable the button and send an idempotency key |

**In React:** The controller is created inside the effect, and the cleanup function aborts it. React runs the cleanup when the dependency changes and when the component unmounts.

```jsx
useEffect(() => {
  const controller = new AbortController();
  loadResource(resourceId, controller.signal);   // it checks the signal before setState
  return () => controller.abort();
}, [resourceId]);
```

**Next follow-up: Does a debounce fix the race?** No. A debounce waits for a pause in typing, so it sends fewer requests and makes the race less likely. Two requests can still overlap when one is slow. I use it to reduce load, and I keep the identity check.

**Second follow-up: Does aborting a request undo it on the server?** No. The abort only stops the client from waiting. The server may already have done the work. This is fine for a read, and it is dangerous for a payment.

## Concept 4: Promises and error handling

**One-breath answer:** A promise stands for a value that arrives later. It starts as pending and settles once, as fulfilled or rejected. `await` pauses the function until the promise settles, and a rejection becomes an exception that I can catch.

**The combinators:**

| Call | Settles when | Use it for |
|---|---|---|
| `Promise.all` | All fulfill, or the first one rejects | Several results that are all required |
| `Promise.allSettled` | All settle | Partial results that are still useful |
| `Promise.race` | The first one settles either way | A timeout |
| `Promise.any` | The first one fulfills, or all reject | The fastest of several mirrors |

**The math:** For independent calls with latencies $L_1, \dots, L_n$, awaiting them one after another takes the sum, and running them together takes the maximum:

$$
T_{\text{serial}} = \sum_{i=1}^{n} L_i, \qquad T_{\text{parallel}} \approx \max_i L_i
$$

Three calls of 100, 200 and 300 ms take 600 ms in series and about 300 ms together.

**Intuition:** If I order three dishes at the same time, I wait for the slowest one. If I order each dish after finishing the last, I wait for all three.

**Next follow-up: Does `fetch` reject on a 404 or a 500?** No. It rejects on a network failure or an abort. An HTTP error still fulfills the promise, with `response.ok` set to false. I must check `response.ok` myself, and leaving it out is a common bug.

## Concept 5: CSS classes and selectors

**One-breath answer:** A class is a name in the HTML `class` attribute, and `.name` in CSS selects every element that has it. One element can have many classes, and one class can be on many elements. An `id` should be unique in the page.

**Read these selectors aloud:**

| Selector | Matches |
|---|---|
| `.btn.primary` | One element that has both classes |
| `.btn .primary` | A `primary` element anywhere inside a `btn` element |
| `.btn > .primary` | A `primary` element that is a direct child of a `btn` element |
| `.btn, .primary` | An element that has either class |
| `.btn:hover` | A `btn` element under the pointer |

**The math:** Let $E(c)$ be the set of elements with class $c$. Then `.a.b` selects an intersection and `.a, .b` selects a union:

$$
E(a) \cap E(b) \qquad \text{and} \qquad E(a) \cup E(b)
$$

**Intuition:** Classes are labels. A base label such as `btn` holds the shared look, and a second label such as `primary` holds the difference.

**In JavaScript and React:** `element.classList.add("open")`, `remove` and `toggle` change classes without touching the others. React uses the `className` prop, because `class` is a reserved word in JavaScript.

**Next follow-up: Does the order of names in the `class` attribute matter?** No. `class="btn primary"` and `class="primary btn"` give the same style. The order of the rules in the style sheet matters, and only when the specificity is tied.

## Concept 6: Specificity and the cascade

**One-breath answer:** The cascade picks one winner for each property. It compares origin and importance first, then inline styles, then cascade layers, then specificity and finally source order. Most daily conflicts are settled by the last two.

**The math:** Specificity is a triple $(a, b, c)$. Here $a$ counts ids, $b$ counts classes, attributes and pseudo-classes, and $c$ counts element names and pseudo-elements. Triples are compared from left to right:

$$
(a, b, c) > (a', b', c') \iff a > a' \;\lor\; (a = a' \land b > b') \;\lor\; (a = a' \land b = b' \land c > c')
$$

| Selector | Specificity |
|---|---|
| `nav ul li a` | $(0,0,4)$ |
| `.btn` | $(0,1,0)$ |
| `a:hover` | $(0,1,1)$ |
| `.btn.primary` | $(0,2,0)$ |
| `#pay .btn` | $(1,1,0)$ |

The triple is not a decimal number. Eleven element names give $(0,0,11)$, and that still loses to a single class.

**Intuition:** The comparison works like medals. One gold beats any number of silvers.

**Special cases:** `:where()` adds nothing. `:is()` and `:not()` take the specificity of their most specific argument. The universal selector `*` adds nothing.

**Next follow-up: A style is not applied. How do you debug it?** I inspect the element in the browser tools and look at the property. A crossed-out rule lost the cascade, so I compare its specificity and order with the winner. A missing rule means that the selector does not match or the file did not load. I fix the selector, and I avoid adding `!important`, because the next override then needs it too.

**Second follow-up: How do you keep classes from colliding in a large app?** I scope them. CSS Modules generate unique names per file, a naming convention such as BEM makes names long and flat, and utility classes avoid custom names. Cascade layers make the order between a library and my own styles explicit. Shadow DOM keeps the styles of an embedded widget mostly separate, although inherited properties and custom properties still reach it. A cross-origin iframe isolates a widget most strongly, because it separates the scripts as well as the styles.

## Concept 7: HTTP verbs, safety and idempotency

**One-breath answer:** The method tells the server and every proxy what kind of request this is. Safe means that the client asks for no state change. Idempotent means that sending the request several times has the same intended effect as sending it once.

| Method | Use | Safe | Idempotent |
|---|---|---|---|
| GET | Read a resource | Yes | Yes |
| HEAD | Read only the headers | Yes | Yes |
| OPTIONS | Ask what is allowed, as in a CORS preflight | Yes | Yes |
| POST | Create a resource or trigger an action | No | No |
| PUT | Replace the resource at a known address | No | Yes |
| PATCH | Change part of a resource | No | Not guaranteed |
| DELETE | Remove a resource | No | Yes |

**The math:** Treat a request as a function $f$ on the server state $s$:

$$
\text{safe: } f(s) = s, \qquad \text{idempotent: } f(f(s)) = f(s)
$$

Every safe method is idempotent, because $f(f(s)) = f(s) = s$. The reverse is false, and DELETE is the example. For PATCH, "set the status to paid" is idempotent and "add 10 to the balance" is not.

**Why it matters for a payment:** Suppose the server charges on every request, and each response is lost with probability $p$. A client that retries until it hears back makes this many charges on average:

$$
\mathbb{E}[\text{charges}] = \sum_{k=0}^{\infty} p^k = \frac{1}{1-p}
$$

The formula assumes that every request arrives and that only responses are lost. With $p = 0.01$, that is about 1.01 charges per payment, so roughly one extra charge per hundred payments. An idempotency key brings the number back to one.

**Intuition:** Pressing the button for floor 5 twice still takes me to floor 5, so it is idempotent. Pressing "one floor up" twice moves me two floors, so it is not.

**How an idempotency key works:**

1. The client creates a random key once per payment attempt and reuses it on every retry.
2. The server records the key atomically, for example with a unique constraint, before it charges.
3. A repeated key returns the saved response and makes no second charge.
4. The same key with different parameters is an error, because the client has a bug.
5. A repeated key while the first request is still running gets a conflict response, and the client retries later.
6. A saved failure is also replayed. When the user deliberately tries again after a decline, that is a new attempt and it needs a new key.

Stripe's public API is known for this pattern. It takes an `Idempotency-Key` header on POST requests, and it also uses POST for updates. This is from general knowledge, so check the current public documentation before the interview.

**Next follow-up: DELETE returns 204 the first time and 404 the second time. Is it still idempotent?** Yes. Idempotency is about the effect on the server, and the resource is gone in both cases. The response may differ.

**Second follow-up: PUT or PATCH for an update?** PUT sends the full new version, so a field that I leave out may be cleared. PATCH sends only the change, which suits large resources. When two clients may edit at once, I add a version check with `ETag` and `If-Match`, and the server answers 412 when my copy is old.

**Third follow-up: Why not use GET for an action such as cancelling?** Browsers, crawlers and link previews may send a GET without the user asking. A GET can also be answered from a cache, and its address often lands in logs and history. An action belongs in POST or DELETE, and sensitive data must stay out of the address.

## Concept 8: Motivation

**The structure:** Say one specific reason, one proof and one honest gap. Stop after about 45 seconds.

**The math:** This part has no formula. The time budget is about $15 + 20 + 10 = 45$ seconds for the reason, the proof and the gap.

**Intuition:** The interviewer checks whether you understand the job. The report describes this role as a mix of frontend work, customer support and project management, so an answer about code alone misses most of it.

**Facts to keep straight:**

*Check the last two sentences against your own memory before you use them. The resume supports the delivery and the audience, and the lesson is a suggested wording.*

## Rapid fire

1. **What is the difference between `==` and `===`?** `==` converts types before comparing, and `===` does not. I use `===`.
2. **How do `let`, `const` and `var` differ?** `let` and `const` are block scoped. `var` is function scoped. `const` stops reassignment, but the object it names can still change.
3. **What is a closure?** It is a function together with the variables from the scope where it was created.
4. **What is a stale closure in React?** A callback keeps the state value from the render that created it. A correct dependency list or a functional update such as `setCount(c => c + 1)` fixes it.
5. **Does `forEach` wait for an async callback?** No. It ignores the returned promises. I use `for...of` with `await`, or `Promise.all` with `map`.
6. **What happens to other requests when `Promise.all` rejects?** They keep running, and only their results are ignored. I abort them if I want them to stop.
7. **Why does an effect run twice in development?** React Strict Mode mounts, cleans up and mounts again to expose missing cleanup. It does not do this in production.
8. **What is the difference between debounce and throttle?** Debounce waits for a quiet period. Throttle runs at most once per interval.
9. **What does `box-sizing: border-box` do?** The declared width then includes the padding and the border.
10. **How do `display: none` and `visibility: hidden` differ?** The first removes the element from the layout. The second hides it and keeps its space.
11. **When do you use flexbox and when grid?** Flexbox lays out one dimension, and grid lays out rows and columns together.
12. **Are all CSS properties inherited?** No. Text properties such as `color` and `font-family` inherit. Box properties such as `margin` and `border` do not.
13. **What beats an inline style?** An `!important` rule in the style sheet beats a normal inline style.
14. **What is the difference between 401 and 403?** 401 means that the request lacks valid credentials. 403 means that the server understood the request and refuses it.
15. **When do you return 201, 202 and 204?** 201 means created, 202 means accepted for later work, and 204 means success with no body.
16. **What does 409 mean?** The request conflicts with the current state, such as a duplicate or an edit clash.
17. **What does 429 mean, and what should the client do?** The client sent too many requests. It should wait, using `Retry-After` when it is present, and then retry with exponential backoff and jitter.
18. **Which errors do you retry?** I retry network errors, 429 and most 5xx errors, and only when the request is idempotent or has a key. I do not retry other 4xx errors unchanged.
19. **What is a CORS preflight?** The browser sends OPTIONS first to ask whether a cross-origin request is allowed. Methods such as PUT and DELETE, and custom headers, trigger it.
20. **Does CORS protect the server from attackers?** No. Browsers enforce it, and other clients ignore it. The server still needs authentication and authorization.
21. **Can a GET request have a body?** The body has no defined meaning, and some servers reject it. I use query parameters, or a POST for a complex search.
22. **Is a POST response cacheable?** Only with explicit freshness information, and in practice caches rarely store it. GET is the normal cacheable method.
23. **What does `no-cache` mean?** A cache may store the response but must check with the server before reusing it. `no-store` forbids storing it.
24. **How do you handle a webhook that arrives twice?** I store the event id under a unique constraint and skip an id that I have already processed.

## Common mistakes

- Saying that JavaScript has no race conditions because it has one thread.
- Letting an old request turn off the loading flag of the current one.
- Treating specificity as a decimal number.
- Saying that idempotent means that the response is always the same.
- Creating a new idempotency key for each retry, which removes the protection.
