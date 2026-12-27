# p043: solution

The report holds only a problem number and two keywords. The variants, the follow-ups and their answers are therefore my own preparation.

**Clarifying questions:**

- Which stack calls may I use? I assume push, pop, look at the top, and an empty check.
- May I use two stacks, or only one?
- Is the constant-time target an average over a sequence, or must every single call meet it?
- What should `pop` and `peek` do on an empty queue? I raise `IndexError`.
- Does more than one thread use the queue?

**Brute force:** Keep all values in one stack with the newest on top. For each `pop` or `peek`, move everything into the second stack, read the oldest value, and move everything back. A queue of $k$ values then costs $O(k)$ per read, so $n$ calls can cost $O(n^2)$. The space is $O(n)$.

**Optimal approach:** Moving a stack into another stack reverses its order. The newest value was on top before the move, and the oldest value is on top after it. That is the order a queue needs, so there is no reason to move the values back.

1. Keep an `inbox` for new values and an `outbox` for values that are ready to leave.
2. `push` puts the value on the inbox.
3. `pop` and `peek` read the top of the outbox. When the outbox is empty, they first move the whole inbox into it.
4. `empty` is true when both stacks are empty.

The rule "refill only when the outbox is empty" keeps the order correct. Every value in the outbox arrived before every value in the inbox. A refill on top of old values would put newer values in front of them.

The refill must also move the whole inbox. If a value stayed behind, it would be older than the values that moved, and it would leave too late.

**Why it is optimal:** A sequence of $n$ calls needs at least $n$ steps, because each call does at least one step. The total here is $O(n)$, so no method has a better growth rate for the whole sequence.

The upper bound comes from counting per value. A value can be pushed on the inbox once, popped from it once, pushed on the outbox once, and popped from it once. That is at most 4 pushes and pops per value, whatever the order of the calls. Each queue call also makes a fixed number of empty checks and top reads, and each moved value adds one more empty check.

**Complexity:**

| Call | Amortized time | Worst single call |
|---|---|---|
| `push` | $O(1)$ | $O(1)$ |
| `pop`, `peek` | $O(1)$ | $O(n)$ when a refill happens |
| `empty` | $O(1)$ | $O(1)$ |

The space is $O(n)$ for $n$ stored values. The table counts stack calls. A Python list sometimes copies itself when it grows, so its own append is also constant only on average.

**Variants:**

1. **`FrontReadyQueue`:** Keep the oldest value on top of one main stack at all times. `push` moves the $k$ stored values to the helper, places the new value at the bottom, and moves them back. That takes $4k + 1$ pushes and pops. `pop`, `peek` and `empty` then use at most two stack calls. This choice fits a queue that is filled rarely and read often, but $n$ pushes in a row cost $O(n^2)$.
2. **`QueueStack` (LC 225):** Add the new value at the back, and then send each older value from the front to the back. The newest value is now in front. `push` costs $O(k)$ for $k$ older values, and the other calls cost $O(1)$. The trick from the main problem does not carry over, because moving values between two queues keeps their order.
3. **`MaxQueue`:** Store each value with the largest value from the bottom of its stack up to that entry. The top entry of a stack then gives the maximum of that stack, and `max()` compares at most two numbers. A refill recomputes the stored maximum, because the values now sit in the opposite order. The bounds from the base problem still hold.

**Follow-ups:**

1. **Why the average is constant:** Use the potential $\Phi = 2 \cdot |\text{inbox}|$, and count pushes and pops on the stacks. A queue `push` costs 1 and raises $\Phi$ by 2, so its amortized cost is 3. A `pop` that moves $k$ values costs $2k + 1$ and lowers $\Phi$ by $2k$, so its amortized cost is 1. The potential starts at 0 and never goes below 0, so the real total is at most the amortized total. This argument makes no claim about random input.
2. **Constant time for every call:** Two plain stacks with this method do not give it, because one refill can move the whole queue. The known answer is a real-time queue, such as the one by Hood and Melville. It uses more than two stacks and does a few steps of the reversal during each call, so the new front is ready before the old one runs out. I did not code it here. If the stack rule is dropped, a linked list with head and tail pointers is much simpler. A ring buffer of fixed capacity also works.
3. **One explicit stack:** A recursive `pop` can take off the top value, call itself, and put the value back on the way out. The bottom value is the answer. The call stack then acts as the second stack. Each `pop` costs $O(n)$, and Python stops at a recursion depth of about 1000 by default, so I would not ship it.
4. **Several threads:** Put one lock around each public method. `peek` needs the lock too, because it can trigger a refill and change both stacks. A caller must not check `empty()` and then call `pop()` as two separate steps, because another thread can run between them. I would offer a blocking `pop` that waits on a condition variable. In Python I would first use `queue.Queue`, which already does this.
5. **Real use:** Languages with immutable lists use this pair of stacks as a simple queue. One warning applies there. If old versions of the queue are reused, the same costly refill can run many times, and the simple average bound no longer holds. The `MaxQueue` idea is also used for sliding-window totals when a value cannot be subtracted, as with a maximum. In ordinary Python code I would use `collections.deque`.

**Pitfalls:**

- Moving values while the outbox still holds some breaks the order.
- Moving the values back after each read makes $n$ calls cost $O(n^2)$.
- Checking only one stack in `empty()` gives a wrong answer after a refill or before the first one.
- Refilling in `pop` but not in `peek` makes `peek` fail on a queue that has only received pushes. One shared helper prevents this.
- Testing a value for truth, as in `if not value`, mistakes a stored 0 or `None` for an empty queue.
- Copying the stored maximum during a refill gives a wrong `max()`, because it described the old order.

**How to say it in the interview:**

1. "I will confirm the rules first. I may use only push, pop, top and empty on two stacks, and constant time is an average over the sequence."
2. "Pouring one stack into another reverses it, and that turns newest-first into oldest-first."
3. "So I keep one stack for arrivals and one for departures. I refill the departure stack only when it is empty, because its values are older than all the others."
4. "Each value is pushed at most twice and popped at most twice, so $n$ calls cost $O(n)$ in total. One pop can still cost $O(n)$."
5. "I will trace push 1, push 2, pop, push 3, pop, pop. The refill moves 1 and 2, the value 3 waits, and the output is 1, 2, 3."
6. "I would test an empty queue, a peek before any pop, and pushes that arrive while the departure stack is half full."
