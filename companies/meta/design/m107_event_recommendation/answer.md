# m107: Event recommendation system (answer)

**Short answer:** Filter by place, time and permission first, because that cuts 10 million live events to thousands. Retrieve from several sources, score with one light model, then score the best 400 with a multi-task ranker. The ranker predicts click, signup, attendance and hide. Events live for days, so the models rely on content, organizer, venue and friends, and they do not learn an embedding per event id. A final check removes canceled or started events just before the response.

**Plan for 45 minutes:** Spend 5 minutes on scope and the goal, 4 on scale and the pipeline sketch, 6 on data and labels, 6 on retrieval, 12 on the ranking model, 6 on serving and freshness, and 6 on evaluation and cold start. If only 30 minutes remain, shorten retrieval and serving and keep the 12 minutes on the model. The report says that the questions went deepest there.

All numbers below are planning assumptions.

## **Clarify:**

I would ask these questions and offer a default for each:

- **Surface:** Is this a tab, a feed unit or a notification? I assume a tab with 20 events per page.
- **Goal:** Do we want clicks, signups, attendance or ticket revenue? I assume attended events per user, with kept signups as the fast proxy.
- **Event types:** Do we include online, recurring and paid events? I assume yes to all three.
- **Permission:** Can the pool hold private events? I assume that only public events enter it.
- **Attendance:** How do we observe it? I assume ticket scans, check-ins and post-event answers, which cover part of the signups.
- **Latency:** I assume 200 ms at the 99th percentile.

**Framing:** Each request has a user, a place and a time. The system ranks eligible events by expected value. The machine learning task is to predict a chain of actions, because a click is common and cheap while attendance is rare and valuable:

`impression -> click -> signup -> attend`

**Out of scope:** Ticket payment, event creation and invitations to private events are separate systems.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests per day | 50M users x 4 | 200M |
| Average rate | 200M / 86,400 s | about 2,300 per second |
| Peak rate | about 3 x average | about 7,000 per second |
| Live events | 1M created per day x 10 days | 10M |
| Event vectors | 10M x 128 dimensions x 1 byte | 1.28 GB |
| Online user features | 500M users x 4 KB | 2 TB |
| Impressions per day | 200M x 20 | 4B |
| Clicks per day | 4B x 3% | 120M |
| Signups per day | 120M x 5% | 6M |
| Heavy ranker scores at peak | 7,000 x 400 | 2.8M per second |

**Training rows:** I keep all clicks, all hides and 10% of the 3.88B other impressions. Hides are rare enough to leave out of the count. That gives 120M + 388M = 508M rows per day. At 2 KB per row this is about 1 TB per day, or 30 TB for a 30-day window.

**What the numbers say:** The event index fits in memory on one machine, so I shard it for traffic and not for size. The ranker is the main compute cost. If one accelerator handles 100,000 scores per second, the peak needs 28 of them before headroom. I would measure that rate before I plan the fleet.

**Local set size:** Most cities have at most a few thousand eligible events, and I plan for 50,000 in the largest ones. A full scan there costs 50,000 x 128 = 6.4M multiply-adds, which one CPU core finishes in a few milliseconds. This fact decides the retrieval design below.

## **API:**

```text
POST /v1/events/recommend
  request:  { location?: {cell, source}, window?: {from, to},
              categories?: [..], page_size: 20, cursor? }
  response: { request_id, model_version, cursor,
              items: [ { event_id, position, reason, starts_at, distance_km? } ] }

POST /v1/events/feedback
  request:  { request_id, event_id, position,
              action: view | click | signup | cancel | hide | report,
              client_time, dedup_key }
```

- The user id comes from the session, so a caller cannot ask for another person's list.
- The `cursor` points to a short-lived ranked list, so page two does not repeat page one. Each page repeats the validity check.
- A `view` means that at least half of the card was on screen for one second. Items the user never saw are not negatives.
- The `reason` uses only facts that the viewer may see, such as "hosted by an organizer you follow".

## **Data model:**

