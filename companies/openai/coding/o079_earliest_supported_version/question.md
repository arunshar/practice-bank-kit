# o079: Earliest version that supports a feature

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE, RE | **Level:** untagged | **Round:** phone screen, 75 minutes | **Reported:** May 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** medium, a label that covers this question and o020 together

**Source:** a reported OpenAI interview (May 2026). The source describes this question as another rotation of the version dependency round (o020). It gives the three parts, the format, examples 1 and 2, the outline of example 3, and follow-ups 1 to 5 and 7. The second rule of Part 3, examples 4 and 5, the variants and the checks on bad input are mine.

## Problem

A product has many released versions. You want to know the earliest version that supports a certain feature. You can only find out by calling `is_supported(version)`. Each call is slow, and the service limits how many calls you may make.

A version has the format `major.minor.patch`. The three parts are integers, so `103.003.02` means `(103, 3, 2)`. The list that you receive is sorted as text, so `1.10.0` stands before `1.9.0` although it is newer.

- `parse_version(version)` returns the three integers as a tuple.
- `find_earliest_supported_version(versions, is_supported)` solves Parts 1 and 2. It returns the text of the earliest supported version, or `None`.
- `find_earliest_with_few_calls(versions, is_supported)` solves Part 3 and returns the same kind of result.

**Part 1, support stays:** Older versions do not support the feature. From one version on, every version supports it. Checking the versions one by one is good enough.

**Part 2, support can break:** A version may lose the feature, and a later one may bring it back. If any version supports the feature, then some later version supports it too. Return the earliest version that supports it, even when a later version breaks it again.

**Part 3, few calls:** Use as few calls as you can. The pattern of support now follows two rules. A minor group is all versions with the same major and minor number.

1. When a patch works, a later patch of the same minor group works too, unless it is the latest patch. When a minor group of a major has a working version, a later minor group of that major has one too, unless it is the latest minor group.
2. At every level, support begins only once. When a major has a working version, every later major has one. When a minor group has a working version, every later minor group of the same major has one. When a patch works, every later patch of the same minor group works.

Example 5 shows a pattern that still has a break and follows both rules.

## Examples

| # | Versions | Supported | Result |
|---|---|---|---|
| 1 | `1.0.1, 1.0.2, 1.1.0, 2.0.0, 2.0.1` | `1.1.0` and everything newer | `1.1.0` |
| 2 (Part 2) | `1.0.0, 1.0.1, 1.0.2, 1.0.3` | `1.0.1` and `1.0.3` | `1.0.1` |
| 3 (Part 3) | all 12 versions with major 1 to 3, minor 0 to 1 and patch 0 to 1 | `2.1.0` and everything newer | `2.1.0` |
| 4 | `1.10.0, 1.2.0, 1.9.0` | `1.9.0` and `1.10.0` | `1.9.0` |
| 5 (Part 3) | `1.0.0, 1.1.0, 1.1.1, 2.0.0, 2.1.0` | `1.1.1` and `2.1.0` | `1.1.1` |

In example 3, the source gives three majors, 12 versions, the answer and a cost of about five calls. It does not list the versions, so the list here is mine.

## Constraints

- The source states no limit on the number of versions.
- In Part 3, the tests allow 11 calls for 1,024 versions in 16 majors with 8 minor groups of 8 patches each. They allow 5 calls for example 3.
- No version may be checked twice.
- Use only the standard library.

## Variants

These are mine. The source mentions the ideas of Variants 2 to 4 as follow-ups.

1. **Only the first rule:** `find_earliest_with_gaps(versions, is_supported)` may use rule 1 of Part 3, but not rule 2. So a major without support can follow a major with support, and the same can happen with minor groups and patches. Use fewer calls than one per version where you can.
2. **Every supported version:** `find_all_supported(versions, is_supported)` returns all of them, oldest first.
3. **Pre-release versions:** `release_key(version)` returns a sort key for text such as `v2.1-beta` or `2.1.0-rc.1+build7`. The leading `v` and the patch number are optional.
4. **Timeouts:** `with_retries(is_supported, attempts=3, first_delay=0.5, sleep=time.sleep)` returns a check that tries again after a `TimeoutError`. The wait doubles after each failure. After the last attempt, the error reaches the caller.

## Follow-ups

Follow-ups 1 to 5 and 7 come from the source, and follow-up 6 is mine.

1. How do you avoid repeated calls for the same version?
2. The service accepts several calls at the same time. How do you use that?
3. What changes when versions have a pre-release suffix or build metadata?
4. What do you do when a call times out or returns an error?
5. What changes when the task asks for every supported version?
6. How can you find out early that no version supports the feature?
7. How would you check which of the three parts your data belongs to?

## Assumptions

- **Passing the check:** The source calls a global function. Here the check is a parameter, so that the tests can count the calls.
- **Rule 2:** The source states only rule 1, and it tells you to ask whether support can break inside a minor group. Rule 1 alone is not enough for Part 3 as the source solves it, so I added rule 2.
- **Broken promise:** When the pattern breaks a rule of Part 3, `find_earliest_with_few_calls` may return a wrong version. It does not detect this.
- **Bad text:** Anything other than three groups of ASCII digits with dots between them raises `ValueError`. Only `release_key` accepts more.
- **Same version twice:** `1.0.1` and `1.00.1` are the same version. The first text in the input stands for both, and only that text is checked and returned.
- **Empty list:** The result is `None`, or an empty list for Variant 2.
- **Pre-release order:** A pre-release comes before its release. The parts of a suffix compare from left to right. Numbers compare by value and come before words, words compare by character code, and a shorter suffix comes first when all its parts are equal. Build metadata is ignored.
- **Retries:** Only `TimeoutError` leads to another attempt. `attempts` below 1 or a negative `first_delay` raises `ValueError`.
