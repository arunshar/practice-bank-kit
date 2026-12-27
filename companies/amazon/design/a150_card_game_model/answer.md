# a150: Card game object model, answer

**Core idea:** Cards, decks and hands are the same in most games, and the rules are different in every game. So put the shared parts in small plain classes and put each game behind one `GameRules` interface. A `Table` then runs any game, because it only asks the rules whose turn it is and which moves are legal.

**Plan for the round:** Assume that about 30 minutes remain after the behavioral part. Spend 4 minutes on questions, 5 on the class sketch, 14 on code, 4 on a dry run and 3 on one extension.

**Clarify:**

Ask these questions, and state the default if the interviewer leaves it to you.

| Question | Default used here | What it changes |
|---|---|---|
| Is this a playing card game or a payment card product? | Playing cards | The whole problem. Entry a157 covers payment cards. |
| Which game comes first? | Blackjack | The first rules class |
| Should the model support other games later? | Yes | The need for a rules interface |
| Is there one deck or several? | One fresh 52-card deck for each round | How the deck is built |
| Do players see each other's cards? | Only what the rules allow | The need for a `view` method |
| Is it local or online? | One process first | Locks, retries and storage |
| Is there betting? | Whole chips, settled at the end | The result type |

**Functional scope:** The model deals, checks turns, checks moves, runs the dealer, ends the round and reports the chip change for each seat.

**Out of scope at first:** Accounts, payments, matchmaking and the screen are left out.

**Scale:**

The base problem fits in one process, so the useful arithmetic checks correctness.

- **Deck size:** 4 suits times 13 ranks gives 52 cards.
- **Can one deck run out?** Count each ace as 1. The deck then holds 4 x (1 + 2 + ... + 9 + 10 + 10 + 10 + 10) = 4 x 85 = 340 points. A player hits only on 20 or less, so a player's hand ends at 30 points at most. The dealer draws on 16 or less and ends at 26 at most. Seven players and a dealer use at most 7 x 30 + 26 = 236 points, which is below 340. One deck is therefore always enough for 7 seats without splits.
- **Shuffle space:** 52! is about 8.07 x 10^67, which is about 2^225.6. A 32-bit seed can reach at most about 4.3 x 10^9 orders. A fair online game needs at least 226 bits of randomness, so it should use a secure random source.

The online follow-up needs traffic numbers. All of these inputs are assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Moves per second | 100,000 tables x 1 move every 5 s | 20,000 per second |
| Pushed updates | 20,000 x 5 seats | 100,000 per second |
| Event volume | 20,000 x 200 bytes | 4 MB per second |
| Event storage | 4 MB x 86,400 s | about 346 GB per day |
| Live state | 100,000 tables x 2 KB | about 200 MB |

The live state is small. The connections and the event log are the larger costs.

**API:**

```text
Deck.standard(rng) -> Deck              builds and shuffles 52 cards
Deck.draw() -> Card                     raises EmptyDeck
Table(rules, seats, deck)               deals the round
Table.play(seat, move, expected_version) -> new version
Table.view(seat) -> what this seat may see
Table.result() -> None while running, else {seat: score}

GameRules.setup(seats, deck) -> state
GameRules.current_seat(state) -> seat or None
GameRules.legal_moves(state, seat) -> set of moves
GameRules.apply(state, seat, move)
GameRules.result(state) -> None or {seat: score}
GameRules.view(state, seat) -> dict
```

`play` raises `StaleVersion`, `NotYourTurn` or `IllegalMove`. It runs every check before it changes any state, so a rejected move leaves the table as it was.

**Data model:**

| Class | Owns | Must always hold |
|---|---|---|
| `Card` | Suit and rank | It never changes, and it has no game value. |
| `Deck` | The undrawn cards | A drawn card leaves the deck. |
| `Move` | A kind and an optional card | It never changes, so it can go in a log. |
| `GameRules` | The rules of one game | It keeps no state for a round. |
| State class | Hands, turn and bets for one round | Only its own rules class changes it. |
| `Table` | The rules, the state, the version and the log | The version rises by one for each accepted move. |