| Store | Key | Main fields | Freshness |
|---|---|---|---|
| Event record (source of truth) | event_id | organizer, venue, cell, start, entry close, status, visibility, capacity, price, version | immediate |
| Event features | event_id | text and image vectors, category, quality score, signup counts by window | under 1 minute |
| Local index | (cell, day) | event ids, start, entry close, retrieval vector | under 1 minute |
| User features | user_id | home cell, category affinity, usual travel distance, active hours, language | hours |
| User actions | user_id | last 100 actions with content vector, action type, time, distance | seconds |
| Social edges | user_id | friends and followed organizers | minutes |
| Feature log | (request_id, event_id) | exact features served, position, scores, versions, source | append only |
| Outcome log | (request_id, event_id) | click, signup, cancel, hide, attended, observed flag | joined later |

**Cells:** A cell is a small area of the map with an id. I use a hierarchical grid, so a query can cover a radius with a short list of cells. A dense downtown splits into smaller cells.

**Point-in-time features:** Signup counts and friend counts grow until the event starts. If training reads today's value for an impression from last week, the label leaks into the feature. I therefore log the served features and train on that log. A backfill for a new feature must use the value as of the impression time.

### Labels

- **Click:** The user opens the event or taps any button on the card within 30 minutes. With this definition every signup is also a click.
- **Signup:** After such a click, the user signs up or buys within 24 hours of the impression and has not canceled by the end of that window. A signup that arrives by another route is not credited to this impression.
- **Attend:** The user signed up and attended. The label stays unknown until the event ends, and it can stay unknown afterwards.
- **Hide:** The user hides or reports the event.
- **Organizer cancellation:** The attend label is masked, because the outcome says nothing about the user's taste.

### Features

| Group | Examples |
|---|---|
| User | category affinity over 7 and 180 days, language, usual travel distance per category |
| Event | text and image vectors, category, price, capacity left, organizer history, venue history |
| Place | log distance, distance divided by the user's usual distance for that category, travel mode flag |
| Time | hours until start, day and hour match with the user's past attendance, local time zone |
| Social | number of friends going whose replies the viewer may see, close-friend flag |
| Context | surface, device, hour, position (training only) |

The relative distance matters more than the raw distance. A person may travel 40 km for a concert and only 3 km for a book club.

## **Architecture:**

```text
 organizer edits            user actions
       |                         |
       v                         v
 [event store] --change log-> [stream jobs] ----> [online features]
       |                         |                      |
       v                         v                      |
 [integrity + content     [local index by cell]         |
  encoders]------------------>   |                      |
                                 |                      |
 client -> [recommend service] --+----------------------+
              | 1. context and user features
              | 2. retrieval in parallel, about 1,000 unique events
              | 3. light ranker, keep 400
              | 4. heavy ranker, four probabilities each
              | 5. value, diversity, caps, final validity check
              v
           20 events ---> [feature log] --join with outcomes--> [training data]
                                                                     |
           [model registry] <--- offline gates <--- [daily training]-+
                 |
                 +--> shadow -> 1% canary -> A/B test -> full release
```

**Latency budget at the 99th percentile:**

| Step | Budget |
|---|---|
| Request handling and permission | 10 ms |
| User features and history | 20 ms |
| Retrieval, all sources in parallel | 40 ms |
| Candidate features in one batch read | 25 ms |
| Light ranker | 10 ms |
| Heavy ranker | 50 ms |
| Re-ranking and validity check | 10 ms |
| Margin | 35 ms |
| **Total** | **200 ms** |

## **Deep dives:**

### 1. Retrieval

**Hard filters come first:** An event must be public, active, approved by integrity checks, open for entry, allowed for the user's age, and inside the travel limit. Online events skip the travel limit.

| Source | Quota | Purpose |
|---|---|---|
| Local vector match | 500 | personal taste inside the eligible area |
| Friends going | 200 | the social signal |
| Affinity from similar users, by organizer and venue | 200 | collaborative filtering |
| Followed organizers and past venues | 100 | explicit interest |
| Trending in the cell | 100 | strong events for users with little history |
| Online events | 200 | choices without a place |
| Exploration | 100 | new events with few impressions |

