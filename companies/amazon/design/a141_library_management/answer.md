# a141: Multi-branch library management system, design answer

**Short version:** Keep the title (Book) separate from the physical item (Copy). Use one relational database, because every rule that must hold is a small local transaction. Checkout is a conditional update on the copy plus a loan insert in the same transaction. Return closes the loan, assigns the copy to the next reservation and writes an outbox event in one transaction. A worker sends the message later, so a failed message cannot undo a return.

All numbers below are my assumptions, because the source gives none. The SQL is a design sketch that has not been run against a database server.

## **Clarify:**

I would ask these questions first, and I state the default that I use when the interviewer has no preference.

| Question | Default |
|---|---|
| Does a reservation target a title or one physical copy? | It targets a title at one pickup branch. |
| Can a member return a copy to any branch? | The first version uses the lending branch. I add transfers later. |
| Does the due date end a loan? | No. Only the physical return ends it. |
| How long is a copy held for a member? | It is held for 72 hours. |
| How fresh must availability be? | Search can be a few seconds old. Checkout must be exact. |
| Are fines, limits and renewals in scope? | They are out of scope. |

**Rules that must always hold:**

1. A copy has at most one open loan, and its loan periods never overlap.
2. A copy with status RESERVED belongs to exactly one READY reservation.
3. Reservations for one title at one branch are served in order.
4. A committed return stays committed, whatever happens to the notification.

**Targets:** Search p99 is under 300 ms, and checkout and return p99 are under 200 ms.

## **Scale:**

**Writes:**

- 100 million loans per year / 365 is about 274,000 loans per day.
- Branches open about 10 hours, or 36,000 seconds. The average is 274,000 / 36,000, or about 7.6 checkouts per second.
- With a peak of 5 times the average, checkouts reach about 38 per second. Returns are the same, so the total is about 76 per second.
- If 20% of loans start as reservations, there are about 55,000 reservations per day, or about 8 per second at peak.

**Reads:**

- 10% of 5 million members are active daily, and each runs 8 searches. That is 4 million searches per day, or about 46 per second.
- With a peak of 10 times the average, search reaches about 460 per second.
- Six availability checks per active member give 3 million per day, or about 350 per second at peak.

**Storage:**

- Books need 2 million x 2 KB, or about 4 GB.
- Copies need 10 million x 200 bytes, or about 2 GB.
- Loans need 100 million x 200 bytes, or about 20 GB per year. Indexes raise that to about 50 GB per year.

**Conclusion:** One PostgreSQL primary with a standby and two read replicas handles this load. Sharding on day one would make the transactions harder and would solve no real problem. The difficult part of this question is correctness.

## **API:**

| Call | Purpose | Main results |
|---|---|---|
| `GET /books?title=&isbn=&branchId=&availableOnly=&cursor=` | Search by title or ISBN | A page of books, each with branch counts |
| `GET /books/{isbn}/availability` | List branches with free copies | `[{branchId, availableCount}]` |
| `POST /reservations` `{isbn, pickupBranchId}` | Join the queue | 201 with `WAITING` and a position, or `READY`. 409 if the branch owns no copy |
| `DELETE /reservations/{id}` | Cancel | 204 |
| `POST /loans` `{copyId, userId, expectedVersion?}` | Checkout at pickup | 201, or 409 if the copy is not available to this user |
| `POST /loans/{loanId}/return` | Return | 200, and a repeat call gives the same result |
| `GET /users/{id}/loans?cursor=` | Borrowing history | A page of loans, newest first |

- **Identity:** The user comes from the login token on member calls. Only staff and kiosks can name another `userId`.
- **Retries:** Each POST carries an `Idempotency-Key`. The server stores the key and the response in the same transaction as the change, so a retry after a timeout does not create a second loan.
- **Return by barcode:** A return desk scans the copy and does not know the loan ID. The desk client looks up the open loan for that copy first.

**One search interface for both needs:** The title search returns a page of 20 ISBNs. The service then runs one availability query for all 20 and attaches the branch counts. The member gets names and stock in one response, and the server avoids 20 separate queries. When `availableOnly` is set, the service filters with an `EXISTS` check on copies before it cuts the page. Otherwise a page could come back nearly empty.

## **Data model:**

