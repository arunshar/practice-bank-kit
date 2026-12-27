# g009: URL request handler router with placeholder segments

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level L4, round phone screen and onsite coding (45 minutes), reported Sep 2026 and Oct 2026, mentions 2. Sources are a reported Google interview (Sep 2026, L4 Round 2 onsite) and a reported Google interview (Oct 2026, phone screen).

## Problem

You are building the routing layer of a small web server. The server registers handler patterns one at a time, and then it receives concrete request URLs. For each URL, the router must return the registered pattern that handles it.

A pattern is a path made of segments separated by slashes. A segment is either a literal word, such as `users` or `delete`, or a placeholder written in braces, such as `{userId}`. A literal segment matches only the identical URL segment. A placeholder matches exactly one URL segment with any value.

Write two operations:

1. `processHandler(handler)` stores a pattern such as `/users/delete` or `/users/{userId}/photo/{photoId}`.
2. `getHandler(url)` takes a concrete URL such as `/users/123/photo/456` and returns the stored pattern that matches it.

The router must handle fully literal patterns, fully placeholder patterns and mixed patterns in the same store.

## Examples

| Registered patterns | URL | Result |
|---|---|---|
| `/users/{userId}/photo/{photoId}` | `/users/123/photo/456` | `/users/{userId}/photo/{photoId}` |
| `/users/delete`, `/users/{userId}/photo/{photoId}` | `/users/delete` | `/users/delete` |
| `/users/delete` | `/users/delete/now` | no match |

Only the first row comes from the reports. The other rows show the stated rules for literal and mismatched paths.

## Variants

The reports list no variants. The four below are common extensions that this bank adds for practice.

1. **Return captured values:** The lookup also returns a map from placeholder name to value, for example `{userId: 123, photoId: 456}`.
2. **Catch-all tail:** A last segment such as `{*path}` matches one or more remaining segments, like a static file route.
3. **All matches:** Return every pattern that matches, in precedence order.
4. **Most-specific precedence:** Choose the match with the most literal segments, in place of the leftmost-literal rule.

## Follow-ups

1. How do you choose among several matching patterns, especially when a literal segment competes with a placeholder?
2. What should lookup return when nothing matches?
3. What happens when the same pattern, or a pattern of the same shape with different placeholder names, is registered twice?
4. How do you treat trailing slashes, repeated slashes, query strings and percent-encoded characters?
5. Do you have to write the path-splitting helper, or may you assume one exists?
6. How does the lookup cost grow with the number of patterns, and how does the trie compare with a linear scan?
7. How would you test the trie against a simpler baseline?

## Assumptions

**Assumptions:**

- A literal segment beats a placeholder at the leftmost position where two matching patterns differ. The search backtracks when a literal branch fails deeper in the path.
- Lookup returns `None` (null) when no pattern matches.
- Registering the same pattern twice is a no-op. Two spellings with the same segments, such as `/a/b` and `/a/b/`, count as the same pattern.
- Registering a pattern with the same shape but different placeholder names, such as `/a/{y}` after `/a/{x}`, raises an error because both would match the same URLs. Patterns of different shapes may use different names at a shared position, such as `/a/{x}/b` and `/a/{y}/c`.
- A pattern that repeats a placeholder name, such as `/{x}/{x}`, is rejected, because one name cannot hold two captured values.
- The splitter drops the query string and fragment, collapses repeated slashes and ignores a trailing slash. The root path `/` is the pattern with zero segments.
- URLs are not percent-decoded, so segments compare as raw strings.
- A placeholder never matches an empty segment, and segment counts must match exactly unless a catch-all is used.
- I write the splitting helper myself because it is short, and I tell the interviewer I can drop it if time is tight.
