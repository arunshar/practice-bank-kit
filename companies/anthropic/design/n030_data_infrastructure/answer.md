# n030: Design answer

**Short version:** All sources land in one lakehouse on object storage. A streaming path feeds a few live views, and an hourly batch path produces the certified tables. Both paths use the same transform code. Every column carries a sensitivity label from its first write, and one policy service decides what each reader sees. Every table is checked before readers see it, so bad data stays in the stage where it appeared.

**The key trade-off to state first:** One shared platform gives every group the same numbers, but it also puts sensitive data near many readers. I keep one platform for definitions, catalog and policy. I keep the most sensitive content in a separate account with separate keys.

**Suggested pacing for 55 minutes:** Spend 6 minutes on questions, 6 on scale, 5 on the API and data model, 10 on the diagram, 20 on deep dives and 8 on failures, growth and trade-offs. Access control deserves the longest deep dive, because it is what separates this question from a plain pipeline.

**Clarify:**

| Question | Default |
|---|---|
| Who reads the data, and what decision do they make with it? | Six groups, listed below |
| Which data needs minutes, and which can wait for a day? | Live operations and customer usage need minutes |
| Which numbers must be exact? | Usage and revenue in the certified daily tables |
| What is the most sensitive data, and must it enter the platform at all? | User content, only where policy and the user's settings allow it |
| How late can data arrive, and how far back do we recompute? | 7 days late, and 400 days back |
| Are there deletion and location rules? | Deletion within 30 days, and regional data stays in its region |

I turn the word "stakeholders" into a table, because the table decides the rest of the design.

| Group | Needs | Freshness | Most sensitive class allowed |
|---|---|---|---|
| Finance | Exact totals that never change silently | Daily | C2 |
| Product analysts | Ad hoc SQL over behavior | Hourly | C2, by region |
| Researchers | Large scans of approved data sets | Daily | C2, plus approved extracts |
| Safety reviewers | A few records for one open case | Minutes | C4, by case |
| Customers | Their own usage, by API | 5 minutes | Own organization only |
| On-call engineers | Live error and volume metrics | 2 minutes | C1 |

**Sensitivity classes:**

| Class | Content | Default access |
|---|---|---|
| C1 | Aggregates with no person or customer in them | All employees |
| C2 | Business data, and rows about a person under a random token | Team grant |
| C3 | Direct identifiers, such as an email address | Named purpose, with an expiry date |
| C4 | User content, such as a message | One case at a time, with approval |

**Scale:**

These are planning figures from the Assumptions list. The report gives no numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| Events, average | 10B / 86,400 s | about 116,000 per second |
| Events, peak | 115,741 x 5 x 1 KB | about 579,000 per second, or 579 MB/s |
| Content, peak | 200M / 86,400 s x 5 x 10 KB | about 11,600 per second, or 116 MB/s |
| Database changes, peak | 500M / 86,400 s x 10 x 1 KB | about 58,000 per second, or 58 MB/s |
| Total into the log, peak | 579 + 116 + 58 | about 753 MB/s |
| Raw data per day | 10 + 2 + 0.5 + 0.5 TB | 13 TB |
| Structured data stored per day | 11 TB / 5 for compressed Parquet | 2.2 TB |
| Raw layer, 400 days | 2.2 TB x 400 | 880 TB |
| Curated layer, 400 days | about the same size | 880 TB |
| Aggregates, 3 years | 5% x 2.2 TB x 1,095 | about 120 TB |
| Content, 30 days | 2 TB / 3 x 30 | 20 TB |
| Lake total | 880 + 880 + 120 + 20 | 1,900 TB |
| Message log | 10.5 TB x 7 days x 3 copies + 2 TB x 3 days x 3 copies | about 239 TB before compression |

The storage price already covers the internal copies of an object store, so I use a replication factor of 1 for the lake and 3 for the log.

**Cost tiers:** The prices are planning values of $23 per TB-month for the hot tier and $4 for the cold tier.

- Raw data older than 30 days moves to the cold tier. That is 2.2 TB x 370 = 814 TB.
- The remaining 1,086 TB stay hot.
- The storage bill is 1,086 x $23 + 814 x $4, or about $28,000 per month. Keeping everything hot would cost about $44,000.
- I keep curated data hot even when it is old. The deletion job in deep dive 5 rewrites it twice a month, and the read fees of a middle tier would cost more than the tier saves.

