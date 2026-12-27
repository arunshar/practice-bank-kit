# q035: URL shortener

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** phone screen warm-up or onsite system design, 45 minutes | **Reported month:** Feb and Oct 2026 (last asked 22 Oct 2026) | **Mentions:** 1 | **Frequency:** low | **Difficulty:** medium

**Source:** a reported Roblox interview (Oct 2026).

## Problem

Design a service that turns long web addresses into short links. A user submits a long URL and gets back a short alias. When anyone opens the alias, the service sends that visitor to the original address quickly and safely.

Your design should cover these areas:

- **Short codes:** how you encode a code, how long it is and what happens on a collision
- **Redirects:** the request path, and how it stays fast
- **Storage:** the schema and how the data is partitioned
- **Caching:** what you cache for a workload that is mostly reads
- **Analytics:** how you count the visits to each link
- **Abuse prevention:** how you handle spam and harmful links

Expiry and custom aliases are optional. Offer them, and design them if the interviewer asks.

## Examples

The source shows no examples. The case below was made up for practice.

```text
Create:   https://example.com/catalog/items/81723?color=blue
Returns:  https://short.example/aZ3kP9x

Open:     https://short.example/aZ3kP9x
Result:   the browser lands on https://example.com/catalog/items/81723?color=blue
          and the visit count of aZ3kP9x goes up by 1 a little later

Open:     https://short.example/0000000   (never created)
Result:   an error page, with no redirect

Open:     a link whose destination was later found to be a phishing page
Result:   a warning page, with no redirect
```

## Constraints

- The round lasts 45 minutes.
- The workload is described as read-heavy.
- The source gives no traffic, storage, latency or availability figures. State your own before you estimate capacity.

## Variants

1. **Phone screen warm-up:** Some loops use the question as a short design discussion in the phone screen. Expect less time for deep dives.
2. **Onsite system design:** The question also appears as a full onsite round. One report places it in a February 2026 onsite for a Software Engineer.
3. **With expiry:** The interviewer may ask for links that stop working at a set time.
4. **With custom aliases:** The interviewer may ask for codes that the user chooses.

## Follow-ups

**Reported:**

1. Add expiry.
2. Add custom aliases.
3. Go deeper on one area that the interviewer has in mind. The source suggests that you prepare one of these to lead yourself: codes without collisions at high write rates, caching for hot links, or spam and abusive links.

**What the reports say about the round:** In one October 2026 loop, the interviewer agreed with everything and said "good", but the round was scored as a fail. The candidate got no detailed feedback. The source guesses that the interviewer wanted a deep dive that never came up, and nobody has confirmed that guess. Its advice is to ask at minutes 15 and 30 which area to explore, and to raise at least one real trade-off without being asked.

**Likely extras, written for practice:**

4. How would you run the service in several regions?
5. A harmful link must stop working within seconds. What changes?
6. Should two requests for the same long URL return the same code?
7. What changes at ten times the traffic?
8. How would you count unique visitors?
9. What would you build first with one week and two engineers?

`answer.md` answers all of them.

## Assumptions

These choices resolve the points that the report leaves open. They are practice numbers and did not come from an interviewer.

1. **Traffic:** Users create 10 million links per day, and visitors make 1 billion redirects per day. The read/write ratio is 100 to 1.
2. **Peak:** Peak traffic is five times the average.
3. **Record size:** One stored link takes about 500 bytes on average. The longest accepted URL is 2,048 characters.
4. **Expiry:** The schema has an expiry field from the start. A link lives for five years unless the caller sets an earlier time.
5. **Custom aliases:** They are outside the first version, but the design leaves room for them.
6. **Targets:** Redirects are 99.99% available, with a p99 server time under 50 ms inside the region. Creates are 99.9% available.
7. **Consistency:** A new link works as soon as the create call returns.
8. **Analytics:** Counts may arrive about a minute late and may lose a small share of events. They never slow a redirect.
9. **Safety delay:** A block on a harmful link reaches every server in about 10 seconds in the normal case.
10. **Mutability:** The destination of a link never changes. Only its status can change.
11. **Code reuse:** A code is never given to a second destination, even after the first link expires.
12. **Privacy:** Codes should be hard to walk through in order. A short link is still public, so it is not a form of access control.
13. **Same long URL:** Two separate create requests return two codes, because each link has its own owner, expiry and counts.
14. **Region:** The first version runs in one region across three availability zones.
15. **Who may create:** Creation needs an account. Opening a link needs no login.
