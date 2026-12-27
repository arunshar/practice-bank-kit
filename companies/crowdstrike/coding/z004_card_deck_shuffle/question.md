# z004: Shuffle a 52 card deck fairly

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SDE. **Level:** untagged. **Round:** full onsite (Toronto). **Reported:** Mar 2025. **Mentions:** 1.

## Problem

You have a standard deck of 52 playing cards, and all cards are different. Design and implement a shuffle of the deck. After the shuffle, every card must be equally likely to sit in every position.

Your answer must cover the implementation details, a complexity analysis and test cases.

Practice interface (my addition, not from the report):

- `new_deck()` returns the list of integers from 1 to 52 in order.
- `shuffle_deck(deck, randbelow=None)` reorders the list `deck` in place and returns nothing. All orders of the list must be equally likely.
- `randbelow(n)` is a random source that returns an integer from 0 to `n - 1`, each equally likely. When it is omitted, use a source that an observer cannot predict.

## Examples

The source gives one input and no output, because the result is random.

```text
Initial deck: [1, 2, 3, ..., 52]
```

These examples are mine.

```text
deck = new_deck(); shuffle_deck(deck)
afterwards: sorted(deck) == [1, 2, ..., 52], and the order is random

deck = ["A", "B", "C"]; shuffle_deck(deck)
each of the 6 orders has probability 1/6

deck = []; shuffle_deck(deck)          -> deck is still []
deck = ["only"]; shuffle_deck(deck)    -> deck is still ["only"]
```

## Constraints

- The reported deck has 52 distinct cards.
- The practice function accepts a list of any length, including 0 and 1.
- A source that returns anything other than an integer from 0 to `n - 1` is an error, and the function raises `ValueError`.
- Use only the standard library. Do not call a ready-made shuffle or sampling function.

## Variants

All of these are practice additions. The report shows none.

1. `shuffled_copy(cards, randbelow=None)` returns a shuffled list and leaves the input unchanged.
2. `deal(cards, k, randbelow=None)` returns `k` cards from different positions, in random order, without changing the input. Every ordered hand is equally likely. It raises `ValueError` when `k` is below 0 or above the number of cards. After the input is given, the work should depend on `k` and not on the deck size.
3. `index_from_bits(n, bit)` returns an integer from 0 to `n - 1`, each equally likely, when the only random source is `bit()`, which returns 0 or 1 with equal chance. It raises `ValueError` when `n` is below 1 or when `bit()` returns another value.

## Follow-ups

The report asks only for the complexity analysis and the test cases. The other follow-ups are mine.

1. What are the time and space costs?
2. Which test cases would you write? How do you test a result that is random?
3. How do you prove that every order is equally likely?
4. A colleague swaps each position with a position chosen from the whole deck. Is that fair?
5. You only have a generator that returns a random byte. How do you pick a number from 0 to 51?
6. This shuffle runs a real money card game. Which random source do you use, and why?
7. Could you shuffle by giving each card a random key and sorting?

## Assumptions

- **Library shuffle:** The source does not say. I assume that the interviewer wants the algorithm written out, so a library shuffle is not allowed.
- **Random source:** The source does not say. I assume a function that returns a uniform integer below a bound. The default is `secrets.randbelow`, which reads the operating system's secure source.
- **In place:** The source does not say. The base function changes the list it receives and returns `None`.
- **Deck size:** The source fixes 52. The function works for any length, so that tests can check small decks exactly.
- **Repeated cards:** The source says the cards are different. The function moves positions, so repeated values do not cause an error.
- **Bad source values:** A value outside the range raises `ValueError`. The deck may be partly shuffled at that moment, and it still holds the same cards.
- **Empty and single card decks:** They stay unchanged.
- **How to test randomness:** The source does not say. I use both an injected source for exact checks and a seeded statistical check.