The quotas sum to 1,400, and I expect about 1,000 unique events after merging. Listings merge when the venue and start time match and the titles are close. Repeats of a weekly event collapse to the next date.

**Blending:** Scores from different sources are not comparable. The quota protects each source, and then one light model scores the whole union. I keep the source as a feature and log it, so I can measure what each source adds.

**ANN is needed only for online events:** The local set is small after the filters, so an exact scan is simple, has no recall loss, and accepts a new event at once. A filtered ANN search is harder, because a strict place and time filter can remove most of the neighbors it finds. Online events form a large global pool, so they use an ANN index with a small exact buffer for new events.

**Collaborative filtering needs an adjustment:** Two users rarely share the same event, because each event is short and local. The user-event matrix is therefore very sparse. Organizers, venues and categories last for years, so I apply collaborative filtering to them.

**Two-tower model:** The user tower reads profile features and pooled history. The event tower reads content vectors, organizer, venue, category, price and time. Each tower ends in a normalized 128-dimension vector. The loss is a sampled softmax over the other events in the batch. The score is the dot product divided by a small temperature, because normalized vectors only give values between -1 and 1. I subtract the log of each event's sampling probability from its score, because popular events appear more often as in-batch negatives.

**Negatives:** A random negative is usually in another city, so the model can win by learning geography, which the filter already handles. I form batches by metro area and week, so the negatives are events the user could have attended. I add events that passed the light ranker and were shown without a click, and I keep them to a small share because some are false negatives.

### 2. Ranking model: baseline first

1. **Heuristic:** Rank by local popularity times category affinity, reduced by distance. This is also the fallback.
2. **Boosted trees with logistic regression:** The trees turn the tabular features into leaf indexes, and the regression gives a probability. It trains quickly and sets a strong bar.
3. **Neural multi-task ranker:** I would build it when history and content vectors add a measured gain over step 2.

A two-tower model suits retrieval because the event vector can be computed ahead of time. It is weaker for ranking, because the two sides meet only in one dot product. The ranker needs crosses such as "this distance for this category at this hour".

### 3. Ranking model: implementation

| Stage | Input | Output | Runs |
|---|---|---|---|
| Item projection | content vector, 256 | 64 | per event |
| History token | content + action type + time gap + distance bucket | [L+1, 64] | per request |
| History encoder | 2 transformer layers, 4 heads | [L+1, 64] | per request |
| Target attention | candidate as query, history as keys and values | [C, 64] | per candidate |
| Dense block | 60 normalized numbers | [C, 128] | per candidate |
| Concatenate | item, attended history, user summary, item x history, dense | [C, 384] | per candidate |
| Cross network | 3 low-rank cross layers | [C, 384] | per candidate |
| Experts and gates | 4 shared experts, one gate per task | [C, 128] per task | per candidate |
| Heads | 4 linear layers | 4 logits | per candidate |

L is 100 actions and C is 400 candidates.

- **The costly part runs once:** The encoder reads the history one time, and all 400 candidates share its output.
- **Target attention gives each candidate its own view of the user:** A concert attends to past concerts, and a run attends to past runs.
- **Candidates do not attend to each other:** Each score then does not depend on which other events were retrieved, which keeps calibration simple. The re-ranking step handles effects between events.
- **The model has no event id embedding:** An event with a ten-day life collects too few examples, and the learned vector is useless after it ends. Organizer and venue ids last longer, so hashed embeddings for them can join the concatenation.
- **Cross layers build products of features:** Each layer computes `x0 * W(x) + x`, and the low-rank W keeps it cheap.
- **Task gates reduce conflict:** Click likes attractive images, while attendance depends more on distance and time. Each gate picks its own mix of experts.

