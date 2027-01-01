# x028: Data model for advertiser demand (answer)

**Main idea:** Keep advertiser setup in a normalized relational store, with the advertiser as the tenant. Freeze each bid and targeting change as an approved version. Compile live versions into an in-memory index for ad servers. Store events in an append-only table that carries the version id, so every dollar can be traced to the exact rules that spent it.

**How to use the hour:**

| Minutes | Work |
|---|---|
| 0 to 5 | Clarify the scope and list every entity aloud |
| 5 to 15 | Draw the chain with its keys, then place budget, schedule, pacing and caps |
| 15 to 35 | Go deep on bidding, targeting and versions without waiting to be asked |
| 35 to 45 | Cover creatives, review, placements, experiments and events |
| 45 to 55 | Show the queries, indexes, partitions and the three flows |
| 55 to 60 | State the trade-offs and check for missing parts |

**Clarify:**

I would ask these questions, and I would state my default when the interviewer has no preference.

1. Is the focus on setup or on reporting? My default is setup first, then the event tables that close the loop.
2. Can an agency manage many brands, and can a brand use several agencies? My default is yes to both.
3. Are sales auction-based, guaranteed, or both? My default is both, because TV-style ads are often sold as guaranteed impressions.
4. Which prices are needed? My default is CPM, CPC and CPA. CPM matters most on a TV screen, where viewers rarely click.
5. Where can a budget sit? My default is the campaign, with an optional lower limit on an ad group.
6. How fast must a pause take effect? My default is 60 seconds.
7. Does any targeting or creative change need approval? My default is yes for both.

Three flows frame the rest of the answer.

- **Intake:** An advertiser edits drafts, a reviewer approves them, and a version goes live.
- **Serving:** An ad request arrives, the ad server filters eligible ads, and the auction picks a winner.
- **Tracking:** The device reports the impression, and the event feeds caps, pacing, billing and reports.

**Scale:**

Every input here is an assumption, and none is a Netflix figure.

| Quantity | Arithmetic | Result |
|---|---|---|
| Campaigns, all time | 20,000 advertisers x 50 | 1 million |
| Ad groups, all time | 1 million x 5 | 5 million |
| Ads, all time | 5 million x 4 | 20 million |
| Ad rows | 20 million x 1 KB | 20 GB |
| Config versions | 5 million x 5 versions x 2 KB | 50 GB |
| Setup writes | 20,000 x 20 edits / 86,400 s | about 5 per second, 50 at a 10x peak |
| Live ad groups | 5% of 5 million | 250,000 |
| Live index in memory | 250,000 x 4 KB | 1 GB |
| Impressions | 30 million viewers x 16 a day | 480 million a day |
| Impression rate | 480 million / 86,400 s | 5,556 per second, about 22,000 at a 4x peak |
| Tracking events | 480 million x 5 (start, three quartiles, complete) | 2.4 billion a day |
| Raw event bytes | 2.4 billion x 500 bytes | 1.2 TB a day |
| Compressed, 395 days | 1.2 TB / 5 x 395 | about 95 TB |

These numbers lead to three decisions.

- Setup data is about 70 GB with tens of writes per second. One relational primary with replicas can hold it, so I would not shard on day one.
- The live index is about 1 GB. Each ad server can hold a full copy, so serving never queries the setup database.
- Event data is more than 1,000 times larger than setup data. It needs its own store.

**API:**

```text
POST  /v1/advertisers/{adv}/campaigns                    Idempotency-Key header
PATCH /v1/advertisers/{adv}/campaigns/{id}               If-Match: row_version
POST  /v1/advertisers/{adv}/campaigns/{id}/ad-groups
POST  /v1/advertisers/{adv}/ad-groups/{id}/versions      new draft of bid + targeting
POST  /v1/advertisers/{adv}/ad-groups/{id}/versions/{v}:submit
POST  /v1/advertisers/{adv}/ad-groups/{id}/versions/{v}:approve
POST  /v1/advertisers/{adv}/ad-groups/{id}:activate      {version}   also used for rollback
POST  /v1/advertisers/{adv}/creatives                    returns an upload location
GET   /v1/advertisers/{adv}/campaigns?running=true&cursor=
GET   /v1/advertisers/{adv}/campaigns/{id}/report?from=&to=&group_by=day,country
```

- The advertiser id is in every path. The gateway checks the caller's grant on that advertiser before any query runs.
- The idempotency key stops a retried request from creating two campaigns.
- The `If-Match` check stops two editors from silently overwriting each other.

**Data model:**

The diagram uses `1--*` for one to many, and `*--*` for many to many through the join table in brackets.

```text
account (AGENCY | DIRECT) *--* advertiser            [account_advertiser]
account 1--* account_user
advertiser 1--* campaign 1--* ad_group 1--* ad *--1 creative_version *--1 creative
campaign | ad_group 1--* budget                      budget history
advertiser | campaign | ad_group | ad 1--* frequency_cap
ad_group 1--* ad_group_version                       frozen bid + targeting
    ad_group_version 1--* bid_modifier
    ad_group_version 1--* targeting_clause 1--* targeting_value
    ad_group_version 1--* daypart
    ad_group_version *--* placement                  [version_placement]
    ad_group_version 1--* version_review
ad_group 1--* ad_group_activation                    which version was live, and when
targeting_dimension 1--* targeting_clause            registry of allowed dimensions
advertiser 1--* audience                             members live in a key-value store
creative_version 1--* rendition
creative_version 1--* creative_review                one row per country
campaign 1--* experiment 1--* experiment_arm *--1 ad | ad_group_version
ad 1--* impression 1--* click                        event store, no enforced keys
impression 1--* conversion                           through a click, or after a view alone
```