```sql
CREATE EXTENSION btree_gist;   -- lets GiST compare copy_id with =
CREATE EXTENSION pg_trgm;      -- supports the trigram index on titles

CREATE TABLE books (
  isbn        text PRIMARY KEY,
  title       text NOT NULL,
  authors     text[] NOT NULL,
  categories  text[] NOT NULL,
  title_tsv   tsvector GENERATED ALWAYS AS (to_tsvector('simple', title)) STORED
);

CREATE TABLE copies (
  copy_id    bigint PRIMARY KEY,
  isbn       text   NOT NULL REFERENCES books,
  branch_id  bigint NOT NULL REFERENCES branches,
  status     text   NOT NULL CHECK (status IN ('AVAILABLE','ON_LOAN','RESERVED')),
  version    bigint NOT NULL DEFAULT 0
);

CREATE TABLE loans (
  loan_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  copy_id      bigint NOT NULL REFERENCES copies,
  user_id      bigint NOT NULL REFERENCES users,
  borrowed_at  timestamptz NOT NULL,
  due_at       timestamptz NOT NULL,
  returned_at  timestamptz,
  CHECK (returned_at IS NULL OR returned_at >= borrowed_at),
  CONSTRAINT no_overlap EXCLUDE USING gist (
    copy_id WITH =, tstzrange(borrowed_at, returned_at) WITH &&)
);

-- One row per title and branch, created with the first copy of that title there.
-- Its only job is to be locked.
CREATE TABLE hold_queues (
  isbn text, branch_id bigint, PRIMARY KEY (isbn, branch_id)
);

CREATE TABLE reservations (
  reservation_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  isbn            text   NOT NULL,
  branch_id       bigint NOT NULL,
  user_id         bigint NOT NULL,
  status          text   NOT NULL,  -- WAITING, READY, FULFILLED, EXPIRED, CANCELLED
  copy_id         bigint,           -- set when READY
  hold_expires_at timestamptz,
  created_at      timestamptz NOT NULL
);

CREATE TABLE outbox (
  event_id        uuid PRIMARY KEY,
  event_type      text  NOT NULL,   -- for example HOLD_READY
  payload         jsonb NOT NULL,
  attempts        int   NOT NULL DEFAULT 0,
  next_attempt_at timestamptz NOT NULL,
  published_at    timestamptz
);
```

The `branches`, `users`, `idempotency_keys` and `notification_deliveries` tables are ordinary, so I would only name them.

**Why Book and Copy are separate:** The title and authors belong to the ISBN. The branch and status belong to one physical item. If they shared a row, each new copy would repeat the title, and the system could not say which item a member holds.

**Queue position:** The reported solution stores a queue position. I compute it by counting earlier WAITING rows, because a stored number must be rewritten for everyone behind a cancellation.

**Indexes:**

| Query | Index |
|---|---|
| Find a book by ISBN | `books(isbn)`, the primary key |
| Search titles by word | GIN on `books(title_tsv)` |
| Tolerate spelling errors in titles | GIN trigram index on `books(title)` |
| List branches with a free copy | `copies(isbn, branch_id, status)` |
| Show a member's history | `loans(user_id, borrowed_at DESC)` |
| Find the open loan for a scanned copy | Unique `loans(copy_id) WHERE returned_at IS NULL` |
| Find the next person waiting | `reservations(isbn, branch_id, reservation_id) WHERE status = 'WAITING'` |
| Allow one READY hold per copy | Unique `reservations(copy_id) WHERE status = 'READY'` |
| Allow one active reservation per member and title | Unique `reservations(user_id, isbn) WHERE status IN ('WAITING','READY')` |
| Find expired holds | `reservations(hold_expires_at) WHERE status = 'READY'` |
| Find unsent events | `outbox(next_attempt_at) WHERE published_at IS NULL` |

The availability query reads only the index entries for the requested titles:

```sql
SELECT isbn, branch_id, count(*)
FROM copies
WHERE isbn = ANY(:isbns) AND status = 'AVAILABLE'
GROUP BY isbn, branch_id;
```

## **Architecture:**

```
 members, kiosks, staff desks
              |
        API gateway (login, rate limits)
              |
     Library service (stateless copies)
     +---------+-------------+----------------+
     | Catalog | Circulation | Reservations   |
     +----+----+------+------+-------+--------+
          |           |              |
     read replicas    +--- PostgreSQL primary ---> standby
     (search)              (copies, loans,
                            reservations, outbox)
                                     |
                               outbox relay
                                     |
                              message queue ---> dead-letter queue
                                     |
                            notification worker
                                     |
                           email / SMS / push provider

 hold sweeper: expires old holds and repairs missed matches
```