```python
import torch
import torch.nn as nn
import torch.nn.functional as F

class CrossLayer(nn.Module):              # one DCN-v2 layer, low rank
    def __init__(self, d, rank=64):
        super().__init__()
        self.down = nn.Linear(d, rank, bias=False)
        self.up = nn.Linear(rank, d)

    def forward(self, x0, x):
        return x0 * self.up(self.down(x)) + x

class EventRanker(nn.Module):
    """Scores C candidate events for one user request."""

    def __init__(self, d_dense, n_actions=8, n_gaps=16, n_dists=12,
                 d_content=256, d=64, n_exp=4, n_pos=50):
        super().__init__()
        # The same projection serves history events and candidates.
        self.item_proj = nn.Linear(d_content, d)
        self.action = nn.Embedding(n_actions, d)
        self.gap = nn.Embedding(n_gaps, d)
        self.dist = nn.Embedding(n_dists, d)
        layer = nn.TransformerEncoderLayer(
            d, nhead=4, dim_feedforward=4 * d, dropout=0.1,
            batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(
            layer, num_layers=2, enable_nested_tensor=False)
        self.no_history = nn.Parameter(torch.zeros(1, 1, d))
        self.target_attn = nn.MultiheadAttention(d, 4, batch_first=True)
        self.dense = nn.Sequential(nn.LayerNorm(d_dense), nn.Linear(d_dense, 128))
        width = 4 * d + 128
        self.cross = nn.ModuleList([CrossLayer(width) for _ in range(3)])
        self.experts = nn.ModuleList(
            [nn.Sequential(nn.Linear(width, 256), nn.ReLU(), nn.Linear(256, 128), nn.ReLU())
             for _ in range(n_exp)])
        self.tasks = ("click", "rsvp", "attend", "hide")
        self.gates = nn.ModuleDict({t: nn.Linear(width, n_exp) for t in self.tasks})
        self.heads = nn.ModuleDict({t: nn.Linear(128, 1) for t in self.tasks})
        # Slot 1 is the reference: padding_idx keeps its term at zero.
        self.position = nn.Embedding(n_pos, 1, padding_idx=1)
        nn.init.zeros_(self.position.weight)

    def encode_user(self, h_content, h_action, h_gap, h_dist, h_pad):
        # Runs once per request. h_content: [B, L, 256]. h_pad: True where padded.
        tok = (self.item_proj(h_content) + self.action(h_action)
               + self.gap(h_gap) + self.dist(h_dist))
        # A learned first token keeps attention defined for an empty history.
        tok = torch.cat([self.no_history.expand(len(tok), -1, -1), tok], dim=1)
        pad = F.pad(h_pad, (1, 0), value=False)
        return self.encoder(tok, src_key_padding_mask=pad), pad

    def forward(self, seq, pad, c_content, c_dense, pos=None):
        # seq: [B, L+1, d]. c_content: [B, C, 256]. c_dense: [B, C, d_dense].
        item = self.item_proj(c_content)                              # [B, C, d]
        hist, _ = self.target_attn(item, seq, seq, key_padding_mask=pad,
                                   need_weights=False)                # [B, C, d]
        user = seq[:, :1].expand_as(item)                             # [B, C, d]
        x0 = torch.cat([item, hist, user, item * hist, self.dense(c_dense)], -1)
        x = x0
        for layer in self.cross:
            x = layer(x0, x)
        ex = torch.stack([e(x) for e in self.experts], dim=2)         # [B, C, E, 128]
        out = {}
        for t in self.tasks:
            g = self.gates[t](x).softmax(-1).unsqueeze(-1)            # [B, C, E, 1]
            out[t] = self.heads[t]((g * ex).sum(2)).squeeze(-1)       # [B, C]
        if pos is not None:                                           # training only
            out["click"] = out["click"] + self.position(pos).squeeze(-1)
        return out

def ranking_loss(out, y, w):
    """y: 0/1 labels. w: weights. w["imp"] is 10 on kept negatives, else 1."""
    log_click, log_no_click = F.logsigmoid(out["click"]), F.logsigmoid(-out["click"])
    log_both = log_click + F.logsigmoid(out["rsvp"])                  # log P(click and RSVP)
    # 1 - pq = (1 - p) + p(1 - q). This form stays exact when p and q are near 1.
    log_not_both = torch.logaddexp(log_no_click, log_click + F.logsigmoid(-out["rsvp"]))

    def nll(log_p, log_not_p, label):         # binary cross entropy from logs
        return -(label * log_p + (1 - label) * log_not_p)

    n = w["imp"].sum()
    loss = (w["imp"] * nll(log_click, log_no_click, y["click"])).sum() / n
    loss = loss + (w["imp"] * nll(log_both, log_not_both, y["rsvp"])).sum() / n
    hide = F.binary_cross_entropy_with_logits(out["hide"], y["hide"], reduction="none")
    loss = loss + (w["imp"] * hide).sum() / n
    # w["attend"] is 0 unless the user signed up and the outcome is known.
    att = F.binary_cross_entropy_with_logits(out["attend"], y["attend"], reduction="none")
    return loss + 0.5 * (w["attend"] * att).sum() / w["attend"].sum().clamp(min=1.0)
```

