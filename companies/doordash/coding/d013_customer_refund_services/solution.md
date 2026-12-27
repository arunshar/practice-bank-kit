# Solution for d013: Two refund services with partial refunds

**Clarifying questions:**

- Do you want two real processes, or two modules with a clear message contract? I would build the modules first and add HTTP around them.
- Does a refund that does not fit get rejected or reduced?
- Do item prices include tax, fees and tips? I assume that an item has one charged amount and that fees belong only to the payment total.
- Does the provider accept an idempotency key, and can I look up a refund by that key? The recovery path depends on both.
- Who may call the API, and who may see a refund?

**Brute force:** Keep only the list of refunds. For each request, add up every refund on the payment that is paid or still open, and compare the sum with the captured amount. With $n$ earlier refunds and $k$ items in the request, this costs $O(n)$ for the payment and $O(nk)$ for the items. It is correct in one thread. The randomized test uses this model as its judge.

**Optimal approach:** The key insight is to promise the money before you send it. Each payment stores three numbers, which are `captured`, `refunded` and `reserved`. The reservation holds money for refunds that have no final result yet.

The policy service does all of these steps in one critical section:

1. It looks up `(caller, idempotency_key)`. A repeat returns the first refund and stops there.
2. It checks `requested <= captured - refunded - reserved`, and it checks the same rule for each item.
3. It raises `reserved`, stores the refund, writes the history and saves the outgoing command.

The saved command is a transactional outbox. The message is stored together with the change that caused it, and a publisher deletes it only after delivery. A crash can therefore repeat a command, but it cannot lose one.

The execution service uses `refund_id` as the provider key on every attempt. It saves `SUBMITTED_TO_PROVIDER` before the call, so a crash leaves a refund that `reconcile()` finds. It releases its lock during the call, so a slow provider does not block callbacks.

A final result settles the reservation once. Success moves the amount from `reserved` to `refunded`. A final failure subtracts it from `reserved`. An unknown result leaves the reservation alone.

**Why a repeat cannot pay twice:** Three layers protect against it, and each one covers a different repeat.

| What repeats | What stops it |
|---|---|
| The client's request | The pair of caller and key maps to one refund. |
| The command between services | The execution service keeps one job per `refund_id`. |
| The provider call | All attempts use one provider key, and the provider treats them as one refund. |

The third layer depends on the provider's contract. If the provider did not honor keys, a retry after a timeout could pay twice, and my code could not prevent that.

**Why two refunds at once cannot exceed the payment:** The invariant is `refunded + reserved <= captured`. It holds at the start, because both values are 0. Only an approval raises the sum, and it checks the limit and raises `reserved` inside one lock. Success moves an amount between the two terms and keeps the sum. A final failure or a denial lowers it. Hence the invariant holds after every step, whatever the thread timing is. Two requests that compete run one after the other, and the second sees the first reservation.

The provider can pay only for commands that hold a reservation. The amount is released only after a denial, a decline, or a set of attempts that each clearly did nothing. So the money paid is also at most `captured`, as long as the provider keeps its contract.

**Why it is optimal:** Each request must read its own $k$ items, because any unread item could be the one that does not fit. That gives a lower bound of $\Omega(k)$. The solution matches it for the balance check. The comparison of request bodies sorts the items, which adds a $\log k$ factor and could be replaced by a dictionary comparison.

**Complexity:** `create_refund` takes $O(k \log k)$ expected time. The fraud window adds amortized $O(1)$, because each timestamp enters and leaves the queue once. Applying an event takes $O(1)$ on success and $O(k)$ when it releases items. `execute_due` and `reconcile` scan all $R$ jobs, so they take $O(R)$ plus the provider calls. A real database would use an index on status here. Memory is $O(R + E)$ for $E$ history rows, plus the stored item splits.

**Variants:**

1. **Whole order only:** `requested` equals the available amount.
2. **Partial by amount and by item:** `_fit` computes the largest amount that fits and its split over items. One function serves all three request forms.
3. **Reduce to fit:** The same `_fit` result is used, and the service approves it even when it is below the request. Show the customer the approved amount, because it differs from the requested one.
4. **Fraud limits:** The checks run after the balance check and before approval. A refund in review keeps its reservation, so a later approval still fits.
5. **Live services:** `demo_server.py` puts both classes behind real HTTP servers on two local ports. I ran it on 23 Dec 2026. It sent the source body twice, got `r_1` both times, and reached `SUCCEEDED` with balance `(2000, 500, 1500)`. The provider is a stub, and `X-Caller` stands in for real authentication.