**Card value:** The value of a card belongs to the rules. An ace is 1 or 11 in Blackjack and is the top card in the trick game. A `value` field on `Card` would be wrong for one of them.

**Card conservation:** The deck, the hands and the played cards together must equal the starting 52 cards after every move. This is the best single test for any card game.

**Architecture:**

```text
        caller (console, test, or network service)
                       |
                       | play(seat, move, version), view(seat)
                       v
                +-------------+        uses         +------------------+
                |    Table    |-------------------->|    GameRules     |
                | version,log |                     |   (interface)    |
                +-------------+                     +------------------+
                       | owns                          ^            ^
                       v                               |            |
                +-------------+                  +-----------+ +------------+
                | round state |<-----------------| Blackjack | | TrickGame  |
                +-------------+     changes      +-----------+ +------------+
                  |         |
                  v         v
              +------+  +-------+
              | Deck |  | hands |----> Card (suit, rank)
              +------+  +-------+
```

The round has three phases. Setup deals the cards, the playing phase accepts moves, and the finished phase accepts none. A Blackjack round can go straight from setup to finished when a natural ends it.

**Reference code:**

```python
from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Any, Optional

class Suit(Enum):
    CLUBS = "C"
    DIAMONDS = "D"
    HEARTS = "H"
    SPADES = "S"

Rank = IntEnum("Rank", "ACE TWO THREE FOUR FIVE SIX SEVEN "
                       "EIGHT NINE TEN JACK QUEEN KING")

@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

class EmptyDeck(Exception): pass
class IllegalMove(Exception): pass
class NotYourTurn(IllegalMove): pass
class StaleVersion(Exception): pass

class Deck:
    def __init__(self, draw_order: list[Card]):
        self._cards = list(reversed(draw_order))  # draw from the end in O(1)

    @classmethod
    def standard(cls, rng: random.Random) -> Deck:
        cards = [Card(r, s) for s in Suit for r in Rank]
        rng.shuffle(cards)                        # Fisher-Yates
        return cls(cards)

    def draw(self) -> Card:
        if not self._cards:
            raise EmptyDeck()
        return self._cards.pop()

    def __len__(self) -> int:
        return len(self._cards)

@dataclass(frozen=True)
class Move:
    kind: str
    card: Optional[Card] = None

class GameRules(ABC):
    @abstractmethod
    def setup(self, seats: list[str], deck: Deck) -> Any: ...
    @abstractmethod
    def current_seat(self, state) -> Optional[str]: ...
    @abstractmethod
    def legal_moves(self, state, seat: str) -> set[Move]: ...
    @abstractmethod
    def apply(self, state, seat: str, move: Move) -> None: ...
    @abstractmethod
    def result(self, state) -> Optional[dict[str, int]]: ...
    @abstractmethod
    def view(self, state, seat: str) -> dict: ...

class Table:
    def __init__(self, rules: GameRules, seats: list[str], deck: Deck):
        if not seats or len(set(seats)) != len(seats):
            raise ValueError("seats must be non-empty and unique")
        self._rules = rules
        self._state = rules.setup(list(seats), deck)
        self.version = 0
        self.log: list[tuple[str, Move]] = []

    def play(self, seat: str, move: Move, expected_version: int) -> int:
        if expected_version != self.version:
            raise StaleVersion()
        if self.result() is not None:
            raise IllegalMove("the round is over")
        if seat != self._rules.current_seat(self._state):
            raise NotYourTurn()
        if move not in self._rules.legal_moves(self._state, seat):
            raise IllegalMove(move.kind)
        self._rules.apply(self._state, seat, move)
        self.log.append((seat, move))
        self.version += 1
        return self.version

    def result(self) -> Optional[dict[str, int]]:
        return self._rules.result(self._state)

    def view(self, seat: str) -> dict:
        return self._rules.view(self._state, seat)

# ---------- Game 1: Blackjack ----------

HIT, STAND = Move("hit"), Move("stand")

def points(hand: list[Card]) -> int:
    total = sum(min(c.rank, 10) for c in hand)    # every ace counts as 1
    has_ace = any(c.rank == Rank.ACE for c in hand)
    return total + 10 if has_ace and total <= 11 else total

def is_natural(hand: list[Card]) -> bool:
    return len(hand) == 2 and points(hand) == 21

@dataclass
class BlackjackState:
    deck: Deck
    seats: list[str]
    hands: dict[str, list[Card]]
    dealer: list[Card]
    turn: int = 0
    finished: bool = False

class Blackjack(GameRules):
    def __init__(self, bets: dict[str, int]):
        if any(b <= 0 or b % 2 for b in bets.values()):
            raise ValueError("bets must be positive even chips")
        self._bets = dict(bets)

    def setup(self, seats, deck):
        if len(seats) > 7 or set(seats) != set(self._bets):
            raise ValueError("need 1 to 7 seats, each with a bet")
        s = BlackjackState(deck, seats, {p: [] for p in seats}, [])
        for _ in range(2):
            for p in seats:
                s.hands[p].append(deck.draw())
            s.dealer.append(deck.draw())
        if is_natural(s.dealer):
            s.finished = True
        else:
            self._advance(s)
        return s

    def current_seat(self, s):
        return None if s.finished else s.seats[s.turn]

    def legal_moves(self, s, seat):
        return {HIT, STAND} if seat == self.current_seat(s) else set()

    def apply(self, s, seat, move):
        if move == HIT:
            s.hands[seat].append(s.deck.draw())
        else:
            s.turn += 1
        self._advance(s)

    def _advance(self, s):
        # Skip each seat that has 21 or is bust, then let the dealer play.
        while s.turn < len(s.seats) and points(s.hands[s.seats[s.turn]]) >= 21:
            s.turn += 1
        if s.turn < len(s.seats):
            return
        contested = any(points(h) <= 21 and not is_natural(h)
                        for h in s.hands.values())
        while contested and points(s.dealer) < 17:
            s.dealer.append(s.deck.draw())
        s.finished = True

    def result(self, s):
        if not s.finished:
            return None
        return {p: self._payout(s.hands[p], s.dealer, self._bets[p])
                for p in s.seats}

    @staticmethod
    def _payout(hand, dealer, bet):
        if is_natural(hand):
            return 0 if is_natural(dealer) else bet * 3 // 2
        mine, theirs = points(hand), points(dealer)
        if mine > 21:
            return -bet
        if theirs > 21 or mine > theirs:
            return bet
        return 0 if mine == theirs else -bet

    def view(self, s, seat):
        dealer = s.dealer if s.finished else s.dealer[:1]  # hide the hole card
        return {"hands": {p: tuple(h) for p, h in s.hands.items()},
                "dealer": tuple(dealer), "turn": self.current_seat(s)}

# ---------- Game 2: a small trick-taking game ----------

@dataclass
class TrickState:
    hands: dict[str, list[Card]]
    order: list[str]                              # play order in this trick
    trick: list[tuple[str, Card]]
    won: dict[str, int]

class TrickGame(GameRules):
    def __init__(self, hand_size: int = 5):
        if hand_size < 1:
            raise ValueError("hand_size must be at least 1")
        self._hand_size = hand_size

    def setup(self, seats, deck):
        if len(seats) < 2 or len(seats) * self._hand_size > len(deck):
            raise ValueError("bad number of seats")
        hands = {p: [] for p in seats}
        for _ in range(self._hand_size):
            for p in seats:
                hands[p].append(deck.draw())
        return TrickState(hands, seats, [], {p: 0 for p in seats})

    def current_seat(self, s):
        return s.order[len(s.trick)] if any(s.hands.values()) else None

    def legal_moves(self, s, seat):
        if seat != self.current_seat(s):
            return set()
        hand = s.hands[seat]
        if s.trick:
            led = s.trick[0][1].suit
            hand = [c for c in hand if c.suit == led] or hand
        return {Move("play", c) for c in hand}

    def apply(self, s, seat, move):
        s.hands[seat].remove(move.card)
        s.trick.append((seat, move.card))
        if len(s.trick) < len(s.order):
            return
        led = s.trick[0][1].suit
        strength = lambda c: 14 if c.rank == Rank.ACE else int(c.rank)
        winner = max((t for t in s.trick if t[1].suit == led),
                     key=lambda t: strength(t[1]))[0]
        s.won[winner] += 1
        i = s.order.index(winner)
        s.order = s.order[i:] + s.order[:i]       # the winner leads next
        s.trick = []

    def result(self, s):
        return dict(s.won) if not any(s.hands.values()) else None

    def view(self, s, seat):
        return {"hand": tuple(s.hands[seat]), "trick": tuple(s.trick),
                "sizes": {p: len(h) for p, h in s.hands.items()},
                "won": dict(s.won), "turn": self.current_seat(s)}
```