**Where each control attaches:**

| Control | Level | Reason |
|---|---|---|
| Objective, payer | campaign | One business goal has one bill |
| Budget and pacing | campaign, optional on ad group | The campaign protects the total, and the ad group limits one tactic |
| Schedule | campaign, narrowed by ad group | The effective window is the overlap of the two |
| Bid and targeting | ad group version | They change together and decide who is reached at what price |
| Frequency cap | advertiser, campaign, ad group or ad | All caps that apply must pass |
| Review status | creative version and country | Rules differ by country, and new pixels need a new review |

**Core tables:** The SQL below uses PostgreSQL types. Money is an integer in micros, where 1,000,000 micros is one currency unit, so sums have no rounding drift. Times are in UTC.

```sql
CREATE TABLE account (
  account_id   BIGINT PRIMARY KEY,
  kind         TEXT NOT NULL CHECK (kind IN ('AGENCY','DIRECT')),
  name         TEXT NOT NULL,
  status       TEXT NOT NULL
);

CREATE TABLE account_user (
  account_id   BIGINT NOT NULL REFERENCES account,
  user_id      BIGINT NOT NULL,        -- the sign-in service owns the person
  role         TEXT NOT NULL,          -- a user never exceeds the account's own grant
  status       TEXT NOT NULL,
  PRIMARY KEY (account_id, user_id)
);

CREATE TABLE advertiser (              -- the tenant
  advertiser_id BIGINT PRIMARY KEY,
  name          TEXT NOT NULL,
  category      TEXT NOT NULL,         -- used for competitor separation
  currency      CHAR(3) NOT NULL,
  timezone      TEXT NOT NULL,         -- defines the "day" of a daily budget
  status        TEXT NOT NULL
);

CREATE TABLE account_advertiser (      -- many to many, with history
  account_id    BIGINT NOT NULL REFERENCES account,
  advertiser_id BIGINT NOT NULL REFERENCES advertiser,
  role          TEXT NOT NULL,         -- ADMIN, EDITOR, VIEWER
  valid_from    TIMESTAMPTZ NOT NULL,
  valid_to      TIMESTAMPTZ,
  PRIMARY KEY (account_id, advertiser_id, valid_from)
);

CREATE TABLE campaign (
  advertiser_id BIGINT NOT NULL REFERENCES advertiser,
  campaign_id   BIGINT NOT NULL,
  payer_account_id BIGINT NOT NULL REFERENCES account(account_id),
  name          TEXT NOT NULL,
  objective     TEXT NOT NULL,         -- AWARENESS, TRAFFIC, CONVERSION
  status        TEXT NOT NULL CHECK (status IN ('DRAFT','ACTIVE','PAUSED','ARCHIVED')),
  start_at      TIMESTAMPTZ NOT NULL,
  end_at        TIMESTAMPTZ NOT NULL,
  row_version   INT NOT NULL DEFAULT 1,
  PRIMARY KEY (advertiser_id, campaign_id),
  CHECK (start_at < end_at)
);
CREATE INDEX campaign_running ON campaign (advertiser_id, end_at) WHERE status = 'ACTIVE';

CREATE TABLE ad_group (
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  campaign_id   BIGINT NOT NULL,
  name          TEXT NOT NULL,
  status        TEXT NOT NULL,
  sale_type     TEXT NOT NULL CHECK (sale_type IN ('AUCTION','GUARANTEED')),
  goal_impressions BIGINT,             -- needed for GUARANTEED
  start_at      TIMESTAMPTZ,           -- NULL inherits from the campaign
  end_at        TIMESTAMPTZ,
  PRIMARY KEY (advertiser_id, ad_group_id),
  FOREIGN KEY (advertiser_id, campaign_id) REFERENCES campaign (advertiser_id, campaign_id)
);
CREATE INDEX ad_group_by_campaign ON ad_group (advertiser_id, campaign_id, status);

CREATE TABLE budget (                  -- a change adds a row and closes the old one
  advertiser_id BIGINT NOT NULL,
  budget_id     BIGINT NOT NULL,
  campaign_id   BIGINT,
  ad_group_id   BIGINT,
  period        TEXT NOT NULL CHECK (period IN ('LIFETIME','DAILY')),
  amount_micros BIGINT NOT NULL CHECK (amount_micros > 0),
  pacing        TEXT NOT NULL CHECK (pacing IN ('EVEN','FAST')),
  valid_from    TIMESTAMPTZ NOT NULL,
  valid_to      TIMESTAMPTZ,
  PRIMARY KEY (advertiser_id, budget_id),
  FOREIGN KEY (advertiser_id, campaign_id) REFERENCES campaign (advertiser_id, campaign_id),
  FOREIGN KEY (advertiser_id, ad_group_id) REFERENCES ad_group (advertiser_id, ad_group_id),
  CHECK ((campaign_id IS NULL) <> (ad_group_id IS NULL))
);
CREATE UNIQUE INDEX one_open_campaign_budget ON budget (advertiser_id, campaign_id, period)
  WHERE valid_to IS NULL AND campaign_id IS NOT NULL;
CREATE UNIQUE INDEX one_open_group_budget ON budget (advertiser_id, ad_group_id, period)
  WHERE valid_to IS NULL AND ad_group_id IS NOT NULL;

CREATE TABLE creative (
  advertiser_id BIGINT NOT NULL REFERENCES advertiser,
  creative_id   BIGINT NOT NULL,
  name          TEXT NOT NULL,
  format        TEXT NOT NULL,         -- VIDEO, PAUSE_IMAGE, INTERACTIVE
  PRIMARY KEY (advertiser_id, creative_id)
);

CREATE TABLE creative_version (        -- never edited, so a review stays valid
  advertiser_id BIGINT NOT NULL,
  creative_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  source_checksum TEXT NOT NULL,
  duration_ms   INT,
  landing_url   TEXT,
  PRIMARY KEY (advertiser_id, creative_id, version),
  FOREIGN KEY (advertiser_id, creative_id) REFERENCES creative (advertiser_id, creative_id)
);

CREATE TABLE rendition (
  advertiser_id BIGINT NOT NULL,
  creative_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  rendition_id  INT NOT NULL,
  codec         TEXT NOT NULL,
  width         INT NOT NULL,
  height        INT NOT NULL,
  bitrate_kbps  INT NOT NULL,
  object_key    TEXT NOT NULL,
  status        TEXT NOT NULL,         -- ENCODING, READY, FAILED
  PRIMARY KEY (advertiser_id, creative_id, version, rendition_id),
  FOREIGN KEY (advertiser_id, creative_id, version)
    REFERENCES creative_version (advertiser_id, creative_id, version)
);

CREATE TABLE creative_review (
  advertiser_id BIGINT NOT NULL,
  creative_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  country       CHAR(2) NOT NULL,
  status        TEXT NOT NULL CHECK (status IN ('PENDING','APPROVED','REJECTED')),
  reason        TEXT,
  reviewed_by   TEXT,
  reviewed_at   TIMESTAMPTZ,
  PRIMARY KEY (advertiser_id, creative_id, version, country),
  FOREIGN KEY (advertiser_id, creative_id, version)
    REFERENCES creative_version (advertiser_id, creative_id, version)
);

CREATE TABLE ad (                      -- one creative version placed in one ad group
  advertiser_id BIGINT NOT NULL,
  ad_id         BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  creative_id   BIGINT NOT NULL,
  creative_version INT NOT NULL,
  status        TEXT NOT NULL,
  rotation_weight INT NOT NULL DEFAULT 100,
  PRIMARY KEY (advertiser_id, ad_id),
  FOREIGN KEY (advertiser_id, ad_group_id) REFERENCES ad_group (advertiser_id, ad_group_id),
  FOREIGN KEY (advertiser_id, creative_id, creative_version)
    REFERENCES creative_version (advertiser_id, creative_id, version)
);
CREATE INDEX ad_by_group ON ad (advertiser_id, ad_group_id, status);

CREATE TABLE frequency_cap (           -- all three owner ids NULL: the whole advertiser
  advertiser_id BIGINT NOT NULL,
  cap_id        BIGINT NOT NULL,
  campaign_id   BIGINT,
  ad_group_id   BIGINT,
  ad_id         BIGINT,
  identity      TEXT NOT NULL,         -- PROFILE or HOUSEHOLD
  max_impressions INT NOT NULL CHECK (max_impressions > 0),
  window_seconds  INT NOT NULL,
  PRIMARY KEY (advertiser_id, cap_id),
  FOREIGN KEY (advertiser_id) REFERENCES advertiser (advertiser_id),
  FOREIGN KEY (advertiser_id, campaign_id) REFERENCES campaign (advertiser_id, campaign_id),
  FOREIGN KEY (advertiser_id, ad_group_id) REFERENCES ad_group (advertiser_id, ad_group_id),
  FOREIGN KEY (advertiser_id, ad_id) REFERENCES ad (advertiser_id, ad_id),
  CHECK ((CASE WHEN campaign_id IS NULL THEN 0 ELSE 1 END)
       + (CASE WHEN ad_group_id IS NULL THEN 0 ELSE 1 END)
       + (CASE WHEN ad_id IS NULL THEN 0 ELSE 1 END) <= 1)
);
```