**Fleet sizes:** The rates per machine are guesses that a load test must confirm.

- **Partitions:** At 5 MB/s per partition, 579 MB/s of events needs 116 partitions. I create 256.
- **Brokers:** Three copies turn 753 MB/s into about 2,260 MB/s of writes. At 100 MB/s per broker that needs 23 brokers. I run 36 over three zones, so the loss of a zone leaves 24.
- **Stream workers:** These run the live job and the raw writers. At 10,000 records per second per core, a peak of 648,000 needs 65 cores. I run 160.
- **Catch-up:** A one-hour outage at peak leaves about 2.3 billion records. The spare capacity is about 952,000 per second, so the job catches up in about 41 minutes.
- **Interactive queries:** 20,000 queries in 8 hours, with a peak of 3 times the average, is about 2 per second. At 30 seconds each, about 63 run at once. If each scans 50 GB, the peak scan rate is 104 GB/s. At 100 MB/s per core that needs about 1,000 cores.

**What the numbers say:** The queries scan 20,000 x 50 GB, or 1 PB per day. At a planning price of $5 per TB, that is $5,000 per working day. It is far more than the storage bill, so good partitions and prebuilt aggregates save more money than storage tiers do.

**API:**

```text
POST /v1/events                       batched and compressed
  {"events": [{"event_id", "event_type", "schema_version",
               "event_time", "org_id", "person_id?", "payload"}]}
  202 {"accepted": 98, "quarantined": 2}    sent only after the durable write
  429 or 503 with Retry-After               the client keeps the batch

PUT  /v1/datasets/{name}/contract
  {"owner", "schema", "keys", "freshness_target", "retention_days",
   "columns": {"email": {"class": "C3", "tag": "contact"}}}
  409 if the change breaks readers, 422 if a column has no class

POST /v1/access-requests
  {"dataset", "max_class", "purpose", "region", "case_id?", "expires_at"}
  202 {"request_id", "approver"}

POST /v1/backfills
  {"dataset", "from", "to", "code_version", "dry_run": true}
  202 {"backfill_id", "estimated_cost", "downstream_datasets": [...]}
POST /v1/backfills/{id}/publish             needs passed checks and an owner

GET  /v1/usage?from=&to=&group_by=model     customer API
  200 {"rows": [...], "certified_through": "2026-09-06T00:00Z", "as_of": "..."}
```

The customer API takes the organization from the signed credential. It never accepts an `org_id` parameter, because a customer could then change it.

Employees use SQL through a query engine, or Spark through the governed catalog. Vendor files arrive in a landing bucket with a manifest of row counts and checksums. The loader waits for the manifest, so it never reads half a file.

**Data model:**

| Layer | Content | Partitioned by | Write rule |
|---|---|---|---|
| Bronze (raw) | The record as received, with identifiers encrypted, plus source position and arrival time | Arrival date and source | Append only |
| Silver (curated) | Typed, valid rows with one row per event | Event date, then buckets of `person_token` | Merge by key |
| Gold (aggregates) | Certified metrics and tables for one group of readers | Event date | Replace whole partitions |
| Quarantine | Rejected records with a reason code | Arrival date and source | Append only, 14 days, few readers |
| Restricted store | C4 content in a separate account | Arrival date | Append only, 30 days |

I use Parquet files with Apache Iceberg tables. Parquet reads only the columns that a query needs. Iceberg adds atomic commits, schema changes, snapshots and branches.

Bronze uses arrival time, so each run can find exactly what is new. Silver uses event time, because people filter on it.

```text
column_label (dataset, column, class, tag, set_by, reviewed_at)
access_grant (principal, dataset_or_tag, max_class, purpose,
              regions, case_id, expires_at, approver)
person_vault (person_token, encrypted_identity, key_id, region, deleted_at)
audit_event  (time, principal, on_behalf_of, query_id, tables, columns,
              max_class, purpose, policy_version, rows_returned, decision)
run          (run_id, dataset, data_interval, code_sha, input_snapshots,
              output_snapshot, rows_in, rows_out, duplicates, quarantined, status)
```

**Architecture:**