I would build one deployable service with three modules. Checkout and reservations change the same rows, so separate services would need a distributed transaction.

**Objects:**

- `CatalogService` has `search` and `availability`.
- `CirculationService` has `checkout` and `return_loan`.
- `ReservationService` has `reserve`, `cancel`, `expire` and `match_queue`.
- `Copy` owns its state machine, so no caller sets a status directly.
- `NotificationChannel` is an interface with email, SMS and push versions.

**Copy state machine:**

| From | Event | To |
|---|---|---|
| AVAILABLE | checkout | ON_LOAN |
| AVAILABLE | matched to a waiting member | RESERVED |
| RESERVED | pickup by the member who holds it | ON_LOAN |
| RESERVED | hold expired or cancelled, nobody waiting | AVAILABLE |
| RESERVED | hold expired or cancelled, someone waiting | RESERVED for the next member |
| ON_LOAN | return, nobody waiting | AVAILABLE |
| ON_LOAN | return, someone waiting | RESERVED |

Every other change is rejected.

## **Deep dives:**

### 1. Checkout

The transaction runs at READ COMMITTED isolation. For a free copy, it is short:

```sql
BEGIN;
UPDATE copies
SET    status = 'ON_LOAN', version = version + 1
WHERE  copy_id = :copy_id
  AND  status = 'AVAILABLE'
  AND  version = :expected_version;   -- omitted when the client sent none
-- 0 rows: go to the RESERVED path below, or answer 409
INSERT INTO loans (copy_id, user_id, borrowed_at, due_at)
VALUES (:copy_id, :user_id, clock_timestamp(), clock_timestamp() + interval '21 days');
COMMIT;
```

**Two checkouts at once:** Both requests target the same row, so the database makes the second one wait. When the first commits, the second checks its condition again and finds ON_LOAN. It updates zero rows, creates no loan and returns 409.

**What the version adds:** The status condition alone prevents a double loan. The version also rejects a client that acts on an old view, such as a copy that was borrowed and returned since the screen loaded. A barcode scan has no old view, so the version is optional there.

**Pickup of a held copy:** If the copy is RESERVED, the transaction does three steps:

1. It updates the copy from RESERVED to ON_LOAN.
2. It changes the reservation from READY to FULFILLED, with conditions on `copy_id`, `user_id` and an unexpired hold.
3. It inserts the loan.

If either update changes zero rows, the whole transaction rolls back. This check stops another member from taking a held book.

### 2. Return, the part that the interviewer asked about most

```
BEGIN
  1. Read the loan to learn copy_id, then the copy to learn isbn and branch_id.
  2. Lock the hold_queues row for (isbn, branch_id).
  3. Lock the copy row.
  4. UPDATE loans SET returned_at = clock_timestamp()
       WHERE loan_id = :id AND returned_at IS NULL.
     Zero rows means that it was already returned. Answer 200 and change nothing.
  5. Set the copy to AVAILABLE and add 1 to its version.
  6. Run match_queue(isbn, branch_id).
COMMIT
```

`match_queue` pairs the oldest WAITING reservation with an AVAILABLE copy. It does three things for each pair:

- It sets the copy to RESERVED.
- It sets the reservation to READY with a copy ID and an expiry time.
- It inserts one `HOLD_READY` row in the outbox.

It finds the free copy with `FOR UPDATE SKIP LOCKED`, so it passes over a copy that another member is checking out. Reservation IDs are assigned while the queue row is locked, so ID order is arrival order.

No other request sees the short AVAILABLE state between steps 5 and 6, because the transaction has not committed.

**Why the queue row is locked:** Suppose that a member reserves a book while its last copy is being returned. Without a shared lock, the reservation sees no free copy and joins the queue. The return sees no one waiting and marks the copy AVAILABLE. Both commit, and the member waits for a book that is on the shelf. The reserve, return, cancel and expire operations all lock the queue row first and then call `match_queue`, so one of them always sees the other.

**The row must exist:** `SELECT ... FOR UPDATE` on a missing row locks nothing, and the race returns without any error. The transaction that adds the first copy of a title to a branch therefore also runs `INSERT ... ON CONFLICT DO NOTHING` on `hold_queues`. If a reservation finds no queue row, the branch owns no copy, so the service answers 409. Otherwise the member would wait in a queue that can never move.

