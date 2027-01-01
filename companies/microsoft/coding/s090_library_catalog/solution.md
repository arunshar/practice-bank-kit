# s090: Library catalog class design, solution

**Clarifying questions:**

- Is a hold on a title or on one physical copy? I assume a title, and any copy satisfies it.
- How long is a loan, and how long does a reserved copy wait? I assume 14 days and 3 days, and I keep both as settings.
- What happens when a loan is late? I assume a daily fine with a cap, and no new checkouts until the late item is back.
- May I pass the current day into each call? This keeps the code deterministic and easy to test.
- Is one thread enough for the first version? I say yes, and I discuss concurrency at the end.

**Brute force:** Keep one list of copies and one list of holds. Each call scans both lists to find a free copy, the next waiting member and the expired reservations. With $C$ copies and $H$ holds, a call costs $O(C + H)$ even when no deadline has passed. A daily job must also run once for each day that passes. The test file uses this version as its reference.

**Optimal approach:** The key insight is that a title and a copy are different things. Members want a title, but the library lends a copy. Holds therefore belong to the title, and loans belong to the copy.

The classes follow from that split:

| Class | Its one job |
|---|---|
| `Title` | Describes a work. It never changes. |
| `Copy` | Guards the state of one physical item through `transition()`. |
| `Loan`, `ReturnReceipt`, `ReadyNotice` | Carry results. They never change, so they are safe to hand out. |
| `LoanPolicy` | Is the interface for the rules of one item kind: due day, fine and renewals. |
| `StandardPolicy`, `ReferencePolicy` | Implement that interface. |
| `_Shelf` | Groups the free copies and the waiting members of one title. |
| `LibraryCatalog` | Owns all the shared state, and is the only class that changes it. |

An item kind is a policy object that a title uses. It is not a subclass such as `DvdCopy`. A copy of a DVD behaves like a copy of a book, and only its rules differ. This is why composition fits here and a deep class tree does not.

The states of a copy have these legal moves:

| From | To |
|---|---|
| available | on loan, reserved |
| on loan | available, reserved |
| reserved | on loan, available, reserved for the next member |

One invariant keeps the logic short: **a title never has a free copy and a waiting member at the same time.** Every event that frees a copy goes through `_release`, which serves the line first. The events are a return, a cancelled reservation and an expired reservation. A new copy follows the same rule in `add_copy`.

Deadlines need no daily job. Every timed call first runs `_advance(today)`, which pops passed deadlines from two heaps, one for pickups and one for due days. An entry may be stale because the member already came, so the code compares it with the current record before it acts. When a reservation ends, the next window starts on the day after the last pickup day. It does not start on the day of the call. One long gap can therefore end several windows in a row, as example 2 shows.

**Why it is optimal:** The lowest-id rule forces some ordering work. Suppose that $n$ copies are added in any order, and $n$ different members then check them out. The ids come out sorted. Any method that learns the order only by comparing ids needs $\Omega(n \log n)$ comparisons for this, so the cost is $\Omega(\log n)$ per call on average. The heap of free copies matches that bound. If any free copy is acceptable, a plain stack gives $O(1)$ for this step.

**Complexity:** Let $C$ be the copies of one title, $D$ the entries in the deadline heaps, $M$ the loan limit per member and $W$ the members waiting for one title.

| Operation | Time |
|---|---|
| `checkout` | $O(M + \log C + \log D)$ |
| `return_copy`, `cancel_hold`, `add_copy` | $O(\log C + \log D)$ |
| `place_hold` | $O(M + \log C + \log D)$ |
| `renew` | $O(\log D)$ |
| `overdue_loans` with $k$ results | $O(k \log k)$ |
| `hold_position` | $O(W)$ while waiting, $O(1)$ when reserved |
| `search` | One pass over all titles, then $O(k \log k)$ to sort $k$ matches |

The timed rows also pay for the deadlines that passed since the last call. Each heap entry is pushed once and popped once, so that work is $O(\log C + \log D)$ per entry when it is spread over the calls that created the entries. The space is linear in the titles, copies, members and holds, plus the heap entries whose deadline has not passed and the notices that nobody has read.

**Variants:**

- **Item kinds:** Pass `{"dvd": StandardPolicy(7, 100, 300, 0), "reference": ReferencePolicy()}`. No line of `LibraryCatalog` changes. `ReferencePolicy.due_day` returns `None`, which the interface allows, so the catalog can refuse the loan without checking for a concrete class.
- **Renewal:** `renew` replaces the immutable loan with a new one and pushes a second due-day entry. The old entry no longer matches the loan, so it is ignored when it is popped.
- **Spoken fundamentals round:** Prepare two sentences for each term.
  - An interface states what a type can do, and a class can implement several. An abstract class can also hold shared fields and code, and in Java and C# a class extends only one.
  - Polymorphism means that the call `policy.fine_cents(...)` runs the version of the actual object. Compilers usually do this with a table of function pointers per class, so each object stores one pointer and each call pays an indirect jump and often loses inlining.
  - An operation is idempotent when running it twice leaves the same state as running it once.

**Follow-ups:**

