# o061: URL shortener

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round untagged | reported month not shown | mentions 1 | frequency low | difficulty untagged | tags hashing, caching, scaling, database

**Source:** a reported OpenAI interview (month not shown).

**What is confirmed:** The listing holds only a short summary, and it shows 0 related discussions. It confirms the task and five areas: making the key, serving the redirect, storing links, caching and scale. The rest of this page follows the standard form of the problem and was written for practice.

## Problem

Design a service that accepts a long web address and gives back a short alias for it. When a client opens the short link, the service redirects the client to the original page.

**Confirmed by the listing:** Your design should cover these areas:

- how a key is made, by generation or by hashing
- the path that a redirect request takes
- how links are stored
- what is cached
- how the service scales

**Added for practice:** The service should also do the following:

- It gives each valid code exactly one destination.
- It responds clearly when a code is unknown, a link has expired or a submitted URL is invalid.
- It keeps working when one link becomes very popular or when a component fails.

Explain the API, the data model, code length, collisions, consistency, expiry and abuse as part of the design.

## Examples

The source shows no examples. The case below was made up for practice.

```text
Create:   https://example.com/catalog/items/81723?color=blue
Returns:  https://short.example/aZ3kP9x

Open:     https://short.example/aZ3kP9x
Result:   the browser lands on https://example.com/catalog/items/81723?color=blue

Open:     https://short.example/0000000   (never created)
Result:   an error page, with no redirect
```

## Constraints

- The listing gives no traffic, storage, latency or availability figures. State your own before you estimate capacity.
- It gives no rules for custom aliases or expiry. Ask about both.
- It shows no round length. Other reports put system design rounds at 60 minutes.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups. The questions below were written for practice, and `answer.md` answers each of them.

1. How would you add custom aliases?
2. How would you count clicks without slowing the redirect?
3. How would you run the service in several regions?
4. How would you disable a malicious link, and how fast would it stop working?
5. Should two requests for the same long URL return the same code?
6. What changes at ten times the traffic?
7. What would you build first with one week and two engineers?
8. What changes if the short link opens private content, such as a shared chat conversation?
9. Why not simply hash the long URL to get the code?

## Assumptions

These choices resolve the points that the listing leaves open. They are practice numbers and did not come from an interviewer.

1. **Traffic:** Users create 10 million links per day, and visitors make 1 billion redirects per day. The read/write ratio is 100 to 1.
2. **Peak:** Peak traffic is five times the average.
3. **Expiry:** A link lives for five years unless the caller sets an earlier time.
4. **Record size:** One stored link takes about 500 bytes on average. The longest accepted URL is 2,048 characters.
5. **Targets:** Redirects are 99.99% available, with a p99 server time under 50 ms inside the region. Creates are 99.9% available.
6. **Consistency:** A new link works as soon as the create call returns. A disabled link may keep working for a short, stated time.
7. **Mutability:** The destination of a link never changes. Only its status can change.
8. **Code reuse:** A code is never given to a second destination, even after the first link expires.
9. **Privacy:** Codes should be hard to walk through in order. A short link is still public, so it is not a form of access control.
10. **Same long URL:** Two separate create requests return two codes, because each link has its own owner and expiry.
11. **Region:** The first version runs in one region across three availability zones.
12. **Aliases and analytics:** Custom aliases and click counts are outside the first version, and they appear as follow-ups.
13. **Mentions:** The count of 1 comes from the listing itself, so treat it as a floor.
