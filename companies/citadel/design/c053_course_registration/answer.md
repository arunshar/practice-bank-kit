# c053 answer: University course registration

**Core idea:** Store the seat count on the section row, and change it only with a conditional update inside the enrollment transaction. A unique constraint blocks duplicate enrollments, and an idempotency key makes retries safe. Everything else in the design is ordinary relational modeling.

**Suggested time split for 45 minutes:** Spend 4 minutes on assumptions, 3 on scale, 10 on tables, 8 on APIs, 12 on the enroll transaction, and the rest on trade-offs. The reported round stressed the schema and the APIs, so do not spend 15 minutes on boxes and arrows.

## **Clarify:**

I would ask these questions and offer a default for each one.

1. **Do seats belong to a course or a section?** I assume a section, which is one offering in one term.
2. **What happens when a section is full?** I assume a clear rejection. A waitlist is an extension.
3. **Do we enforce prerequisites, time conflicts or credit limits now?** I assume not, but the schema must leave room for them.
4. **How fresh must the seat count in search be?** I assume a few seconds of delay is fine. The enroll call is always exact.
5. **How large is the opening rush?** I assume one university with 50,000 students.

**The rules that must always hold:**

- `0 <= enrolled_count <= capacity` for every section.
- `enrolled_count` equals the number of `ENROLLED` rows for that section.
- A student has at most one active enrollment per section.

## **Scale:**

These inputs are my assumptions, because the report gives no numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| Enrollments per term | 50,000 students x 5 sections | 250,000 rows |
| Sections per term | 250,000 / 40 students per section | 6,250 rows |
| Enrollment storage per term | 250,000 x 200 bytes | 50 MB |
| Storage for 8 years | 50 MB x 3 terms x 8 years | 1.2 GB before indexes |
| Enroll rate in the first minute | 10,000 students x 5 requests / 60 s | about 830 per second |
| Same rate with 50% retries | 830 x 1.5 | about 1,250 per second |
| Search rate in the first minute | 10,000 students x 10 searches / 60 s | about 1,670 per second |
| Database connections in use | 1,250 per second x 10 ms each | about 13 |
| Rate on one popular section | 2,000 students / 10 s | 200 per second |
| Lock use on that section | 200 per second x 2 ms lock hold | 40% busy |

**Conclusions:** The data is small, and one primary database can plausibly take the write rate. I would confirm the 10 ms and 2 ms figures with a load test. The hard part is contention on one popular row, so I do not shard. Search is the easier load to move away, because it can be cached.

## **API:**

All calls use HTTPS and a bearer token. The server takes the student id from the token and never from the request body.

| Method and path | Purpose | Success |
|---|---|---|
| `GET /v1/terms/{termId}/sections?q=&department=&courseCode=&openOnly=&cursor=&limit=` | Search sections in a term | 200 |
| `GET /v1/students/me/enrollments?termId=` | List my active enrollments | 200 |
| `POST /v1/sections/{sectionId}/enrollments` with an `Idempotency-Key` header | Enroll me | 201 if new, 200 if already enrolled |
| `DELETE /v1/sections/{sectionId}/enrollments/me` with an `Idempotency-Key` header | Drop me | 204 |
| `POST /v1/admin/sections` with an `Idempotency-Key` header | Create a section | 201 |
| `PATCH /v1/admin/sections/{sectionId}` with an `If-Match: <version>` header | Change capacity, instructor, status or meetings | 200 |

**Enroll response:**

```json
{
  "enrollmentId": "91827",
  "sectionId": "5501",
  "status": "ENROLLED",
  "enrolledAt": "2026-08-20T14:00:03Z"
}
```

**Error body:** Every error uses one shape, so a client can branch on `code` and ignore the wording.

```json
{ "code": "SECTION_FULL", "message": "This section has no free seats.", "requestId": "r-77" }
```

| Case | Status | Code |
|---|---|---|
| No valid token | 401 | `UNAUTHENTICATED` |
| A student calls an admin path or acts for another student | 403 | `FORBIDDEN` |
| Section does not exist | 404 | `SECTION_NOT_FOUND` |
| Section is full | 409 | `SECTION_FULL` |
| Section was closed or cancelled by an administrator | 409 | `SECTION_NOT_OPEN` |
| Outside the registration window | 409 | `REGISTRATION_NOT_OPEN`, with the opening and closing times |
| Already enrolled | 200 | none, the existing enrollment is returned |
| Drop with no enrollment on record | 404 | `NOT_ENROLLED` |
| Drop after the deadline | 409 | `DROP_DEADLINE_PASSED` |
| Same key sent with a different request | 422 | `IDEMPOTENCY_KEY_REUSED` |
| New capacity is below current enrollment | 409 | `CAPACITY_BELOW_ENROLLMENT` |
| An administrator edits an old version | 412 | `VERSION_MISMATCH` |
| Lock wait or database timeout | 503 | `TRY_AGAIN`, with a `Retry-After` header |

