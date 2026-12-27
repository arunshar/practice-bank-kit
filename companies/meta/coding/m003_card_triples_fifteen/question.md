# m003: Card game: clear the deck with triples that sum to 15

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE, MLE | **Level:** E5 in one report, otherwise not stated | **Round:** onsite AI-enabled coding, 60 minutes | **Reported month:** May, Sep and Oct 2026 | **Mentions:** 9 | **Difficulty:** medium

**Source:** a reported Meta interview (May, Sep and Oct 2026). The source gives the rules and the four parts as a summary. It shows no starter code, no exact interface and no test files. The interface and the broken method below are my reconstruction. The May 2026 report names only a card deck problem, so its match to this game is likely and not confirmed.

## Problem

A deck has 36 different cards. There are four suits, and each suit holds the values 1 to 9. The deck is shuffled, and the first 16 cards go face up on the table.

In each round the player takes three different table cards whose values sum to 15. This earns 15 points. The game then deals three cards from the rest of the deck to the table, as long as cards remain. The game ends when no three table cards sum to 15. A perfect game takes all 36 cards in 12 triples and scores 180 points.

The player knows the full contents of the deck, so the player can work out which cards are still undealt. The player does not know the order in which they will arrive.

A card is `Card(value, suit)`, with values 1 to 9 and suits 0 to 3. A strategy is a function `strategy(table, undealt)` that returns three table cards, or `None` when no triple exists. The game passes `undealt` in sorted order.

**Part 1, repair the draw method:** `CardGame(deck_order, table_size=16)` deals from the front of `deck_order`. It has the properties `table`, `undealt` and `score`, and the methods `draw_cards`, `is_over` and `is_perfect`. One unit test fails on this version of the method:

```python
def draw_cards(self, cards):
    if len(cards) != 3:
        raise ValueError("a draw takes exactly three cards")
    if sum(card.value for card in cards) != 15:
        raise ValueError("the drawn cards must sum to 15")
    self._table = [card for card in self._table if card not in cards]
    self._table += self._stock[:3]
    self._stock = self._stock[3:]
    self._score += 15
```

The failing test draws a card that is not on the table and expects an error. Find the missing checks and repair the method. A rejected draw must change nothing.

**Part 2, write a naive strategy:** `find_triple(cards)` returns any three different cards that sum to 15, or `None`. `naive_strategy(table, undealt)` uses it and looks at the current round only.

**Part 3, measure a strategy:** `shuffled_decks(num_games, seed)` builds the decks. `play_game(deck_order, strategy, table_size=16)` plays one game to the end and returns it. `evaluate_strategy(strategy, num_games, seed, table_size=16)` returns a `Report` with the number of games, the perfect games, the total score, the perfect rate and the average score.

**Part 4, do better:** `improved_strategy(table, undealt)` must raise the perfect-game rate over whole games. Write your own benchmark on more than 1,000 games to prove it. The tests in this bank ask for at least 99.9% perfect games on 2,000 seeded games. They also ask for the highest possible score from any position in which the deck is already empty.

## Examples

These two facts come from the source:

- Three 5s of different suits form a valid triple, because $5 + 5 + 5 = 15$.
- A perfect game scores $12 \times 15 = 180$.

The examples below are mine:

| Situation | Result |
|---|---|
| The table is 1, 5, 2 and the next deck card is 9. The player draws 1, 5, 9. | `ValueError`, because the 9 is not on the table |
| The player passes the same 5 three times. | `ValueError` |
| The table holds one 3 and one 9. | No triple, because one 3 cannot count twice |
| The deck order is 1, 5, 9, 2, 8 with a table of 3. The player draws 1, 5, 9. | The score is 15, the table becomes 2, 8, and the game is over but not perfect |
| The deck order is 8, 5, 4, 3, 2, 1, 7, 9, 6 with a table of 6. | Drawing 2, 5, 8 first ends the game with 15 points. Drawing 3, 4, 8 first can reach 45 points |

## Constraints

- The full game has 36 cards and a table of 16. The code must also accept shorter decks, which make tests easy to check by hand.
- The common simulation size is 100 games. The benchmark must handle more than 1,000 games.
- One report says that interview sandboxes at large companies often have about 1.5 cores and 2 GB of memory. So aim for a few milliseconds per game on one thread.

## Variants

- **Table of 15 cards (from the source):** A minority of reports recall 15 starting cards. The table size is a parameter, so both versions run.
- **Known deal order (mine):** The source says that the player can inspect the whole deck, and it advises you to confirm what that shows. Suppose that it shows the order. `best_plan_known_order(deck_order, table_size=16)` returns a list of draws that earns the highest score for that order.

## Follow-ups

1. Write benchmark tests on more than 1,000 games, because the interviewer may not supply any (from the source).
2. Can any strategy guarantee a perfect game every time (from the source)? As a coded part, `count_dead_starts(table_size=16)` returns how many starting tables hold no triple at all (my addition).
3. Why is simulation a fair way to judge a strategy (from the source)?
4. How do you compare two strategies when both are nearly perfect (mine)?
5. How far is your strategy from the best possible one (mine)?
6. What changes if the deck, the target sum or the size of a group grows (mine)?

## Assumptions

1. The four suits give four copies of each value. One report states only 36 cards with values 1 to 9, and two others state the four suits.
2. The start has 16 table cards by default.
3. The strategy sees which cards are undealt, and it does not see their order.
4. Each deal adds three cards, or all the remaining cards when fewer than three are left. With 16 starting cards, the last deal has only two cards.
5. The game ends at the first table with no triple, even if the deck still holds cards. No extra cards are dealt to rescue the player.
6. A sum must equal 15 exactly. Sums of 14 and 16 do not count.
7. Two cards with the same value and different suits are different cards. One card cannot be used twice in a draw.
8. Any valid triple is accepted in Part 2. The choice among ties is free in every part, so the tests check scores and validity.
9. A player cannot pass. A strategy that returns `None` or an illegal draw while a triple exists causes a `ValueError`.
10. A deck is a non-empty list of different valid cards, and the table size is from 1 to the number of cards. Bad values, bad suits, repeated cards and bad sizes raise `ValueError`.
11. A game is perfect when every card of its deck is taken. This definition also covers short decks.
12. The number of simulated games is at least 1, and the same seed gives the same decks.