**Bidding, targeting and version tables:**

```sql
CREATE TABLE ad_group_version (        -- frozen once it leaves DRAFT
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  state         TEXT NOT NULL CHECK (state IN ('DRAFT','IN_REVIEW','APPROVED','REJECTED')),
  price_model   TEXT NOT NULL CHECK (price_model IN ('CPM','CPC','CPA')),
  strategy      TEXT NOT NULL CHECK (strategy IN ('MANUAL','AUTO_VOLUME','AUTO_TARGET_COST')),
  bid_micros    BIGINT,                -- MANUAL: price per 1,000 views, click or conversion
  target_cost_micros BIGINT,           -- AUTO_TARGET_COST: average cost to aim for
  max_bid_micros BIGINT,               -- ceiling after all modifiers
  created_by    TEXT NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (advertiser_id, ad_group_id, version),
  FOREIGN KEY (advertiser_id, ad_group_id) REFERENCES ad_group (advertiser_id, ad_group_id),
  CHECK (strategy <> 'MANUAL' OR bid_micros IS NOT NULL),
  CHECK (strategy <> 'AUTO_TARGET_COST' OR target_cost_micros IS NOT NULL)
);

CREATE TABLE version_review (
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  reviewed_at   TIMESTAMPTZ NOT NULL,
  reviewer      TEXT NOT NULL,         -- must differ from created_by
  decision      TEXT NOT NULL,
  reason        TEXT,
  PRIMARY KEY (advertiser_id, ad_group_id, version, reviewed_at),
  FOREIGN KEY (advertiser_id, ad_group_id, version)
    REFERENCES ad_group_version (advertiser_id, ad_group_id, version)
);

CREATE TABLE ad_group_activation (     -- the live pointer and its history
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  active_from   TIMESTAMPTZ NOT NULL,
  active_to     TIMESTAMPTZ,
  version       INT NOT NULL,
  activated_by  TEXT NOT NULL,
  PRIMARY KEY (advertiser_id, ad_group_id, active_from),
  FOREIGN KEY (advertiser_id, ad_group_id, version)
    REFERENCES ad_group_version (advertiser_id, ad_group_id, version)
);
CREATE UNIQUE INDEX one_live_version
  ON ad_group_activation (advertiser_id, ad_group_id) WHERE active_to IS NULL;

CREATE TABLE targeting_dimension (     -- a new kind of targeting adds one row
  dimension     TEXT PRIMARY KEY,      -- GEO, DEVICE, GENRE, INTEREST, AUDIENCE, TITLE
  value_source  TEXT NOT NULL,         -- table or service that validates values
  is_hierarchical BOOLEAN NOT NULL,    -- GEO: a country contains its states
  is_sensitive  BOOLEAN NOT NULL       -- triggers policy review
);

CREATE TABLE targeting_clause (
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  clause_no     INT NOT NULL,
  dimension     TEXT NOT NULL REFERENCES targeting_dimension,
  operator      TEXT NOT NULL CHECK (operator IN ('INCLUDE','EXCLUDE')),
  PRIMARY KEY (advertiser_id, ad_group_id, version, clause_no),
  FOREIGN KEY (advertiser_id, ad_group_id, version)
    REFERENCES ad_group_version (advertiser_id, ad_group_id, version)
);

CREATE TABLE targeting_value (
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  clause_no     INT NOT NULL,
  value_id      TEXT NOT NULL,         -- 'US', 'US-TX', 'TV', an audience id
  PRIMARY KEY (advertiser_id, ad_group_id, version, clause_no, value_id),
  FOREIGN KEY (advertiser_id, ad_group_id, version, clause_no)
    REFERENCES targeting_clause (advertiser_id, ad_group_id, version, clause_no)
);

CREATE TABLE daypart (
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  day_of_week   INT NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
  start_minute  INT NOT NULL,          -- viewer local time, end not included
  end_minute    INT NOT NULL,
  PRIMARY KEY (advertiser_id, ad_group_id, version, day_of_week, start_minute),
  FOREIGN KEY (advertiser_id, ad_group_id, version)
    REFERENCES ad_group_version (advertiser_id, ad_group_id, version),
  CHECK (0 <= start_minute AND start_minute < end_minute AND end_minute <= 1440)
);

CREATE TABLE bid_modifier (
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  dimension     TEXT NOT NULL REFERENCES targeting_dimension,
  value_id      TEXT NOT NULL,
  multiplier_bp INT NOT NULL CHECK (multiplier_bp BETWEEN 1000 AND 100000), -- 12000 = 1.20
  PRIMARY KEY (advertiser_id, ad_group_id, version, dimension, value_id),
  FOREIGN KEY (advertiser_id, ad_group_id, version)
    REFERENCES ad_group_version (advertiser_id, ad_group_id, version)
);

CREATE TABLE placement (               -- supply side, shared by all tenants
  placement_id  BIGINT PRIMARY KEY,
  position      TEXT NOT NULL,         -- PRE_ROLL, MID_ROLL, PAUSE
  format        TEXT NOT NULL,
  max_duration_ms INT,
  status        TEXT NOT NULL
);

CREATE TABLE version_placement (       -- no rows means every matching placement
  advertiser_id BIGINT NOT NULL,
  ad_group_id   BIGINT NOT NULL,
  version       INT NOT NULL,
  placement_id  BIGINT NOT NULL REFERENCES placement,
  PRIMARY KEY (advertiser_id, ad_group_id, version, placement_id),
  FOREIGN KEY (advertiser_id, ad_group_id, version)
    REFERENCES ad_group_version (advertiser_id, ad_group_id, version)
);

CREATE TABLE audience (
  advertiser_id BIGINT NOT NULL REFERENCES advertiser,
  audience_id   BIGINT NOT NULL,
  source        TEXT NOT NULL,         -- UPLOAD, SITE_VISIT, LOOKALIKE
  approx_size   BIGINT,
  consent_basis TEXT NOT NULL,
  expires_at    TIMESTAMPTZ,
  PRIMARY KEY (advertiser_id, audience_id)
);

CREATE TABLE experiment (
  advertiser_id BIGINT NOT NULL,
  experiment_id BIGINT NOT NULL,
  campaign_id   BIGINT NOT NULL,
  unit          TEXT NOT NULL,         -- PROFILE or HOUSEHOLD
  salt          TEXT NOT NULL,         -- hash(salt, unit id) picks the arm
  status        TEXT NOT NULL,
  PRIMARY KEY (advertiser_id, experiment_id),
  FOREIGN KEY (advertiser_id, campaign_id) REFERENCES campaign (advertiser_id, campaign_id)
);

CREATE TABLE experiment_arm (          -- compares two ads or two versions
  advertiser_id BIGINT NOT NULL,
  experiment_id BIGINT NOT NULL,
  arm_no        INT NOT NULL,
  traffic_bp    INT NOT NULL,          -- arms of one experiment add up to 10000
  ad_id         BIGINT,
  ad_group_id   BIGINT,
  version       INT,
  PRIMARY KEY (advertiser_id, experiment_id, arm_no),
  FOREIGN KEY (advertiser_id, experiment_id) REFERENCES experiment (advertiser_id, experiment_id),
  FOREIGN KEY (advertiser_id, ad_id) REFERENCES ad (advertiser_id, ad_id),
  FOREIGN KEY (advertiser_id, ad_group_id, version)
    REFERENCES ad_group_version (advertiser_id, ad_group_id, version),
  CHECK ((ad_id IS NULL) <> (version IS NULL)),
  CHECK ((ad_group_id IS NULL) = (version IS NULL))
);
```

