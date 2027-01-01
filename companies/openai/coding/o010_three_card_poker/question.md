# o010: Three-card poker simulation in three parts

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE, RS | **Level:** untagged | **Round:** phone screen | **Reported month:** Nov 2026 | **Mentions:** 9 linked discussions, with a count of 7 in the Aug to Oct 2026 trend report

**Source:** a reported OpenAI interview (Nov 2026). The listing marks it medium difficulty and high frequency.

**Detail level:** The rules of each part come from the source. The source says that some prompts include example cases, but it does not show them. The signatures, the log format and the examples below belong to this bank.

## Problem

Simulate one round of a card game in which every player receives three cards. Deal one card at a time around the table until each player has three. Then show each hand, name the winner, and return a log of everything that happened. J, Q and K count as 11, 12 and 13.

The parts arrive one after another, so expect the rules to change after you finish a part.

1. **Part 1:** Ignore suits. Three of a kind beats a pair, and a pair beats a high card. Two hands of the same category are compared by the ranks of their cards.
2. **Part 2:** Add the flush, which is three cards of one suit. The order becomes three of a kind, flush, pair, high card.
3. **Part 3:** Add a discard step before the comparison. A hand that meets the discard condition leaves the round. The condition differs between reported versions, so ask for it. In one research version, every hand that is not a pair is thrown out.

The log must cover the dealing, the discards and the comparison. The interview supplies a starter framework, and you may ignore it.

This bank uses the following interface:

```python
PART1_ORDER = ("three_of_a_kind", "pair", "high_card")           # strongest first
PART2_ORDER = ("three_of_a_kind", "flush", "pair", "high_card")

parse_card("10H") -> Card(rank=10, suit="H")
classify(hand, order=PART1_ORDER) -> str
compare_hands(first, second, order=PART1_ORDER, ace_high=True) -> int   # 1, 0 or -1
find_winners(hands_by_name, order=PART1_ORDER, ace_high=True) -> list[str]

game = Game(names, deck, order=PART1_ORDER, discard=None, ace_high=True)
game.deal_card() -> (name, card)     # one card to the next player in turn
game.check_result() -> list[str]     # show, discard, compare
game.play() -> list of events        # the whole round
game.log                             # a copy of the events so far
game.players                         # Player objects with name and cards, in seating order
shuffled_deck(seed=None) -> list     # the 52 cards in random order, the same order for the same seed
format_log(events) -> list[str]
```

The events are plain tuples:

| Event | Meaning |
|---|---|
| `("start", names)` | The game begins with these players. |
| `("deal", name, card_text)` | One player receives one card. |
| `("hand", name, card_texts, category)` | One full hand is shown. |
| `("discard", name, category)` | One hand is thrown out. |
| `("winner", names)` | The result. Several names mean a tie, and no names mean no winner. |

`format_log` returns one line for each event, in the same order. An unknown kind of event raises ValueError. The tests expect the wording below. These sample lines do not come from one game, and the last three show the three forms of the result.

```text
Game starts: ana, bo
ana receives 5H
bo holds KD QC 9S (high_card)
di is discarded (high_card)
Winner: ana
Tie: ana, bo
No winner
```

A discard rule is a function that takes `(category, cards)` and returns True to throw the hand out. The bank asks for two of them, `discard_unless_pair` and `discard_below_pair`.

## Examples

The source shows no examples. All four are this bank's own.

**Example 1 (Part 1, full log):**

```text
players: ana, bo
draw order: 5H KD 5S QC 2D 9S

("start", ("ana", "bo"))
("deal", "ana", "5H")
("deal", "bo", "KD")
("deal", "ana", "5S")
("deal", "bo", "QC")
("deal", "ana", "2D")
("deal", "bo", "9S")
("hand", "ana", ("5H", "5S", "2D"), "pair")
("hand", "bo", ("KD", "QC", "9S"), "high_card")
("winner", ("ana",))
```

**Example 2 (Part 1 against Part 2):**

```text
ana: 2H 7H 9H
bo:  KD KS 3C
Part 1 winner: bo   (a pair beats a high card)
Part 2 winner: ana  (a flush beats a pair)
```

**Example 3 (Part 3, with the Part 2 order):**

```text
ana: AH 9H 3H   flush
bo:  8D 8S KC   pair
cy:  4S 4H 4D   three of a kind
di:  AS QD 7C   high card

no discard:           cy wins
discard_unless_pair:  ana, cy and di are discarded, so bo wins
discard_below_pair:   only di is discarded, so cy wins
```

**Example 4 (tie):**

```text
ana: 5S 5H 9D
bo:  5D 5C 9S
result: ana and bo share the win
```

## Constraints

- Each player gets exactly three cards.
- The ML screen fixes two players. The SWE screen allows 2 to n players.
- The source gives no limit on n. One 52-card deck serves at most 17 players.
- Coding screens usually last 55 to 60 minutes, and some SWE candidates get a second coding round after this one.

## Variants

All four come from the source.

- **Two players (ML screen):** There are exactly two players with three cards each. You do not need to generalize the player count or the hand size.
- **2 to n players (SWE screen):** The comparison rules matter more than the dealing. Print the winner and every hand.
- **Object-oriented framing:** Define `Player`, `Card` and `Game`, much like the monster battle question (o009). Emit an event list with the game start, each hand and the winner.
- **Interface version:** Implement `deal_card()` and `check_result()`, and log every event. The source does not state the parameters, the return types or the log format.

## Follow-ups

The source lists no follow-ups beyond Parts 2 and 3. These are this bank's own, for practice:

1. How would you add a straight?
2. How would the design change if discard meant "swap some cards for new ones"?
3. How would you support five-card hands?
4. How would you test a game that shuffles its deck?
5. How would you rank a very large number of hands?

## Assumptions

- **Ace:** The source does not say whether the deck has an Ace. This bank includes it as rank 14, above the King. `ace_high=False` makes it the lowest rank instead.
- **Deck:** The caller passes the deck in draw order, and index 0 is dealt first. The caller's list stays unchanged. A full deck has 52 cards and no jokers.
- **Repeated cards:** The game accepts them, because the source does not forbid several decks. A hand that fits two categories takes the stronger one in the current order.
- **Tie breaks:** Three of a kind compares its rank. A pair compares the rank of the pair first and then the third card. A flush or a high card compares the highest card, then the middle one, then the lowest. This also holds when such a hand repeats a rank. That can happen in a flush from several decks, or in a high-card hand when the order has no pair category.
- **Equal hands:** Suits never break a tie. All players with the best hand share the win, in seating order.
- **Pair:** A pair means exactly two cards of one rank, so three of a kind is not a pair.
- **No straight:** Three ranks in a row have no special value.
- **Discard:** The rule removes a whole hand, and nobody draws a new card. `discard_unless_pair` is the reported research version. `discard_below_pair` is this bank's second reading, and it throws out only high-card hands.
- **All hands discarded:** The round has no winner, and the winner event holds an empty tuple.
- **Log order:** All deals come first, then all hands, then all discards, then the result. Hands and discards follow seating order.
- **Repeated calls:** A second `check_result()` returns the same answer and logs nothing. `deal_card()` after the last card and `check_result()` before it raise RuntimeError.
- **Bad input:** An unknown rank or suit, a hand that does not have three cards, fewer than two players, a blank or repeated name, a deck that is too small, and a malformed category order all raise ValueError. A category order is malformed when it is empty, repeats a name, contains an unknown name or does not end with `high_card`.
