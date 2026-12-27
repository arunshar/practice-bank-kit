# s093: Interface for plug-in chess pieces

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer (reported as a Microsoft AI variant) | **Level:** not stated for this system (the design family also covers an SDE loop, Azure IC4, and Senior or Principal loops) | **Round:** onsite coding or phone screen (45 min) | **Reported month:** Nov 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Microsoft interview (Nov 2026). Only a one-line summary was available. It asks for piece movement rules behind a common interface. The class names, signatures, examples, limits and variants below are mine and follow the standard form of the problem. The month and the round belong to the whole object-oriented design family.

## Problem

Design an interface for the behavior of chess pieces, so that a new kind of piece can be plugged in. Every movement rule sits behind the same interface. The code that owns the board must not change when a new kind arrives.

Working code is expected, and a diagram alone is not enough. The interviewer looks at these points:

- where you draw the line between interfaces, abstract classes and concrete classes
- when you use inheritance and when you use composition
- whether each class has one job and depends on an interface, without a list of principle names
- how the design takes a new requirement that arrives in the middle of the round

The practice file uses this Python interface. A square is a pair `(row, col)`, counted from 0. White starts at the low rows and its pawns move toward higher rows.

- `Side` is `WHITE` or `BLACK`, and `side.other` is the opponent.
- `Piece(kind, side)` is a value. The kind is a name such as `"rook"`.
- `Board(rows=8, cols=8)` stores pieces. It has `contains`, `piece_at`, `place`, `remove`, `pieces` and `copy`.
- `MoveRule` is the common interface. `attacks(board, origin, side)` returns the squares that the piece threatens, whatever stands on them. `moves(board, origin, side)` returns the squares that it may move to.
- `StepRule(offsets)`, `SlideRule(directions, max_steps=None)`, `PawnRule()` and `CombinedRule(rules)` are the rules that ship with the library.
- `PieceCatalog` maps a kind to its rule through `register(kind, rule, royal=False)`, `rule_for(kind)` and `is_royal(kind)`.
- `standard_catalog()` returns a catalog with the six usual kinds. `standard_board()` returns the usual starting position.
- `piece_moves(board, catalog, origin)` returns the set of squares that the piece on `origin` may move to. It ignores turns and check.

## Examples

The source shows no examples. All of these are mine, and they use an 8 by 8 board.

**Example 1:** a rook with one friend and one enemy in its way.

```text
white rook (0, 0), white pawn (0, 3), black pawn (2, 0)
piece_moves from (0, 0) -> {(0, 1), (0, 2), (1, 0), (2, 0)}
```

**Example 2:** a knight in the starting position jumps over the pawns.

```text
piece_moves from (0, 1) -> {(2, 0), (2, 2)}
```

**Example 3:** a pawn threatens different squares from the ones it walks to.

```text
white pawn (1, 4), black knight (2, 5)
attacks -> {(2, 3), (2, 5)}
moves   -> {(2, 4), (3, 4), (2, 5)}
```

**Example 4:** a new kind that moves like a bishop or a knight is added without a change to the board code.

```text
catalog.register("archbishop", CombinedRule([bishop rule, knight rule]))
white archbishop (0, 0), white pawn (2, 2)
piece_moves from (0, 0) -> {(1, 1), (1, 2), (2, 1)}
```

## Constraints

The source gives no limits. These are mine:

- The board has at least 1 row and 1 column. The usual size is 8 by 8, and other sizes must work.
- A square holds at most one piece.
- A square outside the board, an empty origin, an unknown kind and a duplicate registration all raise `ValueError`.

## Variants

The source shows no variants for this system. These two are mine, and the practice file covers both:

1. **A piece from outside the library:** Someone else writes a new `MoveRule` class in their own file, and the library runs it unchanged. The test file does this with a cannon. A cannon slides like a rook to empty squares, but it captures only by jumping over exactly one piece.
2. **A game with turns and check:** `Game(board, catalog, to_move=Side.WHITE)` adds `piece_at`, `moves_from`, `move`, `in_check` and `status`. A move may not leave the mover's own royal piece under attack. `status()` returns `Status.ACTIVE`, `Status.CHECKMATE` or `Status.STALEMATE`.

## Follow-ups

The first two come from the source, which describes them for the whole design family. The rest are mine.

1. The interviewer adds a new requirement in the middle of the round. How does the design absorb it?
2. The prompt turns into a system design question. How do the classes become services?
3. Why is `MoveRule` an abstract class here, and when is a pure interface better?
4. Why does a queen not inherit from a rook and a bishop?
5. How would you add castling, en passant and promotion?
6. How do you protect the game from a faulty plug-in?
7. Should the game status be an enum or a set of state objects?

## Assumptions

- **Scope:** The base task covers movement and capture. Turns and check belong to variant 2. Castling, en passant and promotion are discussed in the follow-ups and are not coded.
- **Pawn on the last row:** It stays a pawn and has no moves, because promotion is out of scope.
- **Pawn double step:** A pawn may move two squares from its starting row when both squares are empty. The starting row is row 1 for White and row `rows - 2` for Black.
- **Blocking:** A sliding piece stops before a friend and stops on an enemy. A stepping piece ignores everything between its origin and its target.
- **Attacks and friends:** `attacks` includes a square that holds a friend, because the piece guards that friend. `moves` never includes such a square.
- **Standing still:** An offset or direction of `(0, 0)` raises `ValueError`, so no piece can stay in place as a move.
- **Empty rules:** A rule with no offsets, no directions or no parts raises `ValueError`. A `max_steps` below 1 also raises it.
- **Wrong rule type:** Registering an object that is not a `MoveRule` raises `TypeError`.
- **Faulty plug-in:** `piece_moves` raises `RuntimeError` when a rule returns a square off the board or a square that holds a friend. An attack off the board also raises it when the game looks for check.
- **Ownership:** A `Game` keeps its own copy of the board, so later changes to the caller's board have no effect.
- **Wrong moves in a game:** `moves_from` returns an empty set for an empty square and for an opponent's piece. `move` raises `ValueError` for any move that is not legal, and the game stays unchanged.
- **Royal pieces:** A side may have zero, one or several royal pieces. A side is in check when at least one of them is attacked. A side without a royal piece is never in check.
- **Starting position of a game:** The side that just moved may not be in check. Such a position raises `ValueError`.
- **No legal move:** The status is `CHECKMATE` when the side to move is in check and `STALEMATE` when it is not. A side with no pieces at all also counts as `STALEMATE`.