**Event tables:** These live in a columnar lake or warehouse, so foreign keys are checked by data quality jobs.

```text
impression                              partition: event_date   cluster: advertiser_id, campaign_id
  impression_id   (dedupe key, made by the server at decision time)
  decision_id, event_ts, received_ts
  advertiser_id, campaign_id, ad_group_id, config_version, ad_id
  creative_id, creative_version, rendition_id, placement_id, experiment_id, arm_no
  viewer_key (rotating pseudonym), country, region, device_type, title_id
  price_model, charge_micros, currency, is_valid
click        click_id, impression_id, event_ts, received_ts, advertiser_id, campaign_id,
             ad_group_id, ad_id, country, device_type, charge_micros, is_valid
conversion   conversion_id, advertiser_id, event_ts, received_ts, type, value_micros,
             campaign_id, ad_group_id, ad_id (empty until attribution fills them),
             attributed_impression_id, attributed_click_id, attribution_model, charge_micros
```

The event rows repeat the parent ids on purpose. Reports group by campaign without a join. Each row also stays true when someone later renames or moves an object.

**The named reads:**

```sql
-- Q1: campaigns of one advertiser that are running now
SELECT campaign_id, name, end_at
FROM campaign
WHERE advertiser_id = :adv AND status = 'ACTIVE'
  AND start_at <= :now AND end_at > :now
ORDER BY end_at;

-- Q2: line items of a campaign and their creatives that are eligible in one country
SELECT g.ad_group_id, a.ad_id, a.creative_id, a.creative_version
FROM ad_group g
LEFT JOIN ad a
  ON a.advertiser_id = g.advertiser_id AND a.ad_group_id = g.ad_group_id
 AND a.status = 'ACTIVE'
 AND EXISTS (SELECT 1 FROM creative_review r
             WHERE r.advertiser_id = a.advertiser_id AND r.creative_id = a.creative_id
               AND r.version = a.creative_version
               AND r.country = :country AND r.status = 'APPROVED')
 AND EXISTS (SELECT 1 FROM rendition n
             WHERE n.advertiser_id = a.advertiser_id AND n.creative_id = a.creative_id
               AND n.version = a.creative_version AND n.status = 'READY')
WHERE g.advertiser_id = :adv AND g.campaign_id = :campaign
ORDER BY g.ad_group_id, a.ad_id;

-- Q3: the tree with a status filter
SELECT c.campaign_id, g.ad_group_id, a.ad_id
FROM campaign c
LEFT JOIN ad_group g ON g.advertiser_id = c.advertiser_id
  AND g.campaign_id = c.campaign_id AND g.status = :status
LEFT JOIN ad a ON a.advertiser_id = g.advertiser_id
  AND a.ad_group_id = g.ad_group_id AND a.status = :status
WHERE c.advertiser_id = :adv AND c.status = :status
ORDER BY c.campaign_id, g.ad_group_id, a.ad_id;
```