**Dry run of Example 1:** The draw order is 10S, 9H, 6D, 8C, 5H.

| Step | ana | Dealer | Version | Turn |
|---|---|---|---|---|
| Deal | 10S 6D = 16 | 9H 8C = 17 | 0 | ana |
| `play(ana, hit, 0)` | 10S 6D 5H = 21 | 17 | 1 | none, because 21 ends her turn |
| Dealer | 21 | stands on 17 | 1 | finished |
| Result | +10 | | | |

**Complexity:** Building and shuffling a deck of n cards takes O(n) time. A draw takes O(1). A Blackjack move takes time in the size of the hands on the table. A trick move takes O(h) for a hand of h cards.

**Deep dives:**

1. **Rules by composition:** One option is a base `Game` class with a subclass for each game that also holds the state. The interface used here keeps the rules apart from the round state. The table code is shared, and the rules can be tested with a hand-built state. The cost is one more class per game.

2. **One source of truth for legal moves:** `legal_moves` answers three needs. The table uses it to check a move, the screen uses it to enable buttons, and a computer player uses it to choose. If the check lived inside `apply`, the screen would need a second copy of the rules.

3. **Fair shuffle:** Walk from the last card to the first, and swap each card with a random card at or before its position. All n! orders are then equally likely if the random source is good. A common bug swaps every position with any position. For 3 cards that gives 3^3 = 27 equally likely paths onto 6 orders. Since 27 is not divisible by 6, some orders must be more likely than others.