**Lock order:** Every operation locks the queue row, then the copy, then its loan or reservation. Checkout skips the queue row and starts at the copy. A fixed order prevents deadlocks between these operations. The queue lock covers one title at one branch, so different books do not block each other.

### 3. No overlapping loans

There are three layers, and each one covers a different error.

1. **State machine:** Only a conditional update can move a copy to ON_LOAN. This gives normal users a clean 409.
2. **Partial unique index:** The database refuses a second open loan for a copy, even if a code path has a bug.
3. **Exclusion constraint:** The database refuses any two overlapping periods for a copy. This also covers corrections and backdated records. An open loan has no end, so it overlaps every later period.

**Time detail:** The code reads `clock_timestamp()` after it holds the copy lock. In PostgreSQL, `now()` gives the start time of the transaction. A checkout that waited behind a return could then get a `borrowed_at` before the earlier `returned_at`, and the constraint would reject a valid loan.

**Boundary:** The period includes its start and excludes its end. A loan may therefore start at the exact moment when the previous loan ended.

### 4. Notification failure

**The trap:** If the service calls the email provider inside the return transaction, a slow provider holds database locks and a failure can roll back the return. If it publishes to a queue after the commit, a crash between the two steps loses the message.

**The outbox:** The event is a row in the same database, so it commits with the return or not at all.

1. The relay reads unpublished rows with `FOR UPDATE SKIP LOCKED`, so several relays can run together.
2. It publishes each event to the queue and then sets `published_at`. A crash between these steps causes a second publish, never a lost event.
3. The worker checks that the hold is still READY. It drops a message about a cancelled or expired hold.
4. The worker records `(event_id, channel)` under a unique key, which removes most duplicates. It also passes `event_id` to the provider when the provider supports idempotency keys.
5. A failed send is retried with exponential backoff and random jitter. After 8 attempts, the event goes to the dead-letter queue and an alarm fires.

**Exactly-once limit:** The worker can crash after the provider accepts a message and before it records that. The member may then get two messages. That is better than none.

**Fairness to the member:** A late message should not cost someone the hold. If the first successful send is more than one hour after the assignment, the worker extends the hold to 72 hours after the send, up to 96 hours in total. The app and the staff screen show READY holds from the database, so a member can learn about the hold without any message. Staff also see a list of members whose messages failed for good.

### 5. Search

PostgreSQL full-text search is enough for 2 million titles and about 460 searches per second across two replicas. I would load-test this claim before relying on it.

I would move to a search engine such as OpenSearch when members need better ranking, typo handling or several languages. Change events from the database would feed it. The search index would hold only book data, because stock changes with every loan. Stock would still come from `copies`.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Conditional update | It needs no lock between read and write. | The loser must handle a 409. | I would use a lock if many people often wanted one exact copy. |
| Queue row lock | It gives strict order and no missed matches. | Reservations for one title at one branch run one at a time. | I would batch the matching if one queue became hot. |
| Relational database | Transactions and constraints enforce the rules. | One primary takes all writes. | I would shard after about a 50-fold growth in writes. |
| Outbox with polling | It needs no extra system. | It adds about one second of delay. | I would read the change log if polling cost too much. |
| Title-level reservation | Any copy can serve the member. | It needs a matching step. | I would allow copy-level holds for rare items. |
| Replica reads for search | The primary stays free for writes. | Counts can be a few seconds old. | I would read the primary on the book detail page. |

**Partitioning loan history by user:** The reported candidate proposed this, and it makes history queries read one partition. It has a cost in PostgreSQL. A unique index on a partitioned table must include the partition key, so `UNIQUE (copy_id)` for open loans would no longer work across users. At 20 GB per year, I would keep one table with an index on `(user_id, borrowed_at)`. Later I would move loans closed for more than two years to a history table partitioned by user. The active table would keep its constraints.

