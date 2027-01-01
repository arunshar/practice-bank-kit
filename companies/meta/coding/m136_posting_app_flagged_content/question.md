# m136: AI-assisted project round: add flagged-content warnings to a mock posting app, then extend it live

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE, MLE | level not stated | round pilot AI project round, take-home style and onsite coding, listed as 240 minutes | reported Feb 2026 | mentions 1 | difficulty hard and frequency "single report" (source tags)

**Source:** a reported Meta interview (Feb 2026). The source gives the format of the round and the feature request. It does not give the starter code, the policy list, an interface, any sample data or the two live requirements. Everything marked "mine" below is a practice version for this bank.

## Problem

### The round, as reported

The recruiter describes this as a new pilot that exists next to the standard AI coding round, which the source names Code Augmentor. It has three phases.

| Phase | Length | What happens |
|---|---|---|
| 1. Briefing | about 30 minutes | The interviewer shows a starter app and explains the task. The app has a front end for posts in the style of Facebook and a Node back end, and all of its data is mocked. |
| 2. Solo work | about 1 hour | You build the feature alone. Any AI tool is allowed, and nobody watches. |
| 3. Walkthrough and live work | about 1.5 hours | You present your work and answer questions about the design and your decisions. The interviewer then names two new requirements, and you build them live. |

**The task:** add a module that detects content that breaks a policy. The app then warns about the flagged text or replaces it with stars. You may add more features of your own.

The source adds three notes:

- The briefing also tests system design. Expect to justify the choices in the back end, and say where a moderation model would run.
- One candidate says that the interviewer treats the live additions as the real signal. The solo result is only the starting point.
- Nobody knows yet whether the pilot will reach every loop or only some teams. A recruiter may schedule it, but it is not part of the standard loop.

### Practice version (mine)

This version models the back end in Python, so that the rules can be tested. Build the front end and the Node routes as a separate exercise.

A `Rule(term, policy, action)` is one blocklist entry. The action is `WARN` (`"warn"`) or `MASK` (`"mask"`).

1. `Detector(rules).find_flags(text)` returns the distinct `Flag(start, end, policy, action)` tuples in ascending order. Each flag covers `text[start:end]`.
2. `to_segments(text, flags)` returns a list of `Segment(text, kind)` runs that the front end can draw in order. The kind is `"plain"`, `"warn"` or `"mask"`.
3. `PostApp(rules)` is the mocked back end.
   - `preview(text)` returns `Rendered(segments, warnings)` and stores nothing. The composer calls it before the author posts.
   - `create_post(author, text)` stores a post and returns its `PostView(post_id, author, status, segments, warnings)`. Ids start at 1 and grow by 1. The status is `"visible"` in the base problem.
   - `get_post(post_id)` returns the view of one post.
   - `feed(limit=20)` returns at most `limit` views, newest first.

`segments` and `warnings` are tuples. `warnings` holds the sorted, distinct policy names of the flags whose action is `WARN`.

## Examples

The source gives no examples. All seven examples are mine. Examples 1 to 4 and 6 use these rules.

| Term | Policy | Action |
|---|---|---|
| `gun` | weapons | mask |
| `idiot` | harassment | warn |
| `free money` | scam | warn |
| `money` | spam | mask |

**Example 1:** `"Sell my GUN, you idiot"`

- The flags are `(8, 11, "weapons", "mask")` and `(17, 22, "harassment", "warn")`.
- The segments are plain `"Sell my "`, mask `"***"`, plain `", you "` and warn `"idiot"`.

**Example 2:** `"Free  money now"` has two spaces between the first two words.

- The flags are `(0, 11, "scam", "warn")` and `(6, 11, "spam", "mask")`.
- The segments are warn `"Free  "`, mask `"*****"` and plain `" now"`.

**Example 3:** a term matches whole words only.

| Text | Flags |
|---|---|
| `begun`, `guns`, `gun2`, `g un` | none |
| `gun-free`, `gun_free`, `gun.` | `(0, 3, "weapons", "mask")` |

**Example 4:** a new app receives two posts.

| Call | Result |
|---|---|
| `create_post("ana", "Hello all")` | post 1, visible, one plain segment, no warnings |
| `create_post("bo", "free money")` | post 2, visible, warn `"free "` and mask `"*****"`, warnings `("scam",)` |
| `feed()` | post 2, then post 1 |
| `feed(1)` | post 2 |

Examples 5, 6 and 7 belong to the variants.

## Constraints

The source gives no limits. These rules are mine.