4. **Injected randomness:** The deck takes its random source as an argument. Tests pass `random.Random(7)` and get the same deck each time. An online game passes `random.SystemRandom()`, which draws from the operating system. Python's default generator can be predicted from enough outputs, so it must not deal real money games.

5. **Hidden information:** The server sends `view(seat)` and never sends the state. The dealer's second card and the order of the deck stay out of every message. Hiding them only on the screen would let a player read them from the network traffic.

6. **Soft aces:** `points` counts every ace as 1 and then adds 10 at most once. Two aces counted as 11 make 22, so a second upgrade can never help. This avoids trying each combination of ace values.

**Trade-offs:**

| Choice | Gain | Cost | When to change it |
|---|---|---|---|
| Rules interface | A new game adds one rules class and its state | Extra indirection for one game | Drop it if the interviewer wants one game only |
| Changing the state in place | Short code | Undo needs a copy or a replay | Use immutable states for a search-based computer player |
| Generic `Move` with a kind | The table and the log need no change for new games | The type checker catches fewer mistakes | Use one move type per game in a large codebase |
| Hand as a plain list | Little code | Hand logic sits in functions | Add a `Hand` class when a hand gets its own bet, as in a split |
| Result as a number per seat | One result type for all games | It cannot explain why a seat won | Add a reason field for the screen |

**Failure modes and monitoring:**

