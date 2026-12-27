# a005 solution: Amazon Locker

**Clarifying questions:**

1. Does an expired package free its compartment, or does it stay until staff remove it? I assume that it stays, because the box is physically full.
2. May a small package use a larger compartment when the small ones are taken? The added scope says yes.
3. What should happen when nothing fits: refuse the package, or put it in a line?
4. Is a code valid at the exact expiry second? I choose no.
5. Do you want one in-memory process, or several servers with a database? I code the first and explain the second.
6. Does a deposit happen in one step, or does the courier reserve first?

**Brute force:** Keep a list of compartments and a list of stored packages. Each deposit scans all $C$ compartments for the smallest free one that fits. Each pickup scans the stored packages for the code, and each expiry check scans all of them. Every operation costs $O(C)$ time.

**Optimal approach:** Each question gets its own index, so no call has to scan the site.

- **Free compartments:** There is one min-heap of list positions for each size. A deposit looks at its own size first, then at the larger sizes, and takes the earliest free compartment.
- **Codes:** A dictionary maps each live code to its stored package. A second dictionary maps the package id to the code.
- **Expiry:** Every package gets the same pickup window, and time never goes backwards. So the deposit order is also the expiry order. An `OrderedDict` keeps the unexpired codes in that order, and `mark_overdue` reads from the front until it meets a code that is still valid. A pickup removes its code from any position in $O(1)$ time.

The key insight is that expiry has two separate parts. The code stops working by a time comparison inside `pick_up`, so correctness never depends on a background job. The compartment becomes free only when a person takes the package out.

If packages could have different windows, the deposit order would no longer match the expiry order. I would then use a heap keyed by expiry time and skip packages that have already left.

**Why it is optimal:** Smallest fit has a clear guarantee when packages only arrive. If some assignment places every package of a batch, then smallest fit also places every one, in any arrival order.

The proof is an exchange. Suppose that a complete assignment agrees with our choices so far, and that smallest fit now puts package $p$ in compartment $c$. The assignment uses some $c'$ for $p$, and $c'$ is at least as large as $c$. If $c$ is unused in the assignment, move $p$ to $c$. If another package $q$ uses $c$, swap them. Package $q$ fits $c'$, because $c'$ is at least as large as $c$. A complete assignment still exists after each step, so the last package is also placed. The tests check this against an exhaustive search on small sites.

The guarantee stops there. If the batch does not fit as a whole, smallest fit may give the last Large compartment to a Small package and then refuse a Large one. No rule that must answer at once can know what arrives next. I would raise this with the interviewer, because it leads to the VIP follow-up.

**Complexity:** Let $C$ be the number of compartments, and let $P$ be the number of packages inside.

| Operation | Time |
|---|---|
| `deposit` | $O(\log C)$, plus the expected number of code draws |
| `pick_up`, `remove_overdue` | $O(\log C)$ to put the compartment back |
| `mark_overdue` | $O(1 + k)$ for $k$ newly overdue packages |
| Space | $O(C + P)$ |

The number of sizes is a constant 3. A random code collides with probability $P / 10^6$, so the expected number of draws is $1 / (1 - P/10^6)$. That is about 1.001 for 1,000 packages. The $\log C$ term exists only because of the tie rule. If any free compartment of the right size is fine, a plain stack per size makes both steps $O(1)$.

**Variants:**

- **Re-queuing (`WaitlistLockerSystem`):** I keep one first-in, first-out line for each package size, and each entry has an arrival number. When a compartment becomes free, I compare the front of at most three lines and take the oldest package that fits. One check is enough. Before the pickup, no waiting package fitted any free compartment, so only the newly freed one can help, and it holds one package. The source gives only the title of this variant, so I would ask whether strict order matters. Strict order would let one large package block everyone behind it.
- **Steps (`LockerWorkflow`):** A compartment moves from FREE to RESERVED to OCCUPIED and back to FREE. OCCUPIED may first become OVERDUE. Each door action is a separate operation with its own status: PENDING, OPEN, UNKNOWN, FAILED, ABORTED or COMPLETED. The compartment state changes only when an operation is confirmed.
- **Cost of the workflow:** `reserve`, `expire_reservations` and `mark_overdue` scan the compartments in use, so they cost $O(C)$. I chose the scan because an unsettled operation must be skipped now and checked again later. A heap would make this faster on a very large site.

**Follow-ups:**

