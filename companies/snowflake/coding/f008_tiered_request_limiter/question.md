# f008: Tiered rate limiter with runtime-adjustable limits

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, MLE (the onsite variant names AI Engineer) | **Level:** untagged | **Round:** phone screen and onsite coding, 60 minutes, AI tools allowed | **Reported:** Sep and Oct 2026 (last asked 23 Oct 2026) | **Mentions:** 3 | **Difficulty:** medium

**Source:** a reported Snowflake interview (Oct 2026). The full question page was available. It gives rules in prose, and it fixes no method names, no sizes and no worked example.

## Problem

Build a service that runs in one process, keeps its state in memory and limits how often each client may call.

These rules come from the source:

- Every request carries a client identifier. The service finds the client's tier, such as free, pro or enterprise, and applies the limit of that tier.
- An operator can change the limits of a tier while the service runs. The very next request must follow the new values, and nothing restarts.
- A client that has no tier, or whose tier has broken settings, is handled by one global default policy. Denying by default and allowing by default are both fine, but you must pick one and say which.
- A request over the limit is rejected.

The source leaves the limiting rule and the interface to you. This bank fixes both, so that the tests can run:

- **Limits of a tier:** A tier has a `capacity` and a `refill_rate`. A client starts with `capacity` permits. An accepted request spends one permit. Permits come back continuously at `refill_rate` per second, and a client never holds more than `capacity`.
- `Limits(capacity, refill_rate)` is a small value that holds the two numbers.
- `TieredRateLimiter(clock=time.monotonic, fallback=Fallback.DENY)` is the service. `clock` is a function with no arguments that returns the time in seconds.
- `set_tier(tier, settings) -> bool` adds or replaces a tier at run time. `settings` is a mapping with the keys `"capacity"` and `"refill_rate"`. It returns `True` when the settings are usable. Broken settings do not raise an error. They make it return `False`, and the clients of that tier use the default policy until a good update arrives.
- `set_client(client_id, tier) -> None` puts a client in a tier, or moves it to another one.
- `allow(client_id) -> bool` decides one request that arrives now.

The default policy `fallback` is `Fallback.DENY`, `Fallback.ALLOW`, or a `Limits` value. A `Limits` value means one allowance that all clients without usable settings share.

## Examples

The source gives one piece of sample data, which is an update of the free tier from a capacity of 5 to a capacity of 10. The first example uses it, and the timeline around it is mine.

```text
set_tier("free", {"capacity": 5, "refill_rate": 1}) -> true
set_client("ann", "free")
t=0   allow("ann") six times   -> true true true true true false
t=0   set_tier("free", {"capacity": 10, "refill_rate": 1}) -> true
t=0   allow("ann")             -> false     a higher ceiling adds no permits
t=2   allow("ann") three times -> true true false
t=60  allow("ann") 11 times    -> ten times true, then false
```

The other examples are mine:

```text
fallback DENY
allow("stranger")                          -> false     no tier
set_client("bob", "gold")
allow("bob")                               -> false     the tier does not exist yet
set_tier("gold", {"capacity": "many"})     -> false     broken settings
allow("bob")                               -> false
set_tier("gold", {"capacity": 1, "refill_rate": 0.5}) -> true
allow("bob") twice                         -> true false
one second later, allow("bob")             -> false     half a permit
two seconds later, allow("bob")            -> true      exactly one permit

fallback Limits(2, 0)
allow("x"), allow("y"), allow("z")         -> true true false     one shared allowance
```

## Constraints

The source gives no sizes. These limits are mine:

- `capacity` is an integer from 0 to $10^{15}$.
- `refill_rate` is a finite `int` or `float` from 0 to $10^{15}$.
- Client ids and tier names are nonempty strings.
- `allow` should not get slower as the number of clients or past requests grows. `set_tier` is rare and may take longer.
- Many threads may call the service at once.

## Variants

1. **Phone screen:** The round is 60 minutes in CoderPad with Python, and AI help is allowed. The recruiter said that the grading looks at how you collect requirements, test and debug. Working code alone does not pass. This is the base problem.
2. **AI Augmented Coding onsite (AI Engineer):** You design and implement a rate limiter, and AI may write the code. You must explain the algorithm, the alternatives and the trade-offs. Then you show how you prompted the AI, reviewed its output and tested it. The source does not confirm that the tier and run-time rules apply here, so ask.
3. **Backend onsite:** The same design-first rate limiter appeared in the AI-enabled coding round of a backend SWE onsite.
4. **Per-key sliding window:** Only a title is known for this one, and the rules here are the standard form. `SlidingWindowLimiter(limit, window)` has the method `allow(key, timestamp) -> bool`. Each key may have at most `limit` accepted requests in the last `window` seconds. A second bare title, a runtime-configurable limiter with several tiers, looks like the base problem.

## Follow-ups

The source lists these four in the order asked:

1. Why did you pick this algorithm? Compare the main rate-limiting algorithms and their trade-offs. The preparation notes name five of them: token bucket, leaky bucket, fixed window, and the sliding window in its log form and its counter form.
2. Add tests that show that the limiter really works.
3. In a test, the calls run so close together on the real clock that nothing refills between them. How do you test the refill?
4. The service is one instance with all its state in memory. How would you turn it into a distributed cluster of limiters? Cover where the state lives, atomic updates, clock skew, and what happens when a shared part is slow or down.

One candidate finished the code and the tests, had no time left for follow-up 4, and was rejected. Leave time for it.

## Assumptions

The source leaves these points open, and every choice here is mine.

- **Default policy:** The service denies by default. The constructor can change that.
- **Shared fallback:** A `Limits` fallback is one allowance for all fallback clients together, and it starts full when the service is built. A caller cannot gain permits by inventing new ids.
- **Raised capacity:** It adds no permits. The client earns up to the new ceiling over time.
- **Lowered capacity:** A client that holds more than the new ceiling is cut to it at once, and a later raise does not give the permits back.
- **Changed refill rate:** Time before the change earns at the old rate, and time after it earns at the new rate. This holds even when the client sent nothing around the change.
- **Moved client:** A client keeps its permits when it changes tier, cut to the new ceiling if needed. A move never refills it.
- **Time in the fallback:** A client's own permits neither grow nor shrink while the default policy handles it.
- **First request:** A client's own allowance starts full at the first request that a usable tier handles.
- **Edge:** Exactly one whole permit is enough. A rejected request spends nothing.
- **Broken settings:** Settings are broken when they are not a mapping, when a key is missing, or when a value has the wrong type (booleans included), is negative, is not finite or is too large. Extra keys are ignored. The service copies the values, so a later edit of the caller's mapping has no effect.
- **Zero values:** A capacity of 0 is valid and rejects every request. A refill rate of 0 is valid and gives a one-time allowance.
- **Bad arguments:** An id or a tier name that is empty or not a string raises `ValueError`. So does a fallback that is not one of the three allowed forms. An invalid call changes nothing.
- **Clock:** When the clock goes back, no permits are earned and none are lost.
- **Number type:** Results are exact when times and rates are integers or short binary fractions. Other floats follow normal float rounding.
- **Sliding window edge:** At time $t$ the accepted requests in $(t - window, t]$ count, so a request at time $s$ stops counting at exactly $s + window$. Rejected requests do not count.
- **Sliding window input:** Timestamps are integers of at least 0 that never decrease across all keys. An earlier one raises `ValueError`. So does a negative limit, a window below 1 or an empty key. A limit, window or timestamp that is not an integer (booleans included) and a key that is not a string also raise `ValueError`. A limit of 0 rejects everything. This class serves one thread.