```sql
-- Q4: spend and delivery of a campaign over whole days, from the daily rollup
SELECT SUM(spend_micros) / 1e6 AS spend, SUM(impressions) AS impressions, SUM(clicks) AS clicks
FROM delivery_daily
WHERE event_date >= :from_date AND event_date < :to_date
  AND advertiser_id = :adv AND campaign_id = :campaign;
```

- Q1 uses the partial index `campaign_running`. "Running" is computed from status and time, so no job has to flip a flag at midnight.
- Q2 keeps a line item with no eligible creative. That row tells the advertiser why nothing is serving.
- Q2 starts from `ad_group_by_campaign` and then uses `ad_by_group`. Q3 starts from the campaign key and uses the same two indexes.
- Q4 reads only the date partitions in range, and clustering skips other advertisers inside each one. A range that starts or ends inside a day adds the hourly rollup for those hours.
- Q2 and Q4 are asked with only a campaign id. Campaign ids are unique across advertisers, and the API path supplies the advertiser id. A caller with a bare campaign id first uses a small lookup table from campaign to advertiser.

**Architecture:**

```text
 INTAKE                                                       TRACKING
 UI / API / bulk upload                                       device beacons
     |                                                             |
 Campaign service --- review service                          event collector
     |                                                             |
 Relational DB (setup tables + outbox)                        durable log (key: impression_id)
     |  change stream                                              |
 Index compiler: checks live rows,                     +-----------+-------------+
 flattens each live ad group                           |           |             |
     |  snapshot + deltas                         stream job   raw event lake  cap counters
     v                                            dedupe +     (Parquet)          |
 SERVING                                          rollup           |              |
 Ad servers (full index in memory) <-- pacing <---+           nightly recompute   |
     |  filter -> caps -> price -> auction        |                |              |
     |  <-----------------------------------------|----------------|--------------+
     v                                            v                v
 ad decision + impression_id                  hourly rollup   daily rollup -> reports, billing
```