```text
  Services and apps      Databases         Vendor files
        |                    |                  |
  Ingest gateway        CDC connector      Landing bucket
        |                    |                  |
        +--- contract check, label check, protect identifiers ---> Quarantine
        |                    |                  |
        v                    v                  |
  +------------------------------------+        |
  | Message log (Kafka)                |        |
  +------------------------------------+        |
     |            |              |              |
     | content    | live only    | all structured data
     v            v              v              v
 Restricted    Stream job     +--------------------------+
 store (C4,       |           | Bronze, by arrival time  |
 own account,     |           +--------------------------+
 own keys)        |                       | hourly batch
     |            |    shared metric      v
     |            |<---- library --->  Silver, by event time
     |            |                       |
     |            |                       v
     |            |              Gold on a branch
     |            |                       | checks pass
     |            v                       v
     |      Serving store <------- Gold published
     |      (live + certified)            |
     |            |                       |
  ===|============|=======================|=====  policy enforcement
     |            |                       |
 Review tool   Usage API,          SQL engine, governed Spark,
 (by case)     live dashboards     approved extracts

 Control plane: catalog, labels, policy service, lineage, audit, cost
```

**The path of one event:**

1. The gateway checks the credential, the contract and the labels. It replaces the person ID with a random token and writes to the log. It then returns 202.
2. The stream job adds the event to the live view within 2 minutes.
3. A separate writer job appends the event to bronze every 5 minutes.
4. The hourly batch merges it into silver and rebuilds the gold partitions that changed.
5. Checks run on a branch. If they pass, one atomic commit makes the new version visible.

**Component choices:**

| Need | Choice | When I would change it |
|---|---|---|
| Buffer | Kafka, for replay and many readers | A managed log for a small team |
| Stream | Flink, for event time and large state | Spark streaming if the team knows only Spark |
| Batch | Spark | SQL in the warehouse if all transforms are simple |
| Tables | Iceberg on object storage. Delta Lake fills the same role | A closed warehouse such as Snowflake if nobody needs Spark or Python |
| Interactive SQL | Trino or a warehouse that reads Iceberg | Follow the team's skills |
| Serving store | ClickHouse, for 1,000 requests per second | A key-value store if every query is one lookup |

**Deep dives:**

### 1. Access control for rows and columns

I separate three jobs. The catalog knows the labels, the policy service makes a decision, and the engine enforces it.

**Roles or attributes:** Role-based rules (RBAC) attach rights to a job role. Attribute-based rules (ABAC) compare facts about the user, the data and the purpose. With 40 teams, 4 regions and 4 classes, a pure role model could need 640 roles. With attributes, the same intent is a few rules:

```text
allow read of a column  if user.max_class >= column.class
                        and grant.purpose is in dataset.allowed_purposes
                        and grant is not expired
filter rows             where row.region is in grant.regions
mask column             if column.class > user.max_class
```

I use roles for a simple base, such as "finance analyst". I use attributes for region, class, purpose and expiry. The cost is that attribute rules are harder to read, so I give owners a tool that answers "who can read this column, and why".

**What the engine runs:** An analyst with an EU grant writes `SELECT * FROM usage`. The engine rewrites it.

```sql
SELECT org_id, region, person_token, NULL AS email, tokens
FROM usage
WHERE region IN ('EU');
```

This returns the rows p2 and p3 from the sample data, with no email address.

**The bypass problem:** A filter in the SQL engine is useless if a person can open the Parquet file directly. Nobody gets a storage credential for a governed bucket. Spark reads through a service that filters rows and masks columns before it returns data. Only trusted platform jobs read files, and they use a service identity.

**Views and caches can leak:** A prebuilt view holds data from rows that its reader may not see. Three rules prevent this.

- Each derived column inherits the highest class of its inputs. Only a reviewed transform can lower the class.
- A view keeps the columns that the row filter needs, such as `region` and `org_id`. A view without them is granted only to readers who may see all rows.
- The result cache includes the policy version and the reader's scope in its key. Dashboards run with the identity of the person who looks at them.

**Small groups:** A count for a group of two people can reveal a person. C1 tables hide groups with fewer than 20 people. This is a basic protection, because a reader can still subtract two similar results. For wide release I would add query limits or noise.

**C4 content:** A reviewer opens a case, gives a reason and gets access to the records of that case for 24 hours. The review tool shows records one at a time and offers no bulk export. An emergency path exists for incidents. It alerts the data owner at once and needs a review the next day.