**Pagination:** Search uses a cursor over `(course_code, section_code, id)`. A cursor stays stable when rows are added, and it avoids the cost of a large offset.

## **Data model:**

Stable catalog data is separate from data that changes every term. This is PostgreSQL syntax.

```sql
CREATE TABLE departments (
  id    BIGINT PRIMARY KEY,
  code  TEXT NOT NULL UNIQUE,            -- 'CS'
  name  TEXT NOT NULL
);

CREATE TABLE students (
  id             BIGINT PRIMARY KEY,
  university_id  TEXT NOT NULL UNIQUE,
  email          TEXT NOT NULL UNIQUE,
  full_name      TEXT NOT NULL
);

CREATE TABLE instructors (
  id             BIGINT PRIMARY KEY,
  department_id  BIGINT NOT NULL REFERENCES departments(id),
  email          TEXT NOT NULL UNIQUE,
  full_name      TEXT NOT NULL
);

CREATE TABLE courses (
  id             BIGINT PRIMARY KEY,
  department_id  BIGINT NOT NULL REFERENCES departments(id),
  course_code    TEXT NOT NULL,          -- 'CS101'
  title          TEXT NOT NULL,
  description    TEXT,
  credits        NUMERIC(3,1) NOT NULL CHECK (credits >= 0),
  UNIQUE (department_id, course_code)
);

CREATE TABLE terms (
  id                      BIGINT PRIMARY KEY,
  name                    TEXT NOT NULL UNIQUE,   -- 'Fall 2026'
  registration_opens_at   TIMESTAMPTZ NOT NULL,
  registration_closes_at  TIMESTAMPTZ NOT NULL,
  drop_deadline_at        TIMESTAMPTZ NOT NULL,
  CHECK (registration_opens_at < registration_closes_at)
);

CREATE TABLE sections (
  id              BIGINT PRIMARY KEY,
  course_id       BIGINT NOT NULL REFERENCES courses(id),
  term_id         BIGINT NOT NULL REFERENCES terms(id),
  instructor_id   BIGINT REFERENCES instructors(id),   -- may be assigned later
  section_code    TEXT NOT NULL,                       -- '001'
  capacity        INTEGER NOT NULL,
  enrolled_count  INTEGER NOT NULL DEFAULT 0,
  status          TEXT NOT NULL CHECK (status IN ('DRAFT','OPEN','CLOSED','CANCELLED')),
  opens_at        TIMESTAMPTZ,                         -- NULL means use the term
  closes_at       TIMESTAMPTZ,
  version         INTEGER NOT NULL DEFAULT 1,          -- changes on admin edits only
  UNIQUE (course_id, term_id, section_code),
  CHECK (enrolled_count >= 0 AND enrolled_count <= capacity)
);

CREATE TABLE section_meetings (
  id           BIGINT PRIMARY KEY,
  section_id   BIGINT NOT NULL REFERENCES sections(id),
  day_of_week  SMALLINT NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
  starts_at    TIME NOT NULL,
  ends_at      TIME NOT NULL,
  room         TEXT,
  CHECK (starts_at < ends_at)
);

CREATE TABLE enrollments (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  student_id   BIGINT NOT NULL REFERENCES students(id),
  section_id   BIGINT NOT NULL REFERENCES sections(id),
  status       TEXT NOT NULL CHECK (status IN ('ENROLLED','DROPPED')),
  enrolled_at  TIMESTAMPTZ NOT NULL,
  dropped_at   TIMESTAMPTZ,
  UNIQUE (student_id, section_id)
);

CREATE TABLE enrollment_events (          -- append-only history, also the outbox
  id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  enrollment_id  BIGINT NOT NULL REFERENCES enrollments(id),
  event_type     TEXT NOT NULL,           -- 'ENROLLED' or 'DROPPED'
  actor_id       BIGINT NOT NULL,
  created_at     TIMESTAMPTZ NOT NULL,
  published_at   TIMESTAMPTZ
);

CREATE TABLE idempotency_keys (
  actor_id         BIGINT NOT NULL,
  key              TEXT NOT NULL,
  request_hash     TEXT NOT NULL,         -- hash of method, path and body
  response_status  INTEGER,
  response_body    JSONB,
  created_at       TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (actor_id, key)
);
```