- A word is a longest run of Unicode letters, numbers and combining marks (categories L, N and M). Every other character, including `_` and `-`, separates words.
- A term holds one or more words with whitespace between them. Leading, trailing and repeated whitespace in a term does not matter. A term without a word, or with any other character, raises `ValueError`. So does a blank policy name or an unknown action.
- Words are compared after case folding. The words of a term must appear next to each other in the text, with only whitespace between them.
- Every match is reported, including matches that overlap or sit inside each other. Two rules that give the same tuple produce one flag.
- A character inside any mask flag has kind `"mask"`. Otherwise a character inside any warn flag has kind `"warn"`. Neighbors of the same kind form one segment, even when they come from different flags.
- In a mask segment, each character that is not whitespace becomes one `*`. Whitespace stays.
- An empty text has no flags and no segments.
- `to_segments` raises `ValueError` for an unknown action, for an empty range, and for a range that leaves the text.
- `create_post` raises `ValueError` for a blank author or a blank text, and it then uses no id. An unknown post id raises `KeyError`. A negative `limit` raises `ValueError`.

## Variants

The source says that the interviewer adds two requirements, but it does not name them. The first two variants are my guesses at such requests. The third is a question that the blocklist invites. Time yourself: 30 minutes each is a fair target for practice.

**Variant 1, scores, limits per policy and human review:** `PostApp(rules, scorer, thresholds)` also takes a function and a table.

- `scorer(text)` returns a score from 0 to 1 for each policy. `thresholds` maps a policy to `Threshold(review_at, hide_at)` with `0 <= review_at <= hide_at <= 1`.
- A new post is `"hidden"` when any policy in the table scores at least its `hide_at`. Otherwise it is in `"review"` when any policy scores at least its `review_at`. Otherwise it is `"visible"`.
- A post in review stays in the feed. A hidden post is not in the feed, and its view has no segments and no warnings. The blocklist still decides how a shown post looks.
- `next_review()` returns `ReviewItem(post_id, text, score, policies)` for the post that a person should see next, or `None`. It does not remove the post. `policies` holds the sorted names with a score in the review range, and `score` is the highest of their scores. The highest score comes first, and the smaller id wins a tie.
- `moderate(post_id, keep)` records a person's decision for any post and returns the view. The post becomes visible or hidden and leaves the review list. The latest decision wins.
- The scorer may raise an exception, leave out a policy of the table, or return a number outside 0 to 1. The post then goes to review with score `None` and no policies, behind every scored post. Policies that are not in the table are ignored.
- Bad thresholds raise `ValueError`. So does a scorer without thresholds, or thresholds without a scorer.

**Example 5:** the limits are weapons `(0.5, 0.9)` and scam `(0.3, 0.8)`.

| Post | Weapons score | Scam score | Status |
|---|---|---|---|
| 1 | 0.49 | 0.29 | visible |
| 2 | 0.5 | 0 | review |
| 3 | 0.6 | 0.7 | review |
| 4 | 0.9 | 0 | hidden |

The feed shows posts 3, 2 and 1. `next_review()` returns post 3 with score 0.7 and policies `("scam", "weapons")`. After a decision on post 3, it returns post 2.

**Variant 2, new rules while the app runs:** `replace_rules(rules)` swaps the whole blocklist and applies it to the stored posts.

- It returns the ids of the posts whose view changed, in ascending order. A hidden post has an empty view before and after, so it is not listed.
- Scores and human decisions stay as they are.
- If any new rule is invalid, it raises `ValueError` and changes nothing.

**Example 6:** the posts are `"my gun"`, `"nice day"` and `"what an idiot"`. The new rules are `gun` (weapons, warn), `idiot` (harassment, warn) and `day` (x, mask). The result is `[1, 2]`. A second call with the same rules returns `[]`.

**Variant 3, disguised spelling:** `Detector(rules, lookalikes)` also takes a table from one character to one word character, for example `{"0": "o", "3": "e", "$": "s"}`. `PostApp` takes the same table as `lookalikes`.

- The text is read as it is, and it is read a second time in disguise form. In the second reading, invisible format characters (category Cf) are skipped and each character in the table is replaced. The terms are replaced in the same way.
- A key matches only that exact character. A table with `l` therefore leaves `L` as it is.
- The result holds the flags of both readings without duplicates. Positions refer to the original text.
- A bad table raises `ValueError`.

**Example 7:** with the three pairs above, `"fr33 m0n\u200bey"` has the flag `(0, 11, "scam", "warn")` for the term `free money`. The text holds an invisible character at position 8. With the term `gun` and the term `guns`, `"gun$"` has the flags `(0, 3)` and `(0, 4)`.

## Follow-ups

The source asks for the first two in general terms. The others are mine.

- How would you defend your back-end choices?
- Where would the moderation model run?
- What changes at the size of a real social network?
- How do you measure whether the feature works?
- The blocklist flags a news report or a quoted insult. What do you do?
- How do you support languages without spaces between words?
- How did you use the AI tool, and how do you know that its code is right?
- What would you build next with another hour?

## Assumptions

- **Warn:** the source does not say who is warned. Here the author sees the warning in the preview, and readers see the same marks.
- **Time:** the source lists 240 minutes, and its three phases add up to about 180. It does not explain the difference.
- **Stars:** the source does not say whether the number of stars should match the hidden text. Here it does.
- **Edits, comments, images, accounts and logins:** these are out of scope.
- **Unicode:** the text is not normalized, so a composed and a decomposed accent are different words.