**Revocation:** Engines refresh a cached decision after 60 seconds. When the policy service is down, they may keep using a cached decision for C1 and C2 data for up to 5 minutes. Data credentials live for 10 minutes, so a revoked grant stops within 15 minutes even during an outage.

**Audit:** Every allowed or denied read of C2 or higher writes an audit event to a separate account. Platform administrators cannot change that log. For C3 and C4, the read fails if the audit event cannot be stored.

### 2. A personal field from source to deletion

1. **Contract:** The owner declares `email` as C3. A field without a class is rejected in the source team's CI.
2. **Scan:** A scanner samples new data and looks for emails, phone numbers and similar patterns. It can raise a class and alert the owner. It can never lower one.
3. **Protection:** The gateway asks the vault for the person's random token. The email is encrypted with that person's key before it reaches the log.
4. **Silver:** Tables hold the token only. A token still points to a person, so these rows stay C2 and are not anonymous.
5. **Use:** A job that really needs the email, such as a billing notice, calls the vault with a purpose. The call is audited.
6. **Deletion:** The vault row and the key are destroyed. Deep dive 5 covers the rest.

The gateway keeps recent tokens in memory. If the vault is down, events of known people continue. Events of unknown people go to a restricted holding topic, encrypted with a platform key, and they are processed later.

### 3. Lambda or Kappa

A Lambda design runs a batch path and a stream path. Its weakness is two versions of the logic. A Kappa design has one stream path and repairs history by replaying the log.

Pure Kappa needs a long log. Keeping 400 days would take 10.5 TB x 3 x 400, or 12,600 TB on broker disks. Bronze holds the same history in 880 TB of cheap storage.

I choose a hybrid. The stream path is small and covers only the live views. The batch path reads bronze and produces the certified tables. I control the known weakness in three ways.

- **Shared code:** Both paths import the metric rules from one versioned library.
- **Parity test:** CI runs one fixed input through both paths. It contains duplicates, late rows and broken rows.
- **Daily comparison:** A job compares live and certified values. A gap above 0.5% that late data does not explain opens an alert.

A view shows certified data up to `certified_through` and live data after it. It never adds the two together.

If the interviewer says that every reader accepts hourly data, I remove the stream path and keep the rest.

### 4. Safe replay, late data and broken records

I promise at-least-once delivery and correct results after repeated writes.

- **Bronze:** The commit stores the stream position. A restarted job sees that the batch is already there.
- **Silver:** A merge by `event_id` ignores a repeated event. Database changes merge by primary key and keep only the newest log position, so an old update cannot undo a delete.
- **Gold:** The job replaces whole partitions. It never adds to an existing number.
- **Live view:** The job writes the full value for a window, so a second write changes nothing.

**Duplicates in the stream:** The job remembers event IDs for 2 hours. At peak that is 579,000 x 7,200, or about 4.2 billion IDs. At 40 bytes each this is 167 GB, or about 1 GB per core, so it sits in a disk-backed state store.

**Sample data:** The live value is 150, because the second e2 is dropped and e3 is in quarantine. The event e4 arrives after the live limit. The next hourly run finds it in bronze, rebuilds that hour and publishes 180.

**Schema changes:** A new optional field is accepted once it has a class. A rename, a narrower type or a new meaning is rejected, and the owner publishes a new version beside the old one. Old clients keep sending the old version for months, so both must work.

**Dead letters:** A record that cannot be parsed fails every time, so it goes to quarantine without a retry. It keeps its reason and source position, and a fixed parser can process it again. Quarantine can hold unknown personal data, so it is treated as C4. If more than 1% of a source fails, that source stops publishing and its owner is paged.

### 5. Deletion in every copy

| Copy | Method | Time |
|---|---|---|
| Vault | Destroy the person's key and mapping | Same day |
| Message log | Identifiers and content are unreadable without the key, and the log expires | 7 days at most |
| Restricted store | Content is encrypted with the person's key | Same day |
| Bronze | Identifiers are unreadable without the key | Same day |
| Silver and gold tables with tokens | Rewrite files twice a month, then expire snapshots after 7 days | About 23 days |
| Extracts | Each has an expiry of 14 days and is rebuilt without the person | 14 days |
| Quarantine and holding topic | Records expire, and a quarantined record may be too broken to encrypt by person | 14 days at most |
| Serving store | Live values expire, and certified values are reloaded after the gold rewrite | About 23 days |

