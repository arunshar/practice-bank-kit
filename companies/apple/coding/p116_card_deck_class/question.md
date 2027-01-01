# p116: Card and deck classes with a fair shuffle, draw and sorted view

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Difficulty:** medium | **Reported:** Feb 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026). The question page gives the class interface, the examples and the limits. It shows no variant and no follow-up.

## Problem

Model a standard pack of 52 playing cards with a `Card` class and a `Deck` class.

A card is written as its rank followed by its suit, with no space. That text has two or three characters. The 3 of clubs is `"3C"`, the ace of spades is `"AS"`, and the 10 of hearts is `"10H"`.

- The ranks from low to high are 2, 3, 4, 5, 6, 7, 8, 9, 10, J, Q, K, A.
- The suits in ascending order are C (clubs), D (diamonds), H (hearts), S (spades).

In **canonical order**, a lower rank comes first, and the suit decides between cards of equal rank.

Implement these `Deck` methods:

| Method | Behavior |
|---|---|
| `Deck()` | Creates a deck of all 52 cards in canonical order. The top card is `"2C"`. |
| `shuffle()` | Reorders the remaining cards in place, at random. Every permutation of them must be equally likely. It returns nothing. |
| `draw()` | Removes the top card and returns its text. It returns `""` when the deck is empty. |
| `order()` | Returns a list of the remaining cards in canonical order. It must not change the order in which later `draw()` calls hand out cards. |
| `size()` | Returns the number of remaining cards. |

The result of a shuffle is random, so the source's tests never compare a shuffled order. They call `order()` and `size()` after a shuffle, which shows that no card was lost or added.

**Practice additions (mine):**

- `Card(rank, suit)` takes two strings. `str(card)` gives the text above, and `<` compares two cards in canonical order.
- `Deck(randbelow=None)` accepts a random source, so that tests can control it. `randbelow(n)` returns an integer from 0 to `n - 1`, each equally likely. When it is omitted, use a source that an observer cannot predict.
- Write the shuffle yourself. Do not call a ready-made shuffle or sampling function.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

**Example 1:** A fresh deck lists all 52 cards.

```
ops:    ["Deck","order"]
args:   [[],[]]
output: [null,
         ["2C","2D","2H","2S","3C","3D","3H","3S","4C","4D","4H","4S","5C","5D","5H","5S","6C","6D","6H","6S",
          "7C","7D","7H","7S","8C","8D","8H","8S","9C","9D","9H","9S","10C","10D","10H","10S","JC","JD","JH","JS",
          "QC","QD","QH","QS","KC","KD","KH","KS","AC","AD","AH","AS"]]
```

**Example 2:** Two draws from a fresh deck remove its two lowest cards. The last output is the list of example 1 without `"2C"` and `"2D"`.

```
ops:    ["Deck","draw","draw","size","order"]
args:   [[],[],[],[],[]]
output: [null,"2C","2D",50,["2H","2S","3C", ... ,"AH","AS"]]
```

**Example 3:** A shuffle neither adds nor loses a card. The list is the full list of example 1.

```
ops:    ["Deck","shuffle","order","size"]
args:   [[],[],[],[]]
output: [null,null,["2C","2D","2H", ... ,"AH","AS"],52]
```

**Example 4:** After 52 draws, `draw()` returns `""`, `order()` returns `[]`, `size()` returns 0, and `shuffle()` does nothing.

**Example 5:** After 49 draws from a fresh deck, `"AD"`, `"AH"` and `"AS"` are left. After one `shuffle()`, each of their 6 orders has probability 1/6.

## Constraints

- A new deck holds exactly 52 different cards.
- One test makes at most 1000 method calls in total.
- `order()` leaves the draw order unchanged.

## Variants

The source shows none. These three are my own practice extensions.

1. **Cheap shuffle:** `QuickShuffleDeck` has the same methods and the same behavior as `Deck`, but `shuffle()` takes constant time. `draw()` must also take constant time.
2. **Dealing:** `deal_hands(deck, players, cards_each)` deals one card to each player in turn until everybody has `cards_each` cards. It returns one list of card texts per player.
3. **Coin flips only:** `index_from_bits(n, bit)` returns an integer from 0 to `n - 1`, each equally likely. The only random source is `bit()`, which returns 0 or 1 with equal chance.

## Follow-ups

The source shows none. These are my own practice questions.

1. How do you test a method whose result is random?
2. How do you prove that every order is equally likely?
3. A colleague swaps each position with a position chosen from the whole deck. Is that fair?
4. You only have a generator that returns a random byte. How do you pick a number from 0 to 51?
5. The deck runs a game for real money. Which random source do you use, and why?
6. Could you shuffle by giving each card a random key and sorting?
7. How does the design change for a shoe of six packs, or for a pack with jokers?
8. Two threads draw from one deck. What can go wrong?

## Assumptions

- **Top card:** The top card is the one that the next `draw()` returns.
- **Shuffle after draws:** `shuffle()` affects only the cards that are still in the deck. A drawn card never comes back.
- **Snapshot ownership:** `order()` returns a new list, so the caller may change it.
- **Empty deck:** `shuffle()` on a deck of 0 or 1 cards changes nothing.
- **Bad card:** `Card` raises `ValueError` for a rank or suit outside the two lists. Lowercase letters are not accepted.
- **Bad random source:** A source value that is not an integer from 0 to `n - 1` raises `ValueError`. The deck still holds the same cards, possibly in another order.
- **When the error appears:** With a bad source, the error may come from `shuffle()` or from a later `draw()`. Both are accepted.
- **Bad deal:** `players` must be an integer of at least 1, and `cards_each` must be an integer of at least 0. Otherwise, or when the deck holds too few cards, `deal_hands` raises `ValueError` and draws nothing.
- **Bad bits:** `index_from_bits` raises `ValueError` when `n` is not an integer of at least 1, or when `bit()` returns another value.
- **Booleans:** `True` and `False` are not accepted as `players`, `cards_each` or `n`.
- **Call limit:** The code does not reject a call after the 1000th.