**DynamoDB option:** A conditional write on the copy and `TransactWriteItems` can cover checkout. The queue order, the overlap rule and the title search would all need extra code, so I prefer the relational database here.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The client times out after a commit | The user retries. | The idempotency key returns the first response. |
| The primary fails | Writes stop for a short time. | A synchronous standby takes over, so committed loans survive. |
| A replica falls behind | Search shows old counts. | Reads go to another replica or to the primary. |
| The email provider is down | Messages are delayed. | Retries continue, and returns are not affected. |
| The relay stops | Events collect in the outbox. | An alarm watches the oldest unsent event. |
| A checkout aborts while a match skips its copy | A copy stays free while someone waits. | The sweeper runs `match_queue` for such titles every minute. |
| A branch loses its network | Staff cannot reach the service. | The desk stores scans with times and sends them later. The overlap constraint finds conflicts, and staff review them. |
| A user picks up a book that was reserved online seconds earlier | The physical and digital states disagree. | The desk gets a 409 and staff set the copy aside. |

**Correctness checks:** A job runs these checks every hour, and the expected count for each one is zero.

- copies marked ON_LOAN without an open loan, or open loans whose copy is not ON_LOAN
- copies marked RESERVED without a READY reservation
- title and branch pairs that have both an AVAILABLE copy and a WAITING reservation for more than five minutes

**Service metrics:**

- p99 latency and error rate for search, checkout and return
- the rate of 409 responses, where a sudden rise suggests a client bug
- lock wait time and deadlock count
- the age of the oldest unsent event, with an alarm at five minutes
- the size of the dead-letter queue, with an alarm above zero
- the time from a return to a delivered message

**Tests that I would write first:** I would run 100 parallel checkouts of one copy and expect one loan. I would run a return and a reservation together many times and expect no missed match. I would stop the relay between publish and update, and expect a second publish but no lost event.

## **Follow-ups:**

**What happens when the notification fails?** The return is already committed, because the transaction covers only database rows. The outbox keeps the event, and the worker retries it. After the last attempt it goes to the dead-letter queue, and the hold still appears in the app and at the desk.

**How do you make sure borrow periods do not overlap?** The conditional update allows checkout only from the right state. The partial unique index and the exclusion constraint then enforce the rule in the database. The due date plays no part, because a late copy is still on loan.

**How does search support both a name search and a stock check?** The title index finds a page of ISBNs. One grouped query on `copies(isbn, branch_id, status)` then returns the branch counts for the whole page.

**How do you support returns at any branch?** I would add the status IN_TRANSIT and a `transfers` table with source, destination and state. The return closes the loan and creates the transfer in one transaction. The copy runs through `match_queue` when the destination branch scans it in.

**How do you let a member pick up from any branch?** The reservation would hold a list of accepted branches. The lock would move from one title and branch to the whole title, so that one member cannot get two copies.

**How do you add borrowing limits?** Checkout would lock the user row and count the open loans in the same transaction. A count without that lock would let two kiosks pass the limit together.

**What if the network grows 50 times?** I would shard copies, loans and reservations by region, because most transactions stay in one region. History would move to a store keyed by user. The catalog would be copied to every region.

**What if a popular release brings thousands of reservations at once?** Each reservation holds the queue lock for a few milliseconds. At 5 ms each, one title at one branch accepts about 200 per second. Beyond that, I would accept requests into a queue and number them in batches.

## **What a strong answer shows at each level:**

The report does not give a level, so this section is my own guide.

- **SDE I (L4):** The candidate separates Book from Copy, lists clear entities and APIs, and sees that two people may take the same copy. With a hint, the candidate reaches a transaction or a conditional update.
- **SDE II (L5):** The candidate writes the conditional update without help and puts the loan in the same transaction. The candidate keeps the notification outside, explains why a direct publish can lose messages, and matches each index to a query.
- **SDE III (L6):** The candidate sizes the system first and explains why one database is enough. The candidate finds the race between a reservation and a return, adds database constraints as a second defense, fixes a lock order, and defines checks that detect broken data. The candidate also knows that partitioning by user weakens a uniqueness rule on copies.

**Common mistakes:**

- The candidate stores a count of copies and never models physical items.
- The candidate reads the status and then writes it in two separate steps.
- The candidate sends the email inside the transaction.
- The candidate locks a queue row that may not exist, so the lock protects nothing.
- The candidate uses the due date as the end of a loan.
- The candidate spends the round on sharding and leaves the return transaction vague.

**Time plan:** Leadership Principles may use 20 to 30 minutes, so plan for about 30 minutes of design. Spend 4 minutes on scope, 7 on the data model, 4 on APIs, 10 on checkout and return, and 5 on notifications and follow-ups.