Destroying a key protects the cold raw files without rewriting 814 TB. The remaining raw rows still contain a random token and behavior, so the privacy team must agree that this is enough. If it is not, bronze also needs rewriting, and I would shorten its retention.

A full rewrite of silver reads 880 TB. At 20 MB/s per core that is about 12,000 core-hours, so two runs per month equal about 34 cores working all the time. Every backfill applies the deletion list, so it cannot bring a person back. Key backups must expire inside the same 30 days, or the deletion is not real.

### 6. The blast radius of bad data

- **Before publishing:** Each run writes to a branch. The checks cover uniqueness, null rates, row counts by source and version, and totals against the source system. A failure blocks the publish, and readers keep the last good version with a "late" mark.
- **Row accounting:** Rows read must equal rows merged plus duplicates, stale changes and quarantined rows. Any other result means silent loss.
- **By domain:** Billing, product and safety data have separate jobs, compute pools and quotas. A bad product event cannot delay an invoice.
- **After publishing:** Lineage lists every table, extract and dashboard built from the bad snapshot. The platform marks them, moves readers back to the previous snapshot and tells the owners.

An Iceberg commit is atomic for one table, and many catalogs offer no commit across tables. When several tables must change together, readers use views that point to one release number, and that number changes last.

### 7. Backfill of 90 days

1. Fix the code and run a dry run that lists partitions, cost and downstream tables.
2. Read bronze up to a fixed snapshot, and write to a branch in a separate compute pool.
3. Compare old and new values by day, and ask the owner to approve the difference.
4. Pause the hourly job for this table, process what arrived since the snapshot, and check again.
5. Publish the affected partitions in one commit, restart the hourly job, and rebuild downstream tables in order.
6. Keep the old snapshot for 7 days for a rollback.

Ninety days of events is 180 TB compressed. At 20 MB/s per core the scan is 2,500 core-hours. I plan three times that for shuffles, so 1,000 cores need about 7.5 hours. The part older than 30 days is cold, so I check restore time and read fees first.

The rollback snapshot can contain a person who was deleted that week. Its 7-day life keeps it inside the 30-day limit.

### 8. Partitions, small files and prebuilt views

The bronze writer commits 288 times per day with 160 tasks. That makes about 46,000 event files per day at about 43 MB each. A compaction job rewrites closed hours into files of 512 MB, which leaves about 3,900. I do not partition by event type or by person, because that would create millions of tiny files.

I build a gold view when many queries repeat the same scan. The query log shows which ones. Each view has an owner, a refresh rule and an expiry, and an unread view is removed after 90 days.

One very large customer can hold a big share of the rows. Sums are safe because Spark combines rows before the shuffle. Large joins use adaptive splitting first and a salted key second.

### 9. Telemetry names that do not match

This is the reported variant, and n031 covers it fully. My position has four parts.

- **Keep the raw name:** Bronze stores the name exactly as the client sent it. A wrong mapping can then be undone.
- **Use an explicit alias table:** Each row maps a raw name, client version range and unit to one canonical metric. An owner approves the row, and the table is versioned.
- **Apply one table twice:** The stream uses it for new data. For old data, a view applies it at read time first, and a backfill makes it permanent once the mapping is stable.
- **Let a model suggest only:** Similar names can mean different things, such as latency in seconds and latency in milliseconds. A tool may propose matches, and a person approves them.