- **Outbox:** The service writes the setup change and an outbox row in one transaction. The change stream then never misses a change and never publishes one that was rolled back. It may deliver a change twice, so the compiler ignores a row version that it has already applied.
- **Compiler:** It joins campaign, ad group, live version, ads and reviews into one flat document per ad group. It publishes deltas in seconds and a full snapshot every hour.
- **Ad server:** It holds an inverted index from each targeting value to ad groups. It keeps working when the setup database is down.

**Deep dives:**

**1. Bidding:**

- The pricing model says what is charged. The strategy says who picks the bid. These are separate columns, because a CPA campaign can use a manual or an automatic bid.
- The final bid is the base bid times each modifier that matches, limited by `max_bid_micros`.
- In the example, $20 x 1.20 for TV x 1.10 for audience S1 gives $26.40. The ceiling makes it $25.00 CPM, so one impression costs at most $25 / 1,000 = $0.025, or 25,000 micros.
- At most one modifier applies per dimension, and the most specific value wins. A state beats its country. Without this rule, nested locations would multiply twice. Two audiences have no such order, so the largest multiplier wins there.
- The auction needs one unit, so every bid becomes an expected value per thousand impressions (eCPM).

| Model | Formula | Example |
|---|---|---|
| CPM | bid | $8.00 |
| CPC | bid x predicted click rate x 1,000 | $2 x 0.004 x 1,000 = $8.00 |
| CPA | bid x predicted conversion rate per impression x 1,000 | $40 x 0.0002 x 1,000 = $8.00 |

- For an automatic strategy, the table holds the goal and the ceiling. The bid that the optimizer picks is derived data, so it goes to the decision log. Writing it back as setup would flood the version history.
- A guaranteed ad group has a promised impression count and a priority over the auction. That is why `sale_type` and `goal_impressions` exist.

**2. Targeting:**

- Values inside one clause are joined by OR. Include clauses are joined by AND. Any matching exclude clause rejects the request.
- A missing dimension means no limit on that dimension.
- G1 in the example becomes `GEO INCLUDE {US, CA}` and `GEO EXCLUDE {US-TX}`, using Texas as the excluded state, plus seven daypart rows from minute 1080 to 1380.
- A viewer in Canada at 19:00 passes the targeting. G1 still cannot serve V1 there, because the Canadian review is pending. The model keeps "matches the audience" separate from "may be shown".
- Allow and deny lists for titles or categories are ordinary clauses with the TITLE or GENRE dimension.
- A new dimension needs one registry row, a validator and a request feature. The clause tables stay as they are.
- An unknown dimension must fail closed. An old ad server that cannot read a clause skips that ad group, since ignoring a limit could show an ad to the wrong people.
- Audience members can number in the millions. The relational table keeps only the definition, and a key-value store maps a viewer to audience ids.

**3. Versions, approval and rollback:**

```text
DRAFT -> IN_REVIEW -> APPROVED -> activated (a row in ad_group_activation)
                   -> REJECTED -> copy into a new DRAFT
```

- One version holds the bid, the modifiers, the targeting, the dayparts and the placements. They go live together, so no request sees a new bid with old targeting.
- An approved version is never edited. Two triggers enforce this from the moment a version leaves DRAFT. One blocks deletes of the version row and every update except a move to the next review state. The other blocks inserts, updates and deletes on its child rows, so nobody can add a rule after the review has started.
- Going live closes the open activation row and inserts a new one in a single transaction. The unique index guarantees at most one live version. A foreign key cannot check the state, so the same transaction confirms that the version is APPROVED.
- Rollback is another activation row that points at an older approved version. It needs no copying, and the history stays complete.
- Before a rollback, the service validates the old version again. An audience may have expired or a policy may have changed since then.
- Every impression stores `config_version`. "Which impressions did the bad rule touch?" is then a filter on one column.
- Low-risk edits, such as a lower bid, can be approved by rule. Sensitive dimensions go to a person.
- An experiment on versions serves several versions of one ad group at once. The activated version is the control arm, and the compiler also publishes the approved versions named by a running experiment.

**4. Eligibility at request time:**