1. **Several small packages in one large compartment:** The compartment now has a set of packages inside, and it is free only when that set is empty. I index the shared compartments by recipient, so a new package finds one with room quickly. Sharing is limited to one recipient, because opening the door shows everything inside. A compartment with an expired package takes no new one, because the new code would also open the door to the overdue package. If the interviewer wants strangers to share, I would ask how one of them is kept from taking the wrong package.
2. **VIP reservations:** `VipLockerSystem` holds back a number of free compartments of each size. A regular package may take a size only while more than that number are free. The cost is that some compartments stay empty while regular packages are refused, so the number should come from VIP demand data. If "VIP reservation" means a hold for one named customer, `LockerWorkflow.reserve` already has the right shape. It would need a window for each reservation, because this code uses one window for the whole site.
3. **Compartment choice:** I use smallest fit with a fixed tie rule. The choice sits in one method, so a new policy replaces only that method. The variants use exactly this point.
4. **Double allocation:** In one process, a lock covers the choice and the claim together. With several servers, that lock does not help. There I would run a conditional update, such as `UPDATE compartment SET state = 'RESERVED', version = version + 1 WHERE id = ? AND state = 'FREE' AND version = ?`. If it changes zero rows, another request won, so I try the next candidate. The reservation row is written in the same transaction. In PostgreSQL, `SELECT ... FOR UPDATE SKIP LOCKED` is another good choice.
5. **Repeated requests and expired codes:** Each request carries an id, and I store the operation that it created. A retry returns that operation and sends no second door command. A repeated `confirm_pickup` returns the original receipt. An expired code is refused by comparing times, and the package goes to the overdue process.
6. **Separation:** `LockerWorkflow` owns the state. The door is a function that I pass in, and notifications go to an outbox list. In a real system, the outbox row is written in the same transaction as the delivery, and a separate worker sends it and retries. A failed message never undoes a delivery. A worker may send the same message twice, so the message id lets the receiver drop the copy.
7. **Door fails to open:** If the hardware is sure that the door stayed closed, the operation becomes FAILED. The reservation or the code is still good, and a new request id may try again. After several failures I would mark the compartment for repair. The repair flag must be separate from the occupancy state, because a broken compartment may still hold a package.
8. **Door opens but confirmation fails:** A timeout does not prove that the door stayed closed. The operation stays UNKNOWN or OPEN, and the compartment stays unavailable. A sensor event or a staff check then settles it with `confirm_deposit`, `confirm_pickup` or `abort_operation`. The database and the door cannot share one transaction, so this repair step has to exist.

**Security, if asked:** Six digits give only one million codes, so the kiosk must limit failed attempts. I would store a keyed hash (HMAC) of the code with the site id. A plain hash is weak here, because anyone can hash all one million codes. I would also log courier and staff actions. This code keeps plain codes in memory and has no attempt limit.

**Pitfalls:**

- Freeing the compartment when the code expires puts a second package in a full box.
- Using `<=` in one place and `<` in another makes a code both valid and overdue at the same second.
- Creating the code after the claim loses a compartment if code creation fails. The solution creates the code first.
- Storing the code as an integer drops leading zeros, so 000123 becomes 123.
- `str.isdigit` accepts digits from other scripts, so the check uses the ten ASCII digits.
- Holding the lock during the door command blocks the whole site on slow hardware. The solution records a PENDING operation, releases the lock and then calls the door.
- A server that stops during the door command leaves the operation PENDING. After a restart, a real system must change such operations to UNKNOWN, so that a sensor or a staff check can settle them.
- Reading the clock before taking the lock can give times that go backwards. A production version should read the clock inside the lock.
- `random` is predictable, so codes come from `secrets`.
- The workflow keeps all old operations and request ids. A real system needs a retention time for them.

**How to say it in the interview:**

1. "I will start with one in-memory site and confirm three rules: smallest fit, a code that expires, and an overdue package that keeps its compartment."
2. "The main objects are Package, Compartment, Ticket and LockerSystem. The choice of compartment is one method, so the policy can change."
3. "I keep free compartments by size, a map from code to package, and the unexpired codes in deposit order. No call scans the site."
4. "Let me trace four deposits, one pickup and one expiry." Then walk through Examples 1 and 2 by hand, because the editor may not run code.
5. "For real hardware, I split each door action into begin and confirm. Request ids make retries safe, and an unclear door result keeps the compartment locked."
6. "For several servers, I replace the lock with a conditional update and send notifications from an outbox. Next I can add shared compartments or VIP holds."