If one client sends both the old and the new name, a plain mapping counts the event twice. The merge therefore uses the client, the time and the canonical name, and it keeps one value. Unknown names stay visible under an "unmapped" metric, and new names must pass a registry check.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Lakehouse over a closed warehouse | One copy for SQL, Spark and Python | We must run compaction, the catalog and file-level protection |
| Hybrid over pure Kappa | Cheap history and simple backfills | Two paths that need parity tests |
| Attribute rules on top of roles | Few rules for many teams and regions | Harder to explain, so we need an explain tool |
| Random token from a vault over a keyed hash | Deleting the mapping breaks the link | The gateway depends on a lookup |
| Separate account for C4 | A mistake in the main lake exposes no content | Joining content with usage needs a special job |
| Block on a failed check | Readers do not see bad numbers | Data is sometimes late |
| Close C3 and C4 when policy is down | No accidental exposure | Reviewers wait during an outage |
| Three data layers | Replay and clear ownership | About twice the storage of raw data alone |

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| A broker zone is lost | 24 brokers remain and writes continue | Replace brokers and watch replication |
| The stream job stops | Live views go stale, and the log keeps the data | Restart from the checkpoint. Catch-up takes about 41 minutes after one hour |
| The database connector stops | The source database keeps its log, and its disk can fill | Page early on log size, and take a new snapshot if the slot is dropped |
| The hourly job fails | Gold keeps the last good version | Retry temporary errors, then page the owner |
| The policy service is down | Engines use cached decisions for C1 and C2 for up to 5 minutes. C3 and C4 close at once | Run it in three zones |
| The vault is down | New people wait in the holding topic | Process the topic after recovery |
| A column has the wrong class | People read data that they should not see | Follow-up 4 gives the steps |
| A heavy query uses all capacity | Other groups wait | Separate pools, scan limits and a kill rule |
| A release drops events without an error | Jobs succeed and the numbers are wrong | The volume check by version finds it |

| Signal | First threshold, tuned later |
|---|---|
| Freshness per dataset | Page when a live view is over 5 minutes old |
| Consumer lag | Page above 10 minutes, long before the 3-day content limit |
| Row accounting | Page when the counts do not balance |
| Quarantine rate | Warn at 0.1%, block at 1% |
| Live against certified value | Alert above 0.5% |
| Critical path to 06:00 UTC | Warn at 04:30 if the predicted finish is late |
| Access denials and unusual C3 or C4 reads | Alert security when a reader is far above normal |
| Columns without a reviewed class | The target is zero |
| Age of the oldest open deletion request | Page at 25 days |
| Cost per owner | Warn at 80% of the budget |

I monitor each group's promise and do not stop at job status, because a job can succeed with an empty output.

**Follow-ups:**

1. **Lambda or Kappa:** I use a hybrid with a small stream path. Deep dive 3 gives the storage numbers.
2. **SQL and Spark readers:** Both go through the same policy service, and nobody has direct file access. Deep dive 1 covers the bypass.
3. **Roles or attributes:** Roles set the base, and attributes handle region, class, purpose and expiry.
4. **A column with the wrong class:** I raise the class first, which closes access within 15 minutes. I use lineage to find derived tables and extracts, and I raise those too. The audit log shows who read the column. Security and privacy owners decide on notices. Then I rewrite the data, expire the snapshots, and add the missed pattern to the scanner.
5. **One personal field:** Deep dive 2 follows it through six steps.
6. **Ninety corrupted days:** I move readers back to the last good snapshot if one exists. I then follow deep dive 7.
7. **Deleting a person:** I destroy the key for raw copies and rewrite the curated tables. Deep dive 5 lists every copy.
8. **Policy service down:** C1 and C2 readers with a cached decision continue for up to 5 minutes. Everyone else waits. A revoked grant can live at most 5 minutes in this cache plus 10 minutes in a credential, which still meets the 15-minute limit.
9. **Ten times the volume:** The log breaks first. The peak becomes 7.5 GB/s, and the same rule gives about 360 brokers. I would split clusters by domain, sample debug events and write high-volume logs straight to object storage with a delay of minutes. Next come query cost, compaction and the 19 PB lake, so I would cut raw retention to 90 days where owners agree. The policy and catalog layers grow with tables and people, so they change little.
10. **The bill doubled:** I group cost by owner and compare it with last month. I look at query scans first, because they cost more than storage. The usual causes are missing partition filters, repeated backfills, stopped compaction and snapshots that never expire.
11. **Three names for one metric:** Deep dive 9 uses one versioned alias table for new and old data.

**What a strong answer shows at each level:**

The report gives no level, so this table is a study guide from this bank.

| Level | What the answer shows |
|---|---|
| Mid-level | A working path from source to reader, raw data kept apart from clean data, keys for duplicates, and roles for tables |
| Senior | A table of stakeholder needs, numbers for each part, repeatable writes, late data, row and column rules, and a safe backfill |
| Staff | The file bypass, leaks through views and caches, deletion in every copy, a small blast radius, cost by owner, and a clear list of what to leave out |

**Build order:** I would first ship one event source, one certified table and one group of readers, with labels, audit and replay from the first day. Labels are very hard to add later. More sources come next, and then the live path. C4 content comes last, when its controls have passed a security review.
