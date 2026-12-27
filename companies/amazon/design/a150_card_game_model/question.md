# a150: Card game object model

**Kind:** system-design | **Topic:** ML system design | **Roles:** full-time Software Engineer in the interview report, untagged in the trend guide | **Level:** not stated | **Round:** onsite round 2, shared with behavioral questions and general Q&A | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Amazon interview (Aug 2026). The difficulty is untagged.

**Detail level:** The source is thin. The trend guide gives a short title about card game object design and two keywords, which are object-oriented design and card game. The interview report says only that the round asked for the object-oriented design of a card system. Both are dated Aug 2026, and the match between them is an inference.

## Problem

Design the classes for a card game. The interviewer names no game and gives no rules, so you must ask which game to build and how far the model should stretch.

This bank uses the standard form of the exercise:

1. Model a card, a deck, a hand and a player.
2. Model one round of a real game from the first deal to the final result.
3. Enforce turn order and reject illegal moves.
4. Keep the rules of the game apart from the shared parts, so that a second game can reuse the card, the deck and the hand.
5. Write the main classes and dry-run one round by hand.

The reported fact is the topic alone. The five steps above are this bank's reading of it.

## Examples

The source shows no examples. The two rounds below are for private practice and use Blackjack. The deck is listed in draw order, and one card goes to each seat and then to the dealer, twice.

```text
Example 1: the player wins after one hit
Seat: ana, bet 10
Draw order: 10S, 9H, 6D, 8C, 5H
Deal: ana = 10S 6D (16), dealer = 9H 8C (17)
Move: ana hits and draws 5H (21), so her turn ends
Dealer: stands on 17
Result: ana +10
```

```text
Example 2: a natural pays 3 to 2
Seat: ana, bet 10
Draw order: AS, 9H, KD, 8C
Deal: ana = AS KD (21 with two cards), dealer = 9H 8C (17)
Result: ana +15, with no move made
```

## Constraints

- The source states no constraints.
- Onsite rounds last about 55 minutes and open with behavioral questions, so plan for 25 to 35 minutes of design.
- Assume that no code runs. Write on a whiteboard or in a plain editor, and trace the code by hand.
- Object-oriented rounds at Amazon often add requirements one at a time, so the first model must be easy to extend.

## Variants

The source shows no variants. These readings are worth preparing:

- **Payment card reading:** The words "card system" could mean a credit or gift card product. Entry a157 covers that design, and one opening question settles which one is meant.
- **Generic deck only:** The interviewer may want only the card, the deck, the shuffle and the deal.
- **Named game:** The interviewer may name Blackjack, poker, a trick-taking game, or a shedding game with special cards.

## Follow-ups

The source shows no follow-ups. These practice follow-ups match the way that object-oriented rounds grow:

1. Add a second game with different rules, and change no shared class.
2. Support several decks, jokers or a custom card set.
3. Shuffle fairly, and explain how you would test the shuffle.
4. Hide each player's cards from the other players.
5. Add split and double down to Blackjack.
6. Add betting rounds as in poker.
7. Add computer players.
8. Let players join over a network, and handle retries, disconnects and timeouts.
9. Replay a finished round to settle a dispute.

## Assumptions

1. **Meaning of card:** The card is a playing card, because the trend guide says card game.
2. **First game:** Blackjack is the first game, because its rules are short and well known.
3. **Second game:** A small trick-taking game proves that the model extends. Players must follow the led suit when they can.
4. **Deck:** One round uses one fresh 52-card deck with no jokers.
5. **Table size:** Blackjack seats 1 to 7 players against one automatic dealer.
6. **Blackjack moves:** Hit and stand are the base moves. Split, double down and insurance are follow-ups.
7. **Dealer rule:** The dealer draws below 17 and stands on every 17, including a soft 17.
8. **Payouts:** A win pays 1 to 1, a tie returns the bet, and a natural pays 3 to 2. Bets are positive even whole chips, so a 3 to 2 payout has no fraction.
9. **Dealer natural:** The round ends at once when the dealer has a natural.
10. **Runtime:** The base design runs in one process with one thread per table. The network version is a follow-up.
11. **Money:** The model returns chip changes. A separate wallet would apply them.
