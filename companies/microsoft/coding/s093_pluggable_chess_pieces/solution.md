# s093 solution: Interface for plug-in chess pieces

**Clarifying questions:**

- Do you want movement rules only, or a full game with turns, check and checkmate?
- Are plug-ins trusted code from our own team, or code from other people?
- Must the board support sizes other than 8 by 8?
- Do rules need the move history? Castling and en passant do, and the simple rules do not.
- Should I optimize for clear extension or for engine speed? A chess engine would use a different data layout.

**Brute force:** The first version that most people write is one function with a branch per kind. For each of the $R \cdot C$ target squares it asks "can this kind go there?" and walks the line to look for blockers. One query costs $O(R \cdot C \cdot \max(R, C))$ for a sliding piece. The larger problem is the design. Every new kind edits the same function, and two people cannot add pieces independently.

**Optimal approach:** Split the code by reason to change.

1. `Board` knows which piece stands where. It knows no movement rule.
2. `Piece` is a small immutable value with a kind and a side. It is easy to store and to send.
3. `MoveRule` is the plug-in interface. It reads the board and returns squares.
4. `PieceCatalog` connects a kind with its rule. It is the only place that a new kind touches.
5. `Game` owns the board and applies turns and check. It talks only to the interface.

The key insight is that a rule must answer two questions. One is "where may this piece move?" and the other is "which squares does it threaten?". The answers differ for a pawn, which walks straight and captures diagonally. A king may not step onto an empty square that a pawn threatens, although the pawn cannot move there now. With only `moves` in the interface, the check logic would need a special case for pawns, and then the pieces would no longer be plug-ins.

`attacks` is abstract, so every rule must write it. `moves` has a default body: take the threatened squares and drop those that hold a friend. This default is right for five of the six usual kinds, and `PawnRule` overrides it.

The five kinds other than the pawn need no class of their own. They are data passed to two rules. A knight is a `StepRule` with eight offsets, and a rook is a `SlideRule` with four directions. `CombinedRule` joins existing rules, so an archbishop takes one line.

**Why it is optimal:** A slide looks at each threatened square once and at no more than one extra square per direction, which is the one off the board. Its work is therefore $O(k + d)$ for $k$ returned squares and $d$ directions. Any method that lists the answer must write $k$ squares, so the only possible saving is the small $d$ term. For the design, the test is what a new kind changes. Here it adds one rule and one `register` call, and it edits no existing class. The cannon in the test file shows this, because its class lives outside the library.

**Complexity:** Let $P$ be the number of pieces and $T$ the largest number of squares that one rule inspects. For the usual kinds, $T$ is $O(R + C)$.

| Operation | Time | Extra space |
|---|---|---|
| `piece_moves` | $O(T)$ | $O(T)$ |
| `in_check` | $O(P \log P + P \cdot T)$ | $O(P + T)$ |
| `moves_from` | $O(T \cdot (P \log P + P \cdot T))$ | $O(P + T)$ |
| `status` | $O(P)$ calls to `moves_from` in the worst case | $O(P + T)$ |

The $P \log P$ term comes from the sorted list that `pieces` returns. The order makes results repeatable, and a faster version would drop it.

**Variants:**

1. **A piece from outside the library:** The cannon overrides both methods. It walks along empty lines, and it threatens the squares behind the first piece on each line. It works in `piece_moves` and in the check logic without a change to either.
2. **A game with turns and check:** For each candidate target, `moves_from` copies the board, plays the move on the copy, and asks whether a royal piece of the mover is attacked. This one filter handles pins, king moves into danger and replies to a check. A mate is then "no legal move and in check", and a stalemate is "no legal move and not in check".

The tests compare the rules and the game with an independent brute force on random boards. They also count the lines of play from the starting position. The published counts are 20, 400 and 8902 for one, two and three moves, and the code gives the same numbers.

**Follow-ups:**