An `admin_audit` table records who changed which section, with the old and new values.

**Indexes:** Each index answers a named query.

| Index | Query it serves |
|---|---|
| Unique `courses(department_id, course_code)` | Find a course by department and code |
| `sections(term_id, course_id)` | Browse a term, or list the sections of one course |
| Unique `enrollments(student_id, section_id)` | Block duplicates, and list one student's enrollments |
| `enrollments(section_id) WHERE status = 'ENROLLED'` | Produce a roster, and check the seat count |
| `sections(instructor_id, term_id)` | Show an instructor's schedule |
| `section_meetings(section_id)` | Load the meeting times |
| Text index on course title and description | Keyword search |
| `enrollment_events(id) WHERE published_at IS NULL` | Find events that still need publishing |

**Indexes I would skip:** A `sections(term_id, status)` index filters poorly, because most sections in a term are open. An `enrollments(student_id, status)` index adds little, because one student has only a few dozen rows in a whole degree.

## **Architecture:**

```
 Browser / app
      |
 Load balancer, rate limit per student
      |
 Registration service (stateless, several copies)
      |                         |
      | enroll, drop, admin,    | search
      | my enrollments          v
      |                    Cache (TTL 5 s) --miss--> Read replica
      v                         ^                        ^
 PostgreSQL primary ------------|---- replication -------+
      |  sections, enrollments, |
      |  keys, events (outbox)  |
      v                         |
 Outbox publisher --------------+--> email, analytics, audit
```

- One service is enough. Enrollments and seat counts must change in one transaction, so splitting them across services would add risk and bring no benefit.
- "My enrollments" reads from the primary, so a student sees a new enrollment at once.
- Search reads the cache and then a replica. It never decides whether a seat is free.

## **Deep dives:**

### 1. Enrolling without overselling

**The bug to avoid:** Two requests both read 29 of 30, both decide that a seat is free, and both write. The check and the write must be one atomic step.

```sql
BEGIN;
SET LOCAL lock_timeout = '2s';

-- 1. Claim the idempotency key.
INSERT INTO idempotency_keys (actor_id, key, request_hash, created_at)
VALUES (:student, :key, :hash, now())
ON CONFLICT DO NOTHING;
-- No row inserted: compare the hash, then return the stored response.

-- 2. Read the section, its window, and any enrollment this student has.
SELECT s.status, s.capacity, s.enrolled_count, e.id, e.status AS my_status,
       COALESCE(s.opens_at,  t.registration_opens_at)  AS opens_at,
       COALESCE(s.closes_at, t.registration_closes_at) AS closes_at
FROM sections s
JOIN terms t ON t.id = s.term_id
LEFT JOIN enrollments e ON e.section_id = s.id AND e.student_id = :student
WHERE s.id = :section;
-- In this order: missing gives 404, my_status ENROLLED gives 200,
-- then outside the window, not OPEN, or full gives 409.

SAVEPOINT before_enroll;

-- 3. Create the enrollment, or reactivate a dropped one.
INSERT INTO enrollments (student_id, section_id, status, enrolled_at)
VALUES (:student, :section, 'ENROLLED', now())
ON CONFLICT (student_id, section_id) DO UPDATE
   SET status = 'ENROLLED', enrolled_at = now(), dropped_at = NULL
   WHERE enrollments.status = 'DROPPED'
RETURNING id;
-- No row: another request enrolled this student first, so return 200.

-- 4. Take the seat. This statement protects the capacity.
UPDATE sections
SET enrolled_count = enrolled_count + 1
WHERE id = :section AND status = 'OPEN' AND enrolled_count < capacity;
-- No row: ROLLBACK TO before_enroll, read the reason, and return 409.

-- 5. Insert the event row, save the response under the key, and commit.
COMMIT;
```

**Why it is safe:** The update in step 4 locks the section row. A second request waits for that lock. Under PostgreSQL's default `READ COMMITTED` level, it then checks the `WHERE` clause again on the newest row. If the last seat is gone, it updates nothing. The `CHECK` constraint is a second guard against a bug in some other code path.

