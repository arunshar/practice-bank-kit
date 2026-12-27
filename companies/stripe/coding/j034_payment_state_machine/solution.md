# j034: Payment state machine (solution)

The source leaves the output format, the rejection rules and the later levels open. This solution follows the choices in the Assumptions list of question.md. In the real assessment, the text of each level wins over these choices.

**Clarifying questions:**
- What does a rejected command print, and does the run continue? We print one `ERROR` line with a reason and continue.
- Does `CANCEL` act on the given id or on every unapproved payment? The base version uses the given id, and Variant 1 covers the other reading.
- Can the approved amount be lower than the requested amount? It can, and it then caps the captures.
- May a payment have two partial captures in a row? The recalled table has no such move, so the base version rejects it. I would ask about this one first, because real card flows often differ here.
- Which error wins when a command has two problems? We fix one order: shape, amount text, lookup, state, amount size.
- Are amounts whole cents? They are, so the code never uses floats.

**Brute force:** Keep a log of the accepted commands. For each new command, replay the log to find the current state and amounts of the payment. With $n$ commands this takes $O(n^2)$ time and $O(n)$ space. The "cancel all" option costs more, because it replays the log for every id. The test file uses this method as its reference.

**Optimal approach:** The answer to a command depends only on the current state and three running amounts of one payment. The older commands no longer matter, so one small record per id replaces the log. A dictionary finds that record.

1. Check the shape of the five fields. One small table says which fields each command needs.
2. Parse the amount when the command needs one.
3. Look up the payment. `CREATE` wants the id to be free, and the other commands want it to exist.
4. Ask the transition table if this state accepts the command at all.
5. Check the amount against what is still available, and work out the target state. For a capture, the target is `SUCCEEDED` when the total equals the approved amount. It is `PARTIALLY_CAPTURED` otherwise.
6. Ask the table about that exact target, then change the record and return the line.

All checks run before the first change, so a rejected command cannot leave a half-updated payment. One helper reads the table, so a new level adds table entries and one handler.

The capture asks the table twice for a reason. The first question separates a wrong state from a large amount. The second question catches a second partial capture, whose target depends on the amount.

**Why it is optimal:** Every command needs its own output line, so $n$ commands need at least $\Omega(n)$ work. In a valid command, changing one digit of the amount can also change a later answer, so those digits must be read. This method reads each command once and does expected constant work beyond that. The memory for ids is also needed. A later `CREATE` must be answered differently for a used id and a new id, so the program must remember which ids were used.

**Complexity:** Let $n$ be the number of commands and $L$ the total number of input characters. The run takes expected $O(n + L)$ time, because dictionary lookups take expected constant time. Amounts have at most 18 digits, so arithmetic on them is constant work. Space is proportional to the text of the stored payments, plus the output lines.

**Variants:**
1. **Cancel every unapproved payment:** Keep a set of the ids that are still in `CREATED`. The command cancels everything in the set and clears it. A payment leaves this set at most once, so all cancels together cost $O(n)$. Scanning all payments on each cancel would cost $O(n^2)$ in the worst case.
2. **Many partial captures:** Add `PARTIALLY_CAPTURED` as an allowed target of itself. No handler changes. Each processor copies the table first, so this option does not affect other processors.
3. **Refunds and payee totals:** Add entries for `SUCCEEDED` and `PARTIALLY_REFUNDED`, plus one handler that has the same form as the capture. `payee_totals` scans the payments once, which takes $O(p)$ time for $p$ payments. If it were called often, I would keep a running total per payee and update it in the two handlers that move money.

**Follow-ups:**
1. **Adding a level safely:** I add table entries and one handler, and I leave the old handlers alone. I keep a list of the earlier commands with their expected lines and run it after each change. A rule change that depends on the level becomes an option with the old behavior as its default.
2. **Retries:** The state alone cannot tell a retry from a second real capture, because both look the same. The client must send an idempotency key with the command. I store the key with a fingerprint of the fields and the output line, in the same transaction as the state change. A repeat of the key returns the stored line. The same key with different fields is an error.
3. **Two workers:** The check and the change must be one atomic step per payment. In one process I hold a lock per payment id. In a database I use a conditional update, such as one that applies only when the version number is the one I read. When no row changes, I read again and decide again. Another option is to route all commands of one payment to one queue partition, and the consumer still needs idempotency.
4. **Expiry:** I store `approved_at` and pass the current time into each command, so tests control the clock. Before a capture, I move an old approval to `EXPIRED` and then apply the normal table. That makes the answer correct even when no background job has run. A periodic job can also find old approvals, so that reports and reserved funds are updated on time.
5. **Audit:** I append one event for each accepted command, with the old state, the new state, the amount, the time and the caller. The event and the state change commit together. The current record is then a fast summary, and replaying the events must reproduce it. Rejected commands go into a separate log.

**Time plan for the 60 minutes:** The report says that the task is not hard, but most candidates run out of time because there is so much code to type. Extra practice on algorithm puzzles helps little here.
- Practice the skeleton before the test: parse, look up, check the table, change the record, print. Repeat it until it takes less than 10 minutes.
- Read each level for the way it reports a rejected command and a bad amount, because that text decides the output format.
- Run the short list of earlier commands again after each level.

**Pitfalls:**
- Changing `captured` before the last check leaves a wrong total after a rejected command.
- `str.isdigit` accepts characters such as a superscript two, and `int` then raises an error. The code compares against the ten ASCII digits.
- `int` also accepts `+5`, ` 5 ` and `1_0`, so calling it without a check lets odd text through.
- `line.split()` keeps `""` as two quote characters. The parser must turn it into an empty string.
- A default `shlex.split` treats an apostrophe as a quote, so a name like `O'Brien` breaks. The code turns that off.
- Editing the shared table for one option changes every other processor. The code copies it.
- The table entry from `PARTIALLY_CAPTURED` to `SUCCEEDED` does not mean that any second capture succeeds. The amount decides.

**How to say it in the interview:**
1. "Each command has five fields, so I will write one parser and one entry point for all of them."
2. "The current state and a few totals per payment are enough, so I keep one record per id in a dictionary."
3. "I put the allowed moves in one table and check them in one helper. A new level then adds entries."
4. "The recalled rules leave two points open: the scope of cancel, and a second partial capture. I will confirm both before I code them."
5. "Every handler checks first and changes last, so a rejected command has no effect."
6. "Each command takes expected constant time. I will run the earlier level's commands again after each change."