| Failure | Effect | Defense |
|---|---|---|
| A player double-clicks hit | Two cards are drawn | The second call has an old version and raises `StaleVersion`. |
| A player acts out of turn | The round is corrupted | The table checks the seat before it changes the state. |
| The deck runs out in the middle of a move | The round cannot finish | The points bound above rules it out. The trick game checks the deck size at setup. |
| A card is duplicated or lost | The game is unfair | A test checks card conservation after every move. |
| Rules code raises inside `apply` | The state may be half changed | Work on a copy and swap it in on success, or rebuild from the log. |
| A player leaves an online game | The table waits forever | A turn timer plays a default move, such as stand. |

**Tests to name in the room:** Test hand points with one, two and four aces. Test naturals on both sides, a tie, a player bust and a dealer bust. Then play many random rounds with legal moves only, and check that every round ends and that no card is lost.

**Online metrics:** Track move latency, the rate of rejected moves by reason, rounds that never finish, and reconnects. In Blackjack, also compare the long-run payout rate with the expected value, because a drift can reveal a rules bug or cheating.

**Follow-ups:**

The source reports no follow-ups. These are short answers to the practice list in the question file.

1. **Second game:** `TrickGame` above adds one rules class and one state class. `Card`, `Deck`, `Move` and `Table` do not change.

2. **Several decks, jokers or custom cards:** Several decks need only a longer card list. Two equal cards are then legal, so compare counts of cards when you check conservation. For a game with its own card set, make `Deck` generic over the card type, because `Deck` never reads the suit or the rank.

3. **Shuffle test:** Shuffle a 3-card deck 60,000 times and expect about 10,000 of each of the 6 orders. Use a chi-square test with 5 degrees of freedom and a fixed seed, so that the test never fails at random.

4. **Hidden cards:** `view` already handles this. Add a test that no hidden card appears in any seat's view.

5. **Split and double down:** A split gives one seat two hands with their own bets. Add a `Hand` class with cards, a bet and a status, and let the turn point to a hand. Double down is a new move that is legal only with two cards. The points bound must also be worked out again, because splits add hands.

6. **Poker betting:** Add a `BettingRound` object that holds the pot, the current bet and the seats still in. Its moves are fold, call and raise, so `Move` needs an amount field. All-in players create side pots. A separate `HandRanker` compares five-card hands.

7. **Computer players:** Give a `Strategy` interface one method, `choose(view, legal_moves)`. It receives the view, so it cannot cheat. It has the same access as a person.

8. **Online play:** Give each table one owner process that handles its moves in order.

   ```text
   client <-> gateway (WebSocket) -> table owner, chosen by table_id
                                        |  append the move, then reply
                                        v
                                   event log -> snapshots, wallet, analytics
   ```

   - The client sends a request ID with each move. The owner stores the ID with its result, so a retry gets the first answer back.
   - The log append is conditional on the next version number. An old owner that wakes up after a failover then fails to write.
   - A new owner loads the last snapshot and replays the later moves.
   - The wallet applies each result once, with the round ID as its key.

9. **Replay:** Save the starting deck order, the seat order, the bets, the rules version and the move log. The rules use no other randomness, so a replay always gives the same round. Keep the deck order private until the round ends. To prove that the deck was not changed, publish a hash of the deck order plus a long random salt before the deal, and reveal both afterward.

**What a strong answer shows at each level:**

The source does not state a level. These bars are this bank's judgment.

- **SDE I (L4):** The candidate asks which game to build. The classes are clear, the ace logic is right, and one round works in a dry run.
- **SDE II (L5):** The rules are separate from the shared parts. The candidate checks a move before changing any state, injects the random source, and adds a second game without rewriting the first.
- **Senior SDE (L6):** The candidate names the invariants, such as card conservation and deck exhaustion, without a prompt. The candidate also handles hidden information and retries, explains the move to an online service, and says which parts of the design are too much for one game.

**Common mistakes:**

- The candidate designs a full online platform before one round works.
- The candidate stores a Blackjack value on the card.
- The candidate writes one large `Game` class that shuffles, scores, prints and handles money.
- The candidate creates a class for each suit or each rank.