**What each step is for:** The full check in step 2 is only a shortcut. It rejects late requests without taking the row lock. Step 4 is the check that counts.

**Lock order:** Enroll and drop both touch the enrollment row first and the section row second. If they used opposite orders, an enroll and a drop from the same student could deadlock. On MySQL I would lock the section row first in both paths. InnoDB's foreign key check takes a shared lock on the section, and two transactions that both try to upgrade that lock can deadlock.

**Alternatives:**

| Method | Benefit | Cost |
|---|---|---|
| Conditional update (chosen) | It is one statement with a short lock | The reason for a failure needs a second read |
| `SELECT ... FOR UPDATE`, then check and write | The logic is easy to read, and complex rules fit well | The lock is held across extra round trips |
| Optimistic version column | It holds no lock between the read and the write | Most requests fail and retry on a popular section |
| `SERIALIZABLE` isolation | It also covers rules that span several rows | The application must retry aborted transactions |
| One row per seat, with `SKIP LOCKED` | Many requests can proceed in parallel | It adds rows, and capacity changes become harder |
| Counter in Redis | It is very fast | Two stores can disagree after a crash |

### 2. Idempotency

Three cases look alike, and each one needs its own protection.

| Case | Protection | Result |
|---|---|---|
| The network retries the same request | Same key, stored response | The original answer is returned |
| Two copies of one request run together | The key's primary key makes the second wait | The second reads the stored answer |
| The student clicks again, with a new key | Unique `(student_id, section_id)` | 200 with the existing enrollment |

- **Crash safety:** The key row commits with the enrollment. If the server crashes before the commit, both disappear and a retry starts clean. If it crashes after the commit, the retry reads the stored answer.
- **Stored rejections:** Answers such as `SECTION_FULL` are stored too. Suppose a delayed copy of a rejected request arrives after a seat opens. It must not enroll a student who was already told no. A deliberate new attempt uses a new key.
- **Answers not stored:** The 404, validation and 5xx answers are not kept. The transaction rolls back, and the client may retry with the same key.
- **Expiry:** Keys expire after 48 hours. That is far longer than any client retry. The unique constraint still blocks a double enrollment after that.

### 3. Dropping exactly once

```sql
UPDATE enrollments
SET status = 'DROPPED', dropped_at = now()
WHERE student_id = :student AND section_id = :section AND status = 'ENROLLED'
RETURNING id;
-- The service checks the drop deadline before this step, inside the same transaction.

-- Run this only if the first statement returned a row.
UPDATE sections SET enrolled_count = enrolled_count - 1 WHERE id = :section;
```

Only the request that moves the row from `ENROLLED` to `DROPPED` gives the seat back. A repeat finds no active row, so it returns 204 and leaves the count alone. The drop also carries a key. Without one, a delayed copy of an old drop could remove a student who has since enrolled again.

### 4. Administrator changes

```sql
UPDATE sections
SET capacity = :new_capacity, version = version + 1
WHERE id = :section AND version = :expected AND enrolled_count <= :new_capacity;
```

This update uses the same row lock as enrollment, so a capacity cut cannot race with an enroll. If it changes no row, a follow-up read tells a stale version from a capacity that is too low. The system never removes students silently. An administrator who needs a smaller section must drop students explicitly.

### 5. Search and the read model

Search joins sections, courses, departments and instructors. A term has only about 6,250 sections, so indexed queries on a replica are enough at first. A 5 second cache absorbs repeated searches during the rush. An administrator's edit also clears the affected entries. Course details can be cached for longer than seat counts, because they rarely change.

I would add a search engine only when ranking or typo tolerance matters. The outbox events would feed it after each commit. Administrator edits would need events of the same kind, because `enrollment_events` covers only enrolls and drops.

## **Trade-offs:**

