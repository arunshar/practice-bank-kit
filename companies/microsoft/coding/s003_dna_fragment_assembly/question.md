# s003: DNA shotgun sequencing: rebuild a string from tagged fragments

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** MLE and SWE | **Level:** not stated | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** May 2026 | **Mentions:** 5 | **Difficulty:** hard | **Source:** a reported Microsoft interview (May 2026)

The full question write-up was available. It calls this the signature coding problem of the Microsoft AI (MAI) platform teams. The Java signature of Part 1 comes from the source. The Python names, the order of the results and the error rules are mine.

## Problem

A sequencing machine has cut a long DNA string into pieces. Each piece is a record `Sequence(start_id, end_id, payload)`. The two ids are short tag strings, such as `"AAA"` or `"AAC"`. The payload is the piece of DNA text that the fragment adds to the result. The fragments arrive in any order, and you must put the string back together. The payloads do not overlap, and the tags are not part of the output.

**Part 1, labeled ends:** Fragment Y comes right after fragment X when the `end_id` of X equals the `start_id` of Y. Exactly one order uses every fragment. Return the payloads joined in that order. The source gives the signature `String shotgunSequence(List<Sequence> sequences)`.

**Part 2, unlabeled ends:** The two tags no longer mean start and end. You may read a fragment from either side, and two fragments can sit next to each other when they share a tag. A walk that uses every fragment exactly once still exists. Return the joined string.

**Part 3, several chains:** The fragments may now belong to several separate chains, and no order exists between the chains. Return every assembled chain.

Write these functions in Python:

```python
shotgun_sequence(sequences) -> str                                    # Part 1
assemble_undirected(sequences, read_backward=reverse_payload) -> str  # Part 2
assemble_chains(sequences, read_backward=reverse_payload) -> list[str]  # Part 3
assemble_directed_chains(sequences) -> list[str]                      # Part 3 with labeled ends
analyze_fragments(sequences, read_backward=reverse_payload) -> Report  # variant
```

`read_backward` maps a payload to the text that the fragment gives when you read it from its second tag to its first tag.

## Examples

These two examples come from the source.

Part 1:

```text
[("AAA","AAC","AAAA"), ("AGG","ACC","GGGG"), ("AAC","ACT","TTTT"), ("ACT","AGG","CCCC")]
-> "AAAATTTTCCCCGGGG"
```

Part 2, with the walk A, B, C, D, B:

```text
[("A","B","AAAA"), ("B","C","TTTT"), ("C","D","CCCC"), ("D","B","GGGG")]
-> "AAAATTTTCCCCGGGG"
```

The remaining examples are mine.

Part 2, where the second fragment is read backward:

```text
[("A","B","AC"), ("C","B","GT")] -> "ACTG"
```

Part 3:

```text
[("A","B","AC"), ("X","Y","GG"), ("C","B","GT")] -> ["ACTG", "GG"]
```

Variant, where the group with tags P and Q closes on itself:

```text
[("A","B","AC"), ("P","Q","T"), ("Q","P","G")]
-> clean = False, chains = ["AC"], ambiguous = [("P","Q","T"), ("Q","P","G")]
```

## Constraints

- The source gives no size limits. Plan for a chain of 100,000 fragments.
- In Part 1, each tag appears at most once as a `start_id` and at most once as an `end_id`.
- In Parts 2 and 3, a tag may appear on more than two fragments, as `"B"` does in the source example.
- The interviewer may slip the same fragment into the input twice.

## Variants

- **Clean check:** Several candidates report a version that asks whether a clean split into chains exists at all. It also asks for the ambiguous fragments in a separate list. `analyze_fragments` covers it.
- **Labeled ends in Part 3:** The source says that each fragment keeps one direction within its chain. One reading is that the tags are labeled again. `assemble_directed_chains` covers that reading.

## Follow-ups

The source treats Parts 2 and 3 as the follow-ups. It also names the points in the first three questions below. The last three questions are my additions.

1. Does the payload flip when you read a fragment from its second tag to its first tag?
2. What happens when the same fragment appears twice in the input?
3. What happens on a very long chain?
4. Part 2 can have several valid walks. Which one do you return, and how would a test accept any of them?
5. How does the answer change for real DNA, where the opposite strand is read backward?
6. What would you do if the fragments did not fit in memory?

## Assumptions

- **Flip rule:** A fragment that is read backward gives its payload reversed. The source suggests this rule, but its example cannot confirm it. The `read_backward` argument lets the caller choose another rule.
- **Same tag on both ends:** A fragment whose two tags are equal is always read as written in Parts 2 and 3.
- **Repeated fragment:** Two records with the same `start_id`, `end_id` and payload are one fragment, and only the first copy counts. Records that differ in any field are different fragments. This includes a mirrored record with swapped tags and a reversed payload.
- **Start tag in Part 2:** If a full walk can end at the tag where it began, the walk starts at the `start_id` of the first fragment. Otherwise, look at the tags from which a full walk exists. Start at the one with the largest value of (times used as `start_id`) minus (times used as `end_id`). A tie goes to the tag that appears first in the input, where `start_id` counts before `end_id` within a fragment.
- **Choice of walk in Part 2:** From the start tag, compare walks by the input positions of their fragments. The answer is the walk whose list of positions is smallest in dictionary order. Part 2 then returns the Part 1 answer on any valid Part 1 input.
- **Chains in Part 3:** Two fragments belong to the same group when they share a tag, directly or through other fragments. Each group becomes one chain by the Part 2 rules. The chains come back in the order of their earliest fragment in the input.
- **Clean group:** A group is clean when it is an open line. It has two end tags that are used once each, and every other tag joins exactly two fragment ends. A group with a branch tag or a closed ring is ambiguous, even when a walk exists. All fragments of an ambiguous group are reported, in input order. The report is clean when nothing is ambiguous.
- **Empty input:** Parts 1 and 2 return `""`. Part 3 returns `[]`. The report is clean with two empty lists.
- **Bad input:** `ValueError` is raised when a record does not have three fields, a tag is not a non-empty string, or a payload is not a string. An empty payload is allowed.
- **No valid answer:** `ValueError` is raised when the promised order or walk does not exist. In the labeled parts, this covers a repeated `start_id`, a repeated `end_id` and a closed ring. Part 1 also rejects more than one chain.
- **Case:** Tags and payloads are compared exactly, and any characters are allowed.