1. Targeting, daypart and placement select candidate ad groups from the inverted index.
2. The campaign and ad group must be active and inside their time windows.
3. The creative version must be approved in the viewer's country, and one READY rendition must fit the device and the slot length.
4. Every frequency cap must have room.
5. Every budget must have money left, and the pacing gate must let the request through.
6. The remaining ads enter the auction. Competitor separation then applies to the whole ad break.

**5. Budget and pacing:**

- The `budget` table stores the plan. The remaining money is runtime state, so it lives in a fast counter that events update.
- Each ad server region leases a small slice of the budget. This avoids one global counter on every request. A lease comes only from money that nobody else has leased, so reserved spend cannot pass the budget. The remaining risk is an impression that arrives after its lease was closed.
- Even pacing compares spend with a target curve, which follows forecast traffic. The controller lowers the pass rate when spend runs ahead.

**6. Rollups:**

- An hourly rollup by ad group has at most 250,000 x 24 = 6 million rows a day. Pacing charts and alerts use it.
- A daily rollup by ad, country and device has about 1 million live ads x 10 filled cells = 10 million rows. That is 48 times fewer than the 480 million impressions.
- An hourly rollup by ad, country and device could reach 1 million x 24 x 10 = 240 million rows. It would cut the data only in half, so I would not build it.
- The day of the daily rollup is the advertiser's local day, because daily budgets use that day. Raw event partitions use the UTC day, so the nightly job reads one extra day on each side.
- **Hot and cold storage:** Compressed raw events are about 0.24 TB a day. I keep 30 days (7.2 TB) on fast storage and the next 365 days (about 88 TB) on cheap object storage. Reports read the rollups, so only audits and recomputes touch the cold part.
- Clicks and conversions are counted on their own event date. An attribution table also reports them by impression date, because the two views answer different questions.

**7. Analytics version:**

| Table | Grain | Partition | Cluster | Key |
|---|---|---|---|---|
| fact_impression | one impression | event_date | advertiser_id, campaign_id | impression_id |
| fact_click | one click | event_date | advertiser_id, campaign_id | click_id |
| fact_conversion | one conversion | event_date | advertiser_id, campaign_id | conversion_id |
| fact_spend | one charge or adjustment | posting_date | advertiser_id, campaign_id | ledger_entry_id |
| fact_bid_request | one ad request, sampled | event_date | country, device_type | request_id |
| fact_bid_response | one candidate bid, sampled | event_date | advertiser_id, ad_group_id | request_id, ad_id |
| delivery_hourly | ad group and hour | event_date | advertiser_id, ad_group_id | grain columns |
| delivery_daily | ad, country, device, day | event_date | advertiser_id, campaign_id | grain columns |
| dim_campaign, dim_ad_group, dim_budget | one row per change (Type 2) | none | advertiser_id | surrogate key |
| dim_advertiser, dim_geo, dim_device, dim_date | one row per member (Type 1) | none | natural key | natural key |

- **Partition reason:** Almost every report has a date range, so the date removes most data first. Advertiser as a partition key would create thousands of tiny files. It works better as a cluster key.
- **Bid volume:** 480 million impressions at 4 per ad break give 120 million requests a day. With 50 candidates each, that is 6 billion bid responses. I keep a 1% sample, which is 60 million rows, and I store the sampling rate with each row.
- **Type 1 or Type 2:** Overwrite a corrected name, because nobody needs the typo. Keep history for status, budget, bid and targeting, because they explain spend. Events carry `config_version`, so they join to the exact version without a time-range join.
- **Late events:** Rows go to the partition of the event time. A nightly job recomputes the last 3 days. An event that arrives after the 72-hour billing close becomes an adjustment row in `fact_spend`, so closed invoices never change.
- **Duplicates:** The server creates `impression_id` at decision time, so every retry carries the same id. The stream job remembers ids for 24 hours. The nightly job removes duplicates by id again and is the final count.

```sql
-- Daily spend, impressions, CTR and CPM for an advertiser
SELECT event_date,
       SUM(spend_micros) / 1e6 AS spend,
       SUM(impressions) AS impressions,
       1.0 * SUM(clicks) / NULLIF(SUM(impressions), 0) AS ctr,
       SUM(spend_micros) / 1e3 / NULLIF(SUM(impressions), 0) AS cpm
FROM delivery_daily
WHERE advertiser_id = :adv AND event_date >= :from_date AND event_date < :to_date
GROUP BY event_date
ORDER BY event_date;
```

- **CPM unit check:** Micros divided by 1,000,000 give dollars, and CPM multiplies by 1,000, so the query divides by 1,000.
- **Ratios:** Sum the counts first and divide last. An average of daily rates would give small days too much weight.
- **Delivery by location and device:** Use the same table, filter by campaign, and group by `country, device_type`.
- **Pacing before and after a change:** Take the change time from `dim_budget` or from the activation rows. Compare `delivery_hourly` spend with the target curve for 24 hours on each side, matched by hour of day.
- **Spend spike:** Compare the last full hour with the median of the same hour over the past 7 days. Alert when spend is above 3 times the median and also above a fixed floor, such as $100, so tiny line items stay quiet.

**8. Tenant separation and sharding:**