1. **A new requirement in the round:** I first say which class owns the change. A new fine rule or loan length is a new `LoanPolicy`. A lost copy is one new `CopyState`, new rows in the move table and one new catalog method. A priority line for teachers needs a stored role for each member and a different waiting structure inside `_Shelf`, and the catalog lines that use that structure change with it. If a change touches many classes, I say so and explain the trade.
2. **System design:** The boundaries already match likely services. Title and search become a read-heavy catalog service with a search index. Copies, loans and holds stay together in one lending service, because one transaction must cover a return and the next reservation. Fines and notifications become consumers of lending events. I partition lending data by title, so the line and the copies of a title live together. The limit per member then crosses partitions, so I keep a member record with a conditional counter and accept the extra step.
3. **Two checkouts of the last copy:** In one process, one lock around each public method is correct and simple. A lock per title is faster, but the member limit then needs a member lock and a fixed lock order. In a database, I run `UPDATE copies SET state = 'on_loan' WHERE copy_id = ? AND state = 'available'` and check that one row changed. A partial unique index on active loans by `copy_id` is a second guard.
4. **A retried checkout:** The client sends a request id. The service stores that id with the result in the same transaction as the loan, and a repeated id returns the stored result. Without it, the retry here is refused because the member already has the title. That is safe, but it is confusing for the client.
5. **The message service is down:** The catalog never calls it. It records a `ReadyNotice` in the same step as the reservation, and a separate worker drains the notices and sends them. In production the notices are rows in an outbox table, and the worker marks a row only after a successful send. A member may then get a rare duplicate message. The in-memory `drain_notices` removes notices when it returns them, so its caller must keep them until they are sent.
6. **State objects or an enum:** Three states share the same data and differ only in their legal moves, so an enum with a move table is short and easy to review. I would switch to state objects when each state has its own behavior and fields, as in a vending machine. `Copy.transition()` hides the choice, so callers would not change.

**Pitfalls:**

- Modeling `Book` as one object with a `borrowed` flag fails as soon as the library owns two copies.
- Making a returned copy available before checking the line lets a visitor take it from a waiting member.
- Starting the next pickup window on the day of the call gives a member extra days when the library was quiet.
- Acting on a stale deadline can cancel a newer reservation of the same member. The tests cover this case.
- Charging a fine on the due day is an off-by-one error.
- Popping a reserved copy before all the checks pass loses the reservation when the checkout is refused.
- Letting other classes change a loan or a line leaves the shared state without an owner.
- Storing money as a float causes rounding errors.

**Advice from the source for this kind of round:**

- The source finds Java, Kotlin, C# and TypeScript easier here than Python or Go, because their interface support is stronger.
- Senior and Principal loops can include this round too, and they still expect code.
- An interviewer at Principal level may sound positive even when the code has small bugs. Do not wait to be corrected. Say your design, your invariants and your test plan aloud, because they count as part of the answer.
- Keep the model simple, because the round can move on to a function that works on your classes. Keep class borders close to possible service borders.
- Practice each class skeleton in 20 minutes: parking lot, vending machine, snake game and library.
- Have one state pattern ready, which is state objects with a `transition()` method.
- The source also names a 6-step framework, but its steps were not available, so I cannot restate them.

**How to say it in the interview:**

1. "I will confirm three rules first: holds are per title, a reserved copy waits three days, and a late loan blocks new checkouts."
2. "A title is the work and a copy is the physical item. Holds attach to titles and loans attach to copies."
3. "A copy has three states, and one method checks every move. The rules for each item kind sit behind a `LoanPolicy` interface."
4. "My invariant is that a title never has a free copy and a waiting member together. Every freed copy goes through one method that serves the line first."
5. "I will code checkout, return and hold now, and then the deadline handling." Trace example 1 aloud when the code is done.
6. "My test plan covers the due day, the last pickup day, a long quiet gap, a cancelled reservation, and random histories against a simple day-by-day model."

**C# shape:** The source notes that languages with strong interface support are easier in this round. This is the same core in C#. I did not compile or run it.

```csharp
public enum CopyState { Available, OnLoan, Reserved }

public interface ILoanPolicy
{
    int? DueDay(int startDay);      // null means the item is never lent
    int FineCents(int daysLate);
    int MaxRenewals { get; }
}

public sealed record StandardPolicy(
    int LoanDays = 14, int CentsPerDay = 25, int MaxFineCents = 1000,
    int MaxRenewals = 2) : ILoanPolicy
{
    public int? DueDay(int startDay) => startDay + LoanDays;
    public int FineCents(int daysLate) =>
        Math.Min(MaxFineCents, CentsPerDay * daysLate);
}

public sealed class Copy
{
    public int Id { get; }
    public CopyState State { get; private set; } = CopyState.Available;

    public Copy(int id) => Id = id;

    public void Transition(CopyState next)
    {
        bool legal = (State, next) switch
        {
            (CopyState.Available, CopyState.Available) => false,
            (CopyState.OnLoan, CopyState.OnLoan) => false,
            _ => true,
        };
        if (!legal)
            throw new InvalidOperationException($"{State} to {next}");
        State = next;
    }
}
```
