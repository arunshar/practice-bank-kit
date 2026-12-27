# a073: Weighted lottery that picks k winners

**Metadata:** kind coding | topic probability and statistics | roles SWE | level L5 (returning employee) | round onsite round 1 | reported Aug 2026 | mentions 1 | difficulty untagged (the candidate called it not hard)

**Source:** a reported Amazon interview (Aug 2026). Only a short description was available. The report gives the people, the bid range, the link between bid and chance, and the output of k winners. It gives no signature, examples, constraints or follow-ups, so everything marked "added for this bank" is not from the source.

**Round context:** The round had 20 minutes of behavioral questions and 30 minutes of coding. The coding part held two problems, and the other one was printing a shortest path in a graph. The interviewer gave little spoken explanation, so the candidate had to work out the requirements.

## Problem

A lottery has `n` people. Each person has placed a bid, which is a whole number from 1 to 100. A person with a higher bid has a better chance of winning. Run the lottery and output `k` winners.

The report says only that the chance of winning rises with the bid. This bank makes the rule exact as follows:

1. Winners are drawn one at a time.
2. In each draw, the chance of each person who has not won yet is that person's bid divided by the sum of the bids of all people who have not won yet.
3. A person who wins leaves the lottery, so the `k` winners are different people.

Write `pick_winners(bids, k, rng=None)`. Person `i` has the bid `bids[i]`. Return the 0-based numbers of the winners in the order in which they were drawn. `rng` is a `random.Random` object that supplies the randomness.

## Examples

The source shows no examples. All of these were added for this bank.

**Example 1:** `bids = [1, 2, 3]` and `k = 1`. The output is `[0]` with probability 1/6, `[1]` with probability 1/3 and `[2]` with probability 1/2.

**Example 2:** `bids = [1, 2, 3]` and `k = 2`. The output is random, and each ordered result has this probability:

| Output | Probability |
|---|---|
| `[2, 1]` | 1/3 |
| `[1, 2]` | 1/4 |
| `[2, 0]` | 1/6 |
| `[0, 2]` | 1/10 |
| `[1, 0]` | 1/12 |
| `[0, 1]` | 1/15 |

For `[2, 1]`, the first draw has chance 3/6 and the second has chance 2/3.

**Example 3:** `bids = [40]` and `k = 1`. The output is `[0]`.

**Example 4:** `bids = [7, 7]` and `k = 0`. The output is `[]`.

## Constraints

Only the bid range 1 to 100 comes from the source. The rest was added for this bank.

- `0 <= k <= n <= 200,000`
- Every bid is a whole number from 1 to 100.
- Input that breaks these rules raises `ValueError`.

## Variants

The source shows no variants. These five were added for this bank, and `solution.py` implements all of them.

1. **Repeat wins allowed:** A winner stays in the lottery, so the same person can win again and `k` can be larger than `n`. Write `pick_winners_with_repeats(bids, k, rng=None)`.
2. **Bids without an upper limit:** A bid can be any positive whole number, such as $10^{18}$. The other rules stay the same. Write `pick_winners_large_bids(bids, k, rng=None)`.
3. **Stream of people:** The bids arrive one at a time and their number is not known in advance. Memory may grow with `k` and may not grow with the number of people. Write `pick_winners_from_stream(bids, k, rng=None)`.
4. **Bids in a slow store:** The number of people is known, but each bid costs a remote read, and `k` is much smaller than `n`. Avoid reading every bid. Write `pick_winners_few_reads(count, read_bid, k, rng=None)`, where `read_bid(i)` returns the bid of person `i`.
5. **Live lottery:** People join, change their bids and leave between draws. Write a class `LiveLottery(rng=None)` with `set_bid(person, bid)`, `remove(person)`, `draw()` and `len()`. A drawn person leaves the lottery.

## Follow-ups

The source shows no follow-ups. These were added for this bank.

1. How do you test a function whose output is random?
2. Is a person's chance of being among the `k` winners proportional to the bid?
3. The people are spread over many machines. How do you pick `k` winners?
4. Real money depends on the result. How do you make the draw fair and possible to audit?
5. How would you change the link between bid and chance, for example to reduce the advantage of large bidders?

## Assumptions

- **Chance rule:** "Rises with the bid" means proportional to the bid within each draw. The source does not say this.
- **Different winners:** One person can win at most once in the base problem. The source does not say this. Variant 1 covers the other reading.
- **Identity:** People are numbered from 0 in input order. Two people with equal bids are still different people and have equal chances.
- **Output order:** Winners appear in draw order, so the order carries information and is not sorted.
- **Limits of k:** `k = 0` returns an empty list. `k = n` returns every person in a random draw order. `k > n` raises `ValueError`, except in variant 1.
- **No people:** An empty lottery is valid only when `k = 0`. This also holds for variant 1.
- **Bad values:** A bid of 0, a negative bid, a bid above 100, a float, a string or a boolean raises `ValueError`. A negative `k` or one that is not a whole number also raises it. Variant 2 drops only the upper limit.
- **Ties:** Equal bids need no tie rule, because each draw picks exactly one person at random.
- **Stream end:** Variant 3 reads the whole stream and raises `ValueError` if it held fewer than `k` people.
- **Checks in variant 4:** Only the bids that are read can be checked. `count` must be a whole number that is 0 or more.
- **Live lottery rules:** `set_bid` adds a new person or replaces the bid of a present one. Removing an unknown person and drawing from an empty lottery both raise `ValueError`. A person who has won may join again.
- **Randomness:** When `rng` is missing, the code uses the operating system's random source. The input is never changed.