- The advertiser id leads every primary key. A composite foreign key then makes it impossible for an ad to point at another brand's creative.
- Row-level security in the database adds a second check if a query forgets the filter.
- When one primary is too small, shard by hash of `advertiser_id`. Every named read touches one advertiser, so each one stays on one shard.
- A very large advertiser moves to its own shard through a directory table. Splitting it by campaign would spread shared creatives and audiences over shards.
- The agency is a poor shard key. A brand can change agency, and its history must stay in place.

**Trade-offs:**

| Option | Good for | Problem here | Use |
|---|---|---|---|
| Relational | Joins, constraints, transactions, status filters | Needs work to pass one machine | Source of truth for setup |
| Document | One read returns a whole ad group | Shared creatives are copied, and links are not checked | Compiled serving document |
| Wide table | Huge write rates with a known key | Weak ad hoc filters and joins | Audience lookup, cap counters |
| Event sourcing | A full history and replay | Every read needs a projection, and simple edits get harder | Ideas borrowed: outbox, activation history, spend ledger |
| Columnar lake | Large scans and sums | Poor at single-row updates | Events and rollups |

- **Clause rows or one JSON column:** Rows let me ask which ad groups use an expiring audience, and they support constraints. JSON is quicker to extend and read whole. I keep rows as the truth and compile them to a document for serving.
- **One version for bid and targeting, or two:** One version gives atomic changes and a simple rollback. The cost is more versions, about 2 KB each, when only a bid changes. I accept that cost.
- **Two nullable owner columns or a generic owner id:** The nullable columns look less neat, but the database can enforce them. A generic `owner_type, owner_id` pair cannot have a foreign key.
- **Status copied to children or computed:** Pausing a campaign updates one row, and the compiler applies it to the children. Copying it down could rewrite thousands of rows and lose which ads were already paused.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Change stream or compiler stops | A paused campaign keeps serving | Alert when index age passes 60 seconds, and send pauses on a separate fast channel |
| Bad compiled snapshot | Most ads disappear | Block a snapshot when live ad groups drop by more than 10%, and keep the last good one |
| Setup database down | No edits are possible | Serving continues from memory, and a replica is promoted |
| Spend events delayed | Pacing sees too little spend and overspends | Leases stop at their limit, and pacing slows when event lag passes 5 minutes |
| Duplicate beacons | Double charge | Deduplicate by `impression_id` twice, in the stream and in the nightly job |
| Wrong targeting goes live | Wrong audience and wasted money | Activate the previous version, then credit the affected impressions by `config_version` |
| Creative approval withdrawn | Banned content keeps showing | The review change uses the same fast channel as a pause |

I would watch these signals.

- **Setup:** I watch the review queue age, the rate of rejected edits, and the time from edit to live at the 99th percentile.
- **Delivery:** I watch active ad groups with zero impressions, pacing error, overspend as a share of budget, and the reasons that filters reject ads.
- **Data:** I watch the gap between stream and nightly counts, late events per day, and events whose ids match no setup row.

**Follow-ups:**

1. **A brand changes agency:** Close the old `account_advertiser` row and add a new one. No campaign moves, because the advertiser is the tenant. New campaigns name the new payer, and old invoices keep the old one.
2. **A budget is halved at noon:** The old budget row gets an end time, and a new row starts at noon. Yesterday's report joins to the row that was valid yesterday. If spend is already above the new daily limit, delivery stops for the day.
3. **Undo a bad targeting change:** Activate the previous approved version. Then filter impressions by the bad `config_version` to size the damage and issue credits.
4. **A new targeting dimension:** Add a registry row, a validator and a request feature. No table changes. Ad servers that do not know the dimension skip those ad groups until they are upgraded.
5. **One advertiser holds 30% of the ads:** Hash sharding would leave one hot shard. Give that advertiser its own shard through the directory table. Event partitions are by date, so they are not affected.
6. **A pause within a minute:** The change goes through the outbox and the stream as a small delta. Ad servers apply it in memory. The alert on index age proves that the promise holds.
7. **A conversion five days late:** It lands in the partition of its own event time and keeps its received time. Attribution looks back over a set window, such as 7 days, and links it to the click. If billing for that day has closed, a CPA charge posts as an adjustment.
8. **Privacy:** Events hold a rotating pseudonym, never an email address. Audience uploads are hashed, and each audience records its consent basis and expiry. Reports hide groups below a minimum size.

**What a strong answer shows at each level:**

- **Mid level (L4):** The candidate draws the chain from advertiser to ad with correct keys. The candidate writes the four reads and adds indexes that match them. Events sit in a separate store.
- **Senior level (L5):** The candidate raises bidding, targeting and versions without a prompt. The candidate explains the OR, AND and exclude rules, converts CPC and CPA to one unit, and shows rollback. Review status, renditions, budget history and pacing all have a place.
- **Staff level (L6):** The candidate picks the tenant key by thinking about agencies that change. The candidate links each impression to a config version, sizes the rollups with arithmetic, and plans for stale indexes, billing close and policy review. The candidate also says what to leave out of the first release.

**Final check before time runs out:** Say this list aloud, because silence from the interviewer is not approval. The list is account, agency, advertiser, user role, campaign, budget, schedule, pacing, frequency cap, ad group, bid, modifier, targeting, daypart, audience, placement, creative, rendition, review, ad, experiment, impression, click, conversion and spend.