This code was run once on random tensors with 60 dense features. It has 824,510 parameters, every parameter received a gradient, and the loss on one small batch fell from 2.10 to below 0.0001 in 300 steps. That is a check of the wiring, and it says nothing about quality on real events.

**Why the losses multiply:** Training a signup model only on clicked events creates sample selection bias, because serving scores events that nobody clicked. I model `P(click and signup) = P(click) x P(signup | click)` and train that product on all impressions. The click label then also helps the rare signup task.

**Negative sampling:** I keep 10% of the rows with no action and give each a weight of 10. The expected loss matches the full data, so the probabilities need no later correction. An unweighted loss would need `p = q / (q + (1 - q) / 0.1)`, where q is the raw output.

**Position bias:** Top slots get more clicks at equal quality. The click head has a position term during training, and serving omits it. The term for slot 1 is fixed at zero, so a served score means the click probability in slot 1. This works only if some traffic varies position for the same event, so 1% of requests swap nearby slots at random.

**Calibration:** The value formula multiplies and adds probabilities, so each must be correct on average. I fit a small calibration map per head and surface on the most recent held-out day. I check predicted over observed rates by city size, lead time and event age.

### 4. Delayed and missing attendance

An event next month cannot give an attend label today. Three problems follow, and each needs its own fix:

- **Delay:** Click and signup heads train daily on impressions whose windows have closed. The attend head trains only on events that ended.
- **Lead-time bias:** Among recent impressions, only events that were about to start have labels. I sample the attend rows by impression cohorts old enough to be complete, and I use lead time as a feature.
- **Missing labels:** Ticketed events report attendance more often than free ones. I estimate the chance that attendance is observed, from event type and organizer, and weight each observed row by its inverse with a cap. This assumes that those features explain the missing labels, so I test it with a small random survey.

An unknown attend label is never treated as "did not attend".

### 5. Value and re-ranking

```text
value = P(click) * [ a + P(signup | click) * ( b + c * P(attend | signup) + r * margin ) ]
        - h * P(hide)
```

The margin is zero for a free event. Product leaders choose the weights with long-running experiments, because offline data cannot say how much one attended event is worth in clicks.

The re-ranker then applies these rules:

- It picks events one at a time and lowers the score of an event that resembles those already chosen.
- It allows at most 2 events per organizer and mixes events for tonight, the weekend and later.
- It drops an event after 3 views in a week without a click.
- It removes sold-out events and lowers those that will probably sell out.
- It reserves 1 of the 20 slots for exploration.
- It reads status, version, start time and capacity for the final list from the source of truth.

### 6. Freshness and expiry

Three layers keep dead events out, and each covers a failure of the one before:

1. The index removes events when their day partition ends, and the change log carries edits and cancellations.
2. The query compares the entry-close time with the current time plus the estimated travel time.
3. The final check reads the live record for the few events about to be shown.

