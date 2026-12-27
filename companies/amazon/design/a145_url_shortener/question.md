# a145: URL shortener

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** SDE II | **Round:** onsite round 3 of 4, in person | **Reported month:** Oct 2026 | **Mentions:** 1 | **Frequency:** untagged | **Difficulty:** untagged

**Source:** a reported Amazon interview (Oct 2026). The candidate named only the topic. The scope below is the standard scope that the source added, so it is not a transcript of the interviewer's words.

## Problem

Design a service that turns long web addresses into short ones. A user sends a long URL, and the service gives back a short URL. When anyone opens the short URL, the service sends that visitor to the original address.

The service must do the following:

- It offers one API that creates a short URL.
- It offers one API that looks up a short code and redirects the visitor.
- It never lets one valid code stand for two different destinations at the same time.
- It responds sensibly when a link does not exist, when a link has expired, and when a submitted URL is invalid.
- It scales, and you can explain what happens when one link becomes very popular.

Your discussion should cover these areas:

- the APIs, the data model and the main components
- how codes are made, how long they are and what happens on a collision
- the request path for creating a link and the request path for a redirect
- caching, durable storage and partitioning
- availability, consistency, expiry and security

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

- The report gives no traffic, storage, latency or consistency targets. State your own traffic, read/write ratio and retention before you estimate capacity.
- The trend guide describes the workload as read-heavy.
- A full implementation is not required.
- Custom aliases and click analytics are outside the default scope.

## Variants

The source reports no variants. The trend guide lists the same classic problem with the keywords short links and read-heavy.

## Follow-ups

The source states that the follow-ups were not disclosed. The candidate said only that the interviewer kept steering the discussion in a direction that the candidate did not expect. The questions below are likely ones, written for practice, and `answer.md` answers each of them.

1. How would you add custom aliases?
2. How would you count clicks without slowing the redirect?
3. How would you run the service in several regions?
4. How would you disable a malicious link, and how fast would it stop working?
5. Should two requests for the same long URL return the same code?
6. What changes at ten times the traffic?
7. What would you build first with one week and two engineers?

## Assumptions

These choices resolve the points that the report leaves open. They are practice numbers and did not come from the interviewer.

1. **Traffic:** Users create 10 million links per day, and visitors make 1 billion redirects per day. The read/write ratio is 100 to 1.
2. **Peak:** Peak traffic is five times the average.
3. **Retention:** A link lives for five years unless the caller sets an earlier expiry.
4. **Record size:** One stored link takes about 500 bytes on average. The longest accepted URL is 2,048 characters.
5. **Targets:** Redirects are 99.99% available, with a p99 server time under 50 ms inside the region. Creates are 99.9% available.
6. **Consistency:** A new link works as soon as the create call returns. A disabled link may keep working for a short, stated time.
7. **Mutability:** The destination of a link never changes. Only its status can change.
8. **Code reuse:** A code is never given to a second destination, even after the first link expires.
9. **Privacy:** Codes should be hard to walk through in order. A short link is still public, so it is not a form of access control.
10. **Same long URL:** Two separate create requests return two codes, because each link has its own owner and expiry.
11. **Region:** The first version runs in one region across three availability zones.