- **Stored count or `COUNT(*)`:** `enrolled_count` duplicates information in `enrollments`. I accept that because it gives one row to lock and makes seat display cheap. The cost is possible drift, so a nightly job compares both numbers.
- **Normalized core:** Course title and instructor name live in one table each. Copies exist only in the cache or the search index, and both can be rebuilt.
- **Reactivating the row or adding a new one:** One row per student and section keeps the unique constraint simple. The event table holds the history. The other choice is a partial unique index on active rows, which keeps one row per attempt.
- **200 or 409 for a student who is already enrolled:** I return 200 because the student's goal is met. A 409 is reasonable if the client must know that nothing new happened.
- **Consistency over availability for writes:** If the primary is down, enrollment stops for a short time. Overselling a class is harder to repair than a brief outage. Search keeps working from the replica.
- **One database or shards:** The estimate shows about 50 MB per term, so sharding would add cost with no gain. If many universities shared the system, I would partition by university.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The service crashes during a transaction | The database rolls everything back | The client retries with the same key |
| The commit succeeds but the reply is lost | The client does not know the result | A retry returns the stored answer |
| The primary fails | Writes pause | Promote the synchronous standby, which has every committed row |
| The cache fails | More load reaches the replica | Limit search traffic, and keep enrollment separate |
| The replica falls behind | Search shows old seat counts | Show "updated at", and alert on the lag |
| One popular section has a long lock queue | Requests time out | Return 503 with `Retry-After`, and add an admission queue |
| The outbox publisher stops | Emails and the search index are late | Events stay in the table and are sent later |
| The publisher sends an event twice | A consumer sees a duplicate | Consumers ignore event ids they have already handled |

**Metrics to watch:**

- Enroll latency at the 50th and 99th percentile, and time spent waiting for locks.
- Enroll results by code. A jump in `SECTION_FULL` is normal in the rush, but a jump in `TRY_AGAIN` is not.
- Reuse of keys with a different request, which points to a client bug.
- Replica lag, cache hit rate and the age of the oldest unpublished event.
- Sections where `enrolled_count` differs from the real count. This number should be zero, and any other value pages someone.

**Tests before launch:** Send 1,000 parallel enrolls from different students to a section with 30 seats, and expect exactly 30 successes. Send one request 100 times with the same key, and expect one enrollment. Mix enrolls and drops from the same students, and check the three rules at the end.

## **Follow-ups:**

The report lists no technical follow-ups. These are likely ones, with short answers.

1. **Waitlist:** Add `waitlist_entries(section_id, student_id, position, status)`. When a student drops, the same transaction gives the seat to the first eligible person, and `enrolled_count` does not change. The drop locks the section row before it reads the list, so two drops cannot promote the same person. New students join the waitlist whenever it is not empty, so nobody can skip the line.
2. **Prerequisites:** Add `course_prerequisites(course_id, required_course_id)` and a table of completed courses. Check them before taking the seat, because they do not depend on the race for seats.
3. **Time conflicts and credit limits:** These rules cover several of a student's enrollments. Two parallel requests for different sections could each pass alone and break the rule together. I lock a `student_terms(student_id, term_id)` row first, so one student's changes run one at a time. The lock order becomes student, enrollment, section.
4. **Swap:** One transaction takes the seat in B and drops A. If B is full, everything rolls back and the student keeps A. Two students can swap in opposite directions, so I update the enrollment rows and then the section rows in id order to avoid a deadlock.
5. **A very popular section:** The section row becomes the limit, because its updates run one at a time. At 2 ms each, the ceiling is about 500 per second. I would first shorten the lock by sending the steps in one round trip. Next I would give student groups different opening times. After that, I would put an admission queue in front of the service.
6. **Capacity lowered below enrollment:** The conditional update rejects it with `CAPACITY_BELOW_ENROLLMENT`.
7. **Drop and enroll again:** The upsert reactivates the old row if a seat is free, and a new event records it.
8. **Two instructors for one section:** Replace `instructor_id` with a `section_instructors(section_id, instructor_id, role)` table.
9. **Clock at the deadline:** The database clock decides, and the start of the transaction is the time that counts. A request that waits for a lock is not punished for the wait.

## **What a strong answer shows at each level:**

- **Intern (the reported level):** The candidate separates course from section, chooses sensible keys, and defines clean REST paths. They spot the last-seat race and fix it with one atomic update in a transaction. They add the unique constraint and know the main error codes.
- **New graduate or junior:** The candidate also handles retries with an idempotency key, drops exactly once, and ties each index to a query. They explain why search can be stale and enrollment cannot.
- **Senior:** The candidate also covers lock order, isolation level, stored rejections, capacity cuts and the admission queue. They use arithmetic to argue against sharding, and they plan the reconciliation job and the load test.

**Common mistakes:** Weak answers put capacity on the course, or check seats in application code before writing. Others trust a cached seat count, or let the client send a student id. Some add queues and shards before the schema is finished.