Every update has a version, and a consumer ignores a version older than the one it holds. A late message therefore cannot bring back a canceled event.

### 7. Cold start

**New event:** Content, organizer, venue and time features work from the first minute. After a few signups, the mean taste vector of those users becomes a feature. The exploration slot gives early views, chosen by predicted value plus a bonus for uncertainty. One slot in 20 supplies 5% of 4B views, or 200M per day. Giving 100 views to each of 1M new events uses 100M per day, so the slot covers the need when views reach the right cities.

**New user:** The learned first token stands in for an empty history. The list starts from local popularity, language, time, visible friends and an optional interest picker. The history feature updates within seconds, so the second request already reacts to the first clicks.

**New city:** The model falls back to shared category patterns, and the search radius grows until enough events qualify.

### 8. Evaluation

**Offline split:** I split by time, train on the past and test on the following days. A random split puts the same event in both sets and inflates the result.

| Layer | Metrics |
|---|---|
| Retrieval | recall at 1,000 for later signups, measured against the events eligible at that time |
| Ranking | normalized cross entropy, AUC within each user, NDCG at 10, calibration ratio |
| List | category spread, share of new events shown, share of organizers reached |
| Slices | new users, new events, small towns, long lead times, languages |

**Online metrics:** The main metric is attended events per weekly user. The fast proxy is kept signups per user. Guardrails are hides, reports, cancellations, latency, coverage and the share of views that go to small organizers.

**Sample size:** Suppose 5% of users sign up in a week and I want to detect a 1% relative change, which is 0.0005. The usual rule gives n = 16 x 0.05 x 0.95 / 0.0005^2, or about 3 million users per arm. Attendance needs more users and a longer wait, because the events must end.

**Interference:** Two users can compete for the last ticket, and a friend's signup changes what others see. A user-level test then leaks effects between arms. I use the user-level test for fast iteration and confirm large launches with randomization by metro area. That test has far fewer units, so it needs a larger effect or a longer run.

### 9. Safety, privacy and feedback loops

- **Friends:** The system counts a friend's reply only if the viewer may see it. The permission check runs at request time, because settings change. Small counts can reveal a person, so features and explanations follow the same rule.
- **Location:** I store a coarse cell and not a trail of points. Precise location needs consent, has a short retention time and can be turned off. The home cell or a chosen city replaces it.
- **Sensitive topics:** Attendance can reveal health, religion, politics or sexuality. Those categories do not feed inferred interests or explanations, and their events appear only through search or an explicit follow.
- **Deletion:** A deletion request removes the raw logs and online features. Later training runs exclude those rows.
- **Abuse:** Fake events and purchased signups are the main threats. New events pass a scam and safety check first. Signup counts exclude suspicious accounts, and organizer reputation limits early reach.
- **Minors:** Age limits are hard filters, and adult strangers' events have stricter rules for teenagers.
- **Feedback loop:** Shown events gain signups, and signups raise their rank. The exploration slot, rate features instead of raw counts, and the randomized traffic all limit this loop.

### 10. Training and release

The history encoder and heads train daily from the previous weights. A full retrain runs weekly and guards against slow drift. Text and image encoders change rarely, because a new encoder requires new vectors for every live event. When it changes, both vector versions run side by side, and the model and index switch together.

A model version pins the code, data window, feature list, encoder version and calibration map. A release passes offline gates, then a shadow run that compares online and logged features, then a 1% canary, and then the A/B test. Rollback changes one pointer in the registry.

## **Trade-offs:**

| Choice | Alternative | Why I choose it | When I would switch |
|---|---|---|---|
| Exact local scan | ANN for everything | full recall and instant updates | an eligible set grows to millions |
| Content and organizer features | event id embeddings | events end before ids are learned | recurring events with a long life |
| Transformer once, target attention per candidate | full attention per pair | cost grows slowly with candidates | a very small candidate set |
| One multi-task model | one model per task | shared data helps rare tasks | tasks conflict and gates do not help |
| Trees as the first launch | neural model first | a fast and strong baseline | content and history show a clear gain |
| Attendance as the goal | signups as the goal | it matches real user value | attendance is observed too rarely |
| Reserved exploration slot | pure ranking | new events get data | the slot hurts the guardrails |
| Ranked list computed on request | daily precomputed lists | place, time and status change by the minute | a weekly email digest |

