# m035: Word container that finds a stored prefix of a query

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium (the source has no rating) | roles SWE (product) | level E5 target | round onsite, second AI-enabled coding round | reported May 2026 | mentions 1

**Source:** a reported Meta interview (May 2026). The candidate's own account names the problem and describes how the round went. The exact operations, input format and limits come from a practice summary in the same source. It gave no hint and no test cases, so the source gives no examples.

## Problem

You are given a small container of words that works but is slow. The interviewer called it ParanoidEcho. It supports two operations:

- **ADD word:** Store the word. Storing the same word again may be ignored.
- **QUERY s:** Answer `YES` when at least one stored word is a prefix of `s`. Answer `NO` otherwise.

The given version checks every stored word on every query. Find out why it is slow, and then write a container that answers faster.

The round was open-ended, and the candidate felt that it mainly tested how he or she drives decisions. The work went in this order:

1. Name the bottleneck, and weigh more than one improvement.
2. Write one improved container and pass the tests.
3. Plug it into the benchmark that the interviewer provides.
4. Write the second improved container, run the benchmark again, and discuss the results.

In this bank, write these names:

- `BaselineWordContainer`, `WordContainer` and `AlternativeWordContainer`, each with `add(word)` and `query(text)`, where `query` returns a bool.
- `run_commands(commands, factory)` and `solve(text)` for the command format.
- `run_benchmark(factory, commands)` and `compare_containers(factories, commands)` for the benchmark, since the interviewer's benchmark was not shown.

**Input format:** The first line holds `q`. Each of the next `q` lines is `ADD <word>` or `QUERY <s>`.

**Output format:** Print `YES` or `NO` on its own line for each query.

## Examples

The source shows no examples. All of these are mine.

**Example 1:**

| Command | Output | Reason |
|---|---|---|
| `QUERY apple` | `NO` | Nothing is stored yet. |
| `ADD app` | | |
| `QUERY apple` | `YES` | `app` is a prefix of `apple`. |
| `QUERY ap` | `NO` | `app` is longer than the query. |
| `QUERY app` | `YES` | A word is a prefix of itself. |
| `ADD a` | | |
| `QUERY ap` | `YES` | `a` is a prefix of `ap`. |

**Example 2:**

| Command | Output | Reason |
|---|---|---|
| `ADD car` | | |
| `ADD car` | | The repeat changes nothing. |
| `QUERY scar` | `NO` | `car` appears in `scar`, but not at the front. |
| `QUERY cat` | `NO` | The last letter differs. |
| `QUERY carpet` | `YES` | `car` is a prefix of `carpet`. |

## Constraints

- `1 <= q <= 200,000`.
- Strings use only the lowercase letters `a` to `z`.
- All strings together have at most 200,000 letters.

## Variants

The source has no variant of the problem itself. The second improved container is a follow-up in the source, and this bank codes it as `AlternativeWordContainer`.

## Follow-ups

These four come from the source:

1. How can the given slow version be made faster?
2. How do you put your new version into the provided benchmark?
3. Now write the other solution too and run the benchmark on it.
4. How do the two compare in time and memory? The interviewer had prepared two benchmark tests, and the source does not describe them.

These four are mine:

5. What changes if the container must also support removing a word?
6. What changes if a stored word may match anywhere inside `s`?
7. What changes if the question is reversed, so that `s` must be a prefix of a stored word?
8. How would you serve many reader threads with rare adds?

## Assumptions

- **Match rule:** The stored word must sit at the front of `s`. The practice summary says this, but the candidate's own account does not repeat the rule. Another problem in this bank, m015, is about a string that contains another string, so confirm the rule in a real round.
- **Tie rule:** A word that equals `s` counts as a prefix, so the answer is `YES`.
- **Length rule:** A stored word that is longer than `s` never matches it.
- **Order:** A query sees only the words that were added before it.
- **Empty strings:** The command format needs a nonempty string. The methods accept an empty one. An empty stored word is a prefix of every query, and an empty query matches only an empty stored word.
- **Characters:** The limits promise `a` to `z`, but the containers accept any Python string. Comparison is exact and case sensitive.
- **Types:** `add` and `query` raise `ValueError` when the argument is not a string.
- **Bad input text:** `solve` raises `ValueError` when `q` is not a positive integer in ASCII digits, when the number of commands is not `q`, or when a command is malformed. It accepts blank lines only at the end.
- **Limits:** The code does not enforce the upper limits.
- **No queries:** The output is an empty string.
- **Benchmark:** `peak_bytes` counts the container and the answer list. It leaves out the text of the input, which exists before the run starts.
- **Benchmark errors:** `compare_containers` raises `ValueError` when two containers give different answers, or when it receives no container.