1. **A new requirement in the middle of the round:** I first name the class that owns the changed fact. A new kind goes into the catalog. A new board size goes into `Board`. A new winning condition goes into `Game`. If the change fits none of them, I say so and change the interface openly.
2. **The prompt turns into system design:** The boundaries carry over. A stateless rules library checks moves. A game service owns each game and is its only writer. It stores the list of moves, and the board can be rebuilt from that list. Each request carries the game id and the expected move number, so a retry or a stale client cannot play twice. A notification service pushes accepted moves to both players. Plug-in rule sets need a version, and a game keeps the version with which it started.
3. **Abstract class or pure interface:** An interface is a contract without state. An abstract class can also share code. I use an abstract class because `moves` has a useful default. When implementers already have a base class, a pure interface is better in C# or Java, because a class there can extend only one base class. In Python, `typing.Protocol` gives the same contract without inheritance.
4. **Why a queen does not inherit from a rook and a bishop:** A queen can move like both, but no code needs to treat her as a rook. Inheritance would also bring the diamond problem, and C# and Java do not allow two base classes. Composition says the same thing with data, and it works for any mix of rules.
5. **Castling, en passant and promotion:** These moves change more than one square or depend on history. I would let `moves` return `Move` objects in place of squares. A `Move` holds a list of effects, such as "remove the pawn on this square" or "place a queen here". Rules would receive a read-only `Position` with the board, the last move and the castling rights. `Game` would change too. `_apply` would run the effects, `move` would accept a `Move`, and the legality filter would need one more test, because castling is also illegal when the king is in check or crosses an attacked square. I would make this change early if the interviewer says that full rules are in scope.
6. **A faulty plug-in:** The host checks what the rule returns. A square off the board or a capture of a friend raises an error that names the kind. The host cannot detect every fault. A rule whose `attacks` misses a capture that its `moves` allows would break check detection, so I would ship a small contract test for plug-in authors. A Python rule could also change the board that it receives. For untrusted code I would pass a read-only view and run it in a separate process with a time limit.
7. **Enum or state objects for the status:** An enum is enough here. The status is computed from the position, and no behavior differs between the values. State objects with a `transition()` method are useful when each state accepts different actions. A game with draw offers, clocks and pauses would be such a case.

**Pitfalls:**

- One class per piece in a deep tree looks natural, but most of those classes differ only in data.
- An interface with only `moves` fails as soon as check arrives.
- `attacks` must include squares that hold a friend. Without them a king could take a guarded piece.
- A rule must not call the legal-move logic, because that logic calls the rules, and the recursion would not end.
- `Board` stores pieces in a dictionary, so it must check every square, or an off-board square would pass as an empty one. In a version that uses lists, a negative index would silently read from the end of a row.
- A shared board has no clear owner. `Game` copies the board that it receives.
- A fixed row such as 6 for black pawns breaks on other board sizes.

**Advice from the source:**

- **Code:** The interviewer expects movement rules that run, and a Senior or Principal title does not remove the coding.
- **Weak answers:** They use a deep tree of piece classes, let many classes change one board, or never show an interface.
- **Principal level:** Praise during the round does not mean that the code is free of small bugs. State the design, the invariants and the test plan on your own.
- **Boundaries:** The prompt can move to system design, so choose classes that could become services. Keep the model small, because more code follows.
- **Practice:** Rehearse abstract class against interface in your own language, and keep state objects with a `transition()` method ready.
- **Gap:** The source also names a six-step framework, but its steps were not available, so they are not recorded here.

**How to say it in the interview:**

1. "I will confirm the scope first. I will build the movement rules behind an interface, and I will leave room for check."
2. "The board stores pieces, a rule computes squares, and a catalog connects the two. A new piece adds a rule and one line in the catalog."
3. "The interface has two methods, because a pawn threatens squares that it cannot walk to."
4. "Most pieces are data. A step rule and a slide rule cover five kinds, and the pawn overrides one method."
5. "I will test blockers, captures, the edge of the board and one piece that I write outside the library."
6. "If you want a full game, I add a class that owns the board and removes every move that leaves the king attacked."

**The interface in C#:** The source says that languages with strong interface support are easier in this round than Python or Go, and it names Java, Kotlin, C# and TypeScript. This sketch shows the same boundary. I did not compile or run it.

```csharp
public enum Side { White, Black }
public readonly record struct Square(int Row, int Col);
public sealed record Piece(string Kind, Side Side);

public interface IBoardView            // read-only, so a rule cannot change it
{
    int Rows { get; }
    int Cols { get; }
    bool Contains(Square square);
    Piece? PieceAt(Square square);
}

public interface IMoveRule
{
    IReadOnlySet<Square> Attacks(IBoardView board, Square origin, Side side);
    IReadOnlySet<Square> Moves(IBoardView board, Square origin, Side side);
}

public abstract class CaptureWhereYouMove : IMoveRule
{
    public abstract IReadOnlySet<Square> Attacks(IBoardView board, Square origin, Side side);

    public virtual IReadOnlySet<Square> Moves(IBoardView board, Square origin, Side side) =>
        Attacks(board, origin, side)
            .Where(square => board.PieceAt(square)?.Side != side)
            .ToHashSet();
}
```