## **Failure modes and monitoring:**

| Failure | Response | Signal |
|---|---|---|
| Heavy ranker is slow | serve the light ranker's order | timeout rate, share of fallback responses |
| User features are missing | use defaults and local popularity | missing-feature rate |
| One retrieval source fails | the other sources fill its quota | candidates per source |
| Whole service fails | serve a stored trending list for the cell, after a status check | share of stored lists |
| Change log falls behind | the final check still blocks canceled events | age of the oldest unread change |
| Source of truth is down | hide events whose cached status is older than 5 minutes | status age at serving |
| Training and serving features differ | block the release | daily comparison of logged and recomputed values |
| Calibration drifts, for example on a holiday | refit the calibration map | predicted over observed rate by hour |
| Purchased signups | freeze the count and lower reach | sudden signups from new accounts |

**Alerts that page a person:** An impression of a canceled, private or age-restricted event should be zero. Availability and latency also page.

**Alerts that open a ticket:** Feature drift, lower coverage in small towns, fewer views for new events and higher hide rates open a ticket.

## **Follow-ups:**

1. **What runs once per request?** The history encoder runs once. Target attention, cross layers, experts and heads run for each candidate in one batch.
2. **Why no event id embedding?** The event ends before it collects enough data, and the vector has no later use. Content, organizer and venue carry over to the next event.
3. **How do you train on attendance?** I train on complete cohorts of ended events, mask unknown labels, and weight by the inverse chance of observation.
4. **What is wrong with random negatives?** They are mostly in other cities, so the model learns geography. Batches by metro area and week force it to learn taste.
5. **Do you need ANN?** I need it only for online events. The local filters leave a set small enough for an exact scan.
6. **How do you block canceled events?** The index, the query and a final read of the live record each check. Versions stop late updates from reversing a cancellation.
7. **How do you limit popularity?** I use rates with smoothing, correct the sampled softmax for popularity, cap repeats and reserve exploration.
8. **Why can the A/B test mislead?** Tickets are limited and friends influence each other, so users in different arms affect one another. Metro-level randomization reduces this.
9. **How do you protect friends?** The same request-time permission check covers features, scores and explanations.
10. **Offline rose and online did not. What do you check?** I check feature mismatch first, then calibration, then whether the gain came from old events in the log. I also check whether the re-ranker undid the change and whether the test had enough users.
11. **How does the notification variant change?** The system must decide whether to send at all. It sends only above a value threshold, includes the cost of an opt-out, and respects a weekly cap and quiet hours.
12. **How does the group variant change?** I score each member and combine the mean with a penalty for the least satisfied member. The event must be feasible for everyone.

## **What a strong answer shows at each level:**

These descriptions are coaching guidance for this bank. They are not an official Meta rubric.

- **E4:** The candidate draws retrieval, ranking and re-ranking, lists sensible features and labels, and picks a reasonable model and metrics. Time and place filters appear without a hint.
- **E5:** The candidate explains why event ids are weak, handles position bias and leakage, writes the multi-task loss, and gives a latency budget. The tests use a time split and guardrails.
- **E6:** The candidate narrows the problem early and ties the design to attendance. The delayed labels, exact scan, metro-based negatives and interference come up unprompted. The model can be written down layer by layer with shapes and costs.

**Common mistakes:**

- The candidate gives a generic video recommender and mentions expiry only at the end.
- The candidate lists every topic at the same shallow depth. Another report in this bank describes a candidate who was praised for breadth and marked down for not narrowing the problem.
- The candidate names "a transformer" and cannot say what the tokens, query and output shapes are.
- The candidate treats an unknown attendance label as a negative.