**Follow-ups:**

1. **Which features would you add?** I would list partial refunds, fraud review, customer messages about status, store credit as a faster choice, and a support view of the history. I would build partial refunds first. Many complaints concern one missing item, and a full refund is the wrong size for them. In an AI round, I would give the assistant the invariant, the three request forms and the edge cases, and ask for tests first. Then I would read the balance check and the settlement code line by line.
2. **Where is the line between the services?** The policy service owns the question "should we refund, and how much?". The execution service owns the question "did the money move?". Policy rules change often and need order and customer data. Provider code changes rarely, holds payment credentials, and must handle slow calls. The split has a cost, because the two states agree only after messages arrive. For a small team, I would start with two modules in one deployment.
3. **How would you store it?**
   - `payment_captures` holds the captured, refunded and reserved amounts and a version. A check constraint repeats the invariant.
   - `refunds` holds the amounts, reason, status, decision, provider reference and last event number. It is unique on caller and key.
   - `refund_allocations` holds the split over items. `refund_events` is the history, and the application may only insert into it. `outbox_events` holds messages to send.
   - One transaction runs `SELECT ... FOR UPDATE` on the capture row, then checks, reserves and inserts. A guarded update also works: `UPDATE ... SET reserved = reserved + :x WHERE payment_id = :p AND captured - refunded - reserved >= :x`. Zero changed rows means that the refund does not fit. The guard does not cover the item caps, so those need the row lock or their own rows.
   - Two equal requests may race before either row exists. The unique constraint then fails one insert, and that request reads the stored refund.
   - The execution service has its own tables for jobs, attempts, callback ids and outgoing events.
4. **When is a retry safe, and when is a release safe?** A retry is safe when it uses the same provider key and the provider honors that key. I still look up the result first, because it may already be final. A release needs proof that no money moved and none will move. A decline is proof. A run of `UNAVAILABLE` answers is proof under this contract. A timeout is never proof, and a missing record is not proof either, because the first call may still be on its way. Such a refund keeps its reservation and goes to a person.
5. **How would you catch fraud?** The source suggests request speed, the ratio of refunds to orders, repeated claims on one item, linked accounts or devices, and evidence from the merchant or the Dasher. It also suggests instant approval for low risk and a person for large or odd cases, and I agree with both. For evidence, I would use a photo and the location at drop-off. I would log each decision with its rule, and measure how many reviews end in approval, because a high share means that the rules bother honest customers.
6. **What would you monitor?** I would track the age of the oldest unknown refund, the age of the oldest unsent message, the decline rate per provider, and the size of the review queue. A daily job should compare the provider's settlement file with `refunded`. Before production I would add signed callbacks, a check that the caller may see the refund, backoff with jitter between attempts, and a dead-letter queue for messages that keep failing. Chargebacks must also lower the available amount.

**Pitfalls:**

- Checking the balance and reserving in two separate steps lets two requests both pass.
- Making a new provider key for each attempt turns a timeout into a double payment.
- Treating a timeout as a failure frees money that may already be gone. A lookup that answers `UNAVAILABLE` has the same risk, because it describes the lookup and not the refund.
- Calling the provider while holding the lock or the transaction makes every other request wait.
- Sending the command before saving the refund can pay a refund that the system does not know.
- Remembering the key without the body hides a client bug, because a changed amount gets the old answer.
- Applying events in arrival sequence can move a status backward. The `seq` check prevents this.
- In Python, `True` is an integer, so an amount of `True` would pass a plain `isinstance` check.
- Floating-point money loses cents, so all amounts are integers.
- A provider can contradict its own final answer. The code records this in `conflicts()` and does not guess.

**What this code does not do:** Storage is in memory, so a real restart loses it. The tests imitate a crash inside the provider call. They do not kill a process. The code also has no backoff, and one lock covers all payments where a database would lock one row.

**How to say it in the interview:**

1. "I will split this by question. One service decides whether we refund, and the other makes the money move."
2. "I will first build a full refund from end to end with a fake provider, so that we have something that runs."
3. "The rule that I protect is that refunded plus reserved never exceeds captured. I check and reserve in one transaction, so two partial refunds cannot both take the same money."
4. "Repeats can happen at the client, between the services and at the provider. Each place has its own key."
5. "A timeout means that I do not know. I keep the reservation, ask the provider, and retry only with the same key."
6. "Next I will add partial refunds by amount and by item. I will ask the assistant for tests of the exact limit, one unit over it, and a simultaneous burst, and I will review the balance code myself."
