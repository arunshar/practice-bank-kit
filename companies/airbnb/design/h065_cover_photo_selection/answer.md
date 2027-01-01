# h065: Choose the cover photo that improves booking, full design answer

**Answer in brief:** The system ranks the photos of one listing in two stages. An image-quality model gives every photo a score, and a ranker then orders the photos of each listing with the listing's context. Randomized traffic teaches the ranker what a cover changes, because logged clicks are biased by the current photo order. A cautious rule replaces the first photo only when the evidence is strong. A daily batch job stores the choice in the listing record, so search needs no extra call. An A/B test over guests measures clicks and bookings, and a cover change that loses bookings does not launch.

**Plan for 60 minutes:**

| Minutes | Content |
|---|---|
| 0 to 8 | Decision, goal metric, host control and scale |
| 8 to 15 | Architecture and the logging loop |
| 15 to 32 | Labels, features, baseline and model |
| 32 to 45 | Offline evaluation and the A/B test |
| 45 to 52 | Serving, exploration and feedback loops |
| 52 to 60 | Trade-offs, safety and the interviewer's choice |

## **Clarify:**

| Question | Default used here |
|---|---|
| Which listings are in scope? | Those with at least 5 photos. The others keep the first photo |
| Is there one cover per listing or one per viewer? | One per listing first, then a few trip segments if the data supports them |
| Which goal comes first? | The source says clicks first and bookings second. I train on clicks, and I propose that a loss in bookings blocks a launch |
| How often do we score? | A daily batch run. The source also accepts a weekly one |
| Is there click data from an experiment with random photo order? | I ask, because this decides the framing |
| Can the host refuse? | Yes, the host can lock a cover or opt out |
| Which surface is this? | The search card only |
| May we randomize? | Yes, for 5% of guests, within a safe shortlist |
| Which photos are allowed? | Real photos of this home that pass quality and honesty checks |

**Framing:** This is a ranking problem inside one listing. The candidates are its eligible photos, and the search page has already decided to show the listing. The score of photo `p` for listing `l` in context `c` is:

```
value(p | l, c) = P(click | p, l, c) x P(book | click, p, l, c)
```

**Why both terms matter:** The first term rewards attraction, and the second punishes a photo that promises too much. Photo A with 5.0% and 0.25% gives 1.25 bookings per 10,000 impressions. Photo B with 6.0% and 0.19% gives 1.14, so B wins on clicks and loses on bookings.

**The order of the two goals:** The source makes click-through the main goal and booking the second one. I repeat this order first, and then I argue for one change. Clicks are the right training signal, because there are 400 of them for each booking. They are a risky launch criterion, because a cover can win clicks by promising something that the home is not. So I keep click-through as the goal that the model improves, and I add one condition: bookings per guest must not fall. If the interviewer wants only the reported order, click-through stays the primary metric, and bookings become a guard metric with a fixed limit, such as a loss of at most 0.5%.

**The two accepted framings:**

| | (a) Rank the listing's own photos | (b) Score each photo on its own |
|---|---|---|
| Question it answers | Which photo of this home gets the click? | How good is this photo in general? |
| Labels | Click-through rate per photo from an experiment that randomized the photo order | A set of photos that people labeled as attractive or not |
| Strength | It measures the outcome that we want | It needs no traffic and works on the first day |
| Weakness | It needs an experiment | A pretty photo may not fit this home |

I use (b) as the first stage and as the starting point without click data, and I use (a) as the second stage.

**It is a causal question:** We want to know what happens if we change the cover. A log in which each listing showed one cover cannot answer that alone, because good listings often have good photos too.

## **Scale:**

All inputs are assumptions from question.md. The GPU speed is a planning value that a load test must confirm.

**Traffic:**

- 50M searches x 18 cards = 900M card impressions a day.
- Peak searches are 50M / 86,400 x 3 = about 1,740 a second. Each one reads 18 covers, which is about 31,250 cover reads a second.
- 900M x 5% = 45M clicks a day, and 45M x 0.25% = 112,500 bookings a day.
- Over 14 days this is 1.575M bookings from 40M guests, or about 3.9% of guests. I round this to 4% below.

**Photos:**

- 8M listings x 25 photos = 200M photos.
- One GPU that embeds 500 images a second needs 200M / 500 = 400,000 seconds, or 111 GPU hours, for the first pass.
- 2% daily change is 4M photos, or 2.2 GPU hours a day.
- A 512-byte embedding (512 values in int8) for each photo takes 200M x 512 = 102 GB.

**Serving map:**

- One entry of 128 bytes per listing takes 8M x 128 = 1.0 GB. Eight trip segments would take 8.2 GB. Both fit in memory on each cache node.

**Logs:**

- 900M impressions x 200 bytes = 180 GB a day, or 16.2 TB for 90 days before compression.

**The number that shapes the design:**

- An average listing gets 900M / 8M = 112.5 impressions a day.
- To detect a 10% relative change in a 5% click rate, with 80% power and a 5% two-sided test, I need about 29,800 impressions per photo.
- Four photos need about 119,300 impressions, which is about 1,060 days for an average listing.
- The same test on bookings needs about 12.6M impressions per photo. For four photos, that is more than 1,200 years for an average listing.

So most listings can never learn their best cover alone. The system must share what it learns across listings, and listing data can only adjust a shared prediction.

## **API:**

The chosen cover is a field of the listing record (`cover_photo_id`, `policy_version`), so normal search traffic reads it with the rest of the card. The call below serves only guests in the exploration group or in a test arm, whose covers differ from the record. During the first A/B test that can be all guests, so the sizes above use full traffic.

```
# Internal, called by search for guests in an experiment
POST /v1/covers:batchGet
{
  "request_id": "r-52",
  "guest_key": "g-901",
  "listing_ids": ["L1", "L2"],
  "context": {"segment": "family", "device": "mobile"},
  "deadline_ms": 5
}

200 OK
{
  "covers": [
    {"listing_id": "L1", "photo_id": "p7", "source": "model", "propensity": 1.0},
    {"listing_id": "L2", "photo_id": "p1", "source": "explore", "propensity": 0.25}
  ],
  "policy_version": "cover-14"
}

# Host settings
PUT /v1/listings/L1/cover-setting
{"mode": "auto" | "locked" | "off", "photo_id": "p1"}
```

- `propensity` is the probability that the assigned policy gave this photo. The log needs it for unbiased evaluation later.
- `source` is one of `host`, `model`, `explore` or `fallback`.
- A write to the host setting checks that the caller owns the listing. It also invalidates the cached cover at once.
- Assignment is a hash of guest, listing and policy version, so one guest keeps seeing the same cover.

## **Data model:**

| Record | Key | Main fields |
|---|---|---|
| Photo | photo_id | listing_id, host_order, uploaded_at, content_hash, status |
| Photo features | photo_id, encoder_version | embedding, room type, quality scores, policy flags |
| Listing record | listing_id | cover_photo_id, policy_version, title, description, and the other listing fields |
| Cover setting | listing_id | mode, locked_photo_id, updated_at |
| Cover decision | listing_id, segment | shortlist, chosen photo, expected lift, confidence, policy_version, decided_at |
| Impression log | impression_id | guest key, listing, photo, crop, position, source, propensity, policy_version, time |
| Outcome log | event_id | impression_id, type (click, long view, save, checkout, booking, cancellation), time |
| Decision history | listing_id, decided_at | old photo, new photo, reason code |

- The log uses a guest key that can be rotated, not an account name.
- Decision history lets support explain a change to a host, and it makes rollback simple.

## **Architecture:**

```
 OFFLINE AND NEARLINE
 photo upload/delete --> feature job (embed, tag, quality, policy)
                               |
                               v
                         photo features
                               |
 logs --> join outcomes --> training --> registry --> scoring job
   ^      (7 day window)                                |
   |                                                    v
   |                          host settings --> decision rule --> listing record
   |                                                                |  and cover map
 -------------------------------------------------------------------+----
 ONLINE                                                             v
 guest --> search --> ranker orders listings --> cover from the listing record,
   ^                                                 | or from the map in a test
   |                                                 v
   +---- cards with cover URL <---- log impression, photo, position, propensity
```

1. The feature job runs when a photo is added. It embeds the photo, tags the room and applies the eligibility checks.
2. The scoring job ranks the eligible photos and keeps a shortlist of up to four. The host's cover is always in it if it is eligible.
3. The decision rule keeps the first photo or replaces it. It writes the choice into the listing record once a day, and it writes the shortlist into the cover map.
4. Search reads the cover from the listing record. For a guest in an experiment, it reads 18 covers from the map in one batch call. A timeout shows the cover of the listing record.
5. The card logs what the guest saw, and only when the card was really on the screen.

## **Deep dives:**

### 1. Labels

| Signal | Use | Weakness |
|---|---|---|
| Click on the card | Main volume, 45M a day | Rewards clickbait |
| Long view, save, checkout start | Middle steps toward booking | Partly depends on price and dates |
| Booking within 7 days | Final goal, 112,500 a day | Rare and late |
| Early cancellation or a "not as described" complaint | Penalty and guardrail | Very rare and very late |

- I train one model with several heads. The rare booking head then shares its layers with the frequent click head.
- Rows younger than 7 days have incomplete booking labels. I use them for the click head only.
- Impressions that were never on screen are dropped, because they are not negatives.

**Where the training data comes from:**

The source calls this the hardest part. The logged click rate of a photo is biased by the current photo order, because the first photo got nearly all of the impressions. Saying this early is the senior signal.

1. **Randomized covers:** The 5% exploration traffic gives 45M impressions and 5,625 bookings a day. This is the most trusted source, because the photo was assigned by chance.
2. **Cover changes by hosts:** A before and after comparison helps with pretraining. Hosts often change price or season at the same time, so I give it low weight.
3. **Clicks inside the gallery:** These show what guests look at, but they come after the click on the card. I use them as a feature only.
4. **Human pairs:** Raters choose the photo that shows the home better. This trains the quality score and the honesty checks.
5. **An external image model:** A CLIP-style model places images and text in one space, so it can score how well a photo matches a phrase such as "a bright, tidy bedroom". It gives a first quality score without any click. A few thousand rated pairs then adapt it to homes.

### 2. Features

| Group | Examples |
|---|---|
| Photo content | Embedding from a pretrained image encoder, room type, indoor or outdoor, view, presence of people or text |
| Photo quality | Sharpness, brightness, tilt, resolution, how well the card crop keeps the subject |
| Composition | Position of the main subject on the lines that cut the image into thirds, color harmony, clutter |
| Match with the listing | Similarity between the photo and the title or description, home type, amenities, whether the photo shows the feature that makes this home different |
| Context | Season, destination type, trip segment, device |
| History | Smoothed click rate of this photo, with its impression count |
| Nuisance | Card position, page number, nearby cards |

- **Nuisance features** are used in training to explain clicks. Scoring sets them to a fixed value, so a photo gets no credit for a good position.
- **Leakage check:** All history features are computed as of the impression time.

### 3. Baseline and model

**Baseline 0:** Keep the host's first photo. Every later step must beat this one.

**Baseline 1:** Apply the eligibility checks, then pick the photo with the best quality score. Fixed preferences by home type break ties. This version needs no clicks, and it can ship as a suggestion to hosts.

**Main model in two stages:**

1. **Quality score per photo:** A small network on top of the image embedding predicts the raters' choice. It sees only the photo, so it can score a photo on the day of its upload.
2. **Ranker per listing:** A second model orders the photos of one listing. Its inputs are the quality score, the embedding, the match with the title and description, and the listing and context features.

The source says that gradient boosted trees or a small network on the embedding are typical for both stages. Two stages are easy to check and to ship one after the other. For the click head of the second stage:

```
logit P(click) = a(listing) + b(position) + f(photo, listing, context)
```

- The listing term `a` holds price, location and reviews. It is the same for all photos of a listing, so it cancels when I compare them.
- The photo term `f` is what we want. I train it with a pairwise loss on randomized impressions of the same listing.
- The booking head has the same shape. Its photo effect is shrunk strongly toward zero, because the data is thin.
- I keep the image encoder frozen at first. I fine-tune its last layers only if that wins offline, because a new encoder means a new 111 GPU hour pass.

**Listing-level update:** The model's score becomes a prior, and the listing's own data adjusts it. A Beta distribution makes this easy to explain:

| | Host cover A | Candidate B |
|---|---|---|
| Model prior, worth 400 impressions | 5.0%, Beta(20, 380) | 5.5%, Beta(22, 378) |
| Observed | 50 clicks in 1,000 | 62 clicks in 1,000 |
| Posterior | Beta(70, 1330), mean 5.0% | Beta(84, 1316), mean 6.0% |
| P(B is better than A) | | 0.63 before the data, 0.88 after it |

**Decision rule:** I replace the host's cover only when three conditions hold:

1. The probability that the new cover gives more bookings per impression is at least 0.90. I get it by drawing many samples from the click posterior and from the booking head's uncertain effect, and multiplying them.
2. The booking head does not predict a clear fall in bookings per click.
3. The last change was at least 14 days ago.

If the interviewer keeps clicks as the only main goal, condition 1 uses clicks alone, and condition 2 still protects bookings.

A photo with fewer clicks can still win under this rule if it brings more bookings. In the example, B leads on clicks with probability 0.88. If the booking head sees no difference between the photos, its uncertainty can only pull this number toward 0.5. The result is below 0.90, so the host's cover stays for now. The 0.90 limit is a starting value that I would tune against the exploration data.

### 4. Exploration

- **Pure random part:** 5% of guests see a photo drawn evenly from the shortlist. With four photos the propensity is 0.25. This data trains and evaluates every future model.
- **Cost:** If random covers book 4% worse, then 5% x 4% = 0.2% of bookings are lost, or 225 a day. That is a real price, so a product owner must agree to it.
- **Adaptive part, later:** Thompson sampling can move traffic toward better photos for popular listings. Clicks arrive quickly, so they drive the updates, and the booking head can veto a photo.
- **Why I do not start with the bandit alone:** Its data is harder to reuse, bookings arrive late, and small listings get too little traffic for it to help.

### 5. Offline evaluation

- **Split:** I split by time and by listing. The photos of a test listing are never seen in training.
- **AUC against the next click:** This is the offline metric that the source names, on a group of listings and guests held out from training. I compute it among photos of the same listing on random traffic. Over all listings together, a model can reach a high AUC just by knowing which homes are popular.
- **Ranking quality:** I measure how often the model picks the better photo of a randomized pair, and I report it by home type, country and impression count.
- **Calibration:** Predicted and observed click rates should match inside each score group.
- **Policy value:** I estimate bookings for a new policy from the 5% random traffic with inverse propensity weights:

```
SNIPS(new) = sum( match_i x reward_i / propensity_i ) / sum( match_i / propensity_i )
match_i = 1 when the new policy would have shown the same photo
```

- **Precision:** With four photos, one in four random impressions matches the new policy. In 28 days that is 5,625 / 4 x 28 = 39,375 matched bookings. The relative standard error is about 1 / sqrt(39,375) = 0.5%.
- Offline value filters weak models. It does not replace the online test.

### 6. The A/B test

- **Unit:** I randomize by guest, so one guest has one consistent experience.
- **Arms:** The control shows host covers, and the treatment shows the policy. Both use the same search ranker version.
- **Primary metrics:** The source names click-through and bookings as the two primary metrics. I ask for a clear gain in click-through and for no loss in bookings per guest, counting only bookings that are not cancelled early. A gain in bookings is the best result.
- **Guard metric from the source:** Time to first click. If guests need longer to find a home that they want to open, the new covers made the page harder to read.
- **Secondary metrics:** Bookings per click, saves and searches per booking.
- **More guardrails:** Cancellations, "not as described" complaints, host opt-outs, page latency and the share of bookings that goes to small hosts.
- **Clicks are quick to measure:** A 1% relative change in a 5% click rate needs about 3.0M impressions per arm if impressions were independent. Impressions of one guest are related, so the real number is several times larger. One day still gives 450M impressions per arm. A test that stops at the click result would finish in a day, and it could launch covers that lose bookings.
- **Size for bookings:** With a 4% base rate, a 1% relative change needs about 3.8M guests per arm. A 0.5% change needs about 15.1M per arm, or 30.1M in total. That fits in the 40M guests of a 14 day period.
- **Length:** I enroll for 14 days and wait 7 more for bookings to arrive. I fix this plan before the start and do not stop early on a good day.

**Interference:** Homes are limited. A guest in the treatment can book a home that a control guest wanted, and this can overstate the gain. I confirm a large launch with a test that assigns whole destinations, and I accept its lower power. I also keep 2% of guests on host covers for a long period.

**A trap to name aloud:** Randomizing by listing measures how much a listing gains against its neighbors. Better covers can move bookings from one home to another with no gain in total. This is why the main test is by guest.

### 7. Feedback loops

- **With the search ranker:** A new cover changes the listing's click rate, and the ranker uses that rate. The gain can then grow through position alone. I log position, tag click history with the photo version, and give the ranker's team notice of each launch.
- **With my own model:** The model sees more data on photos that it already likes. The 5% random traffic stays on after launch to correct this.
- **Winner's curse:** The best of four noisy estimates is usually too high. The shared prior pulls it back, and the reported lift comes from fresh traffic.

### 8. Safety and honesty

- **Eligibility comes before the score:** A cover must show the home itself. I exclude nearby sights, text overlays, stock images, recognizable faces and heavy edits.
- **Shared spaces:** For a private room, a photo of a shared pool needs care. The cover should show the room, or the card should say that the space is shared.
- **Fairness to hosts:** I compare lift for hosts with professional photos and hosts with phone photos. A host with weak photos gets advice about what to retake.
- **Bias toward stock photos:** A quality model trained on attractive photos prefers images that look like an advertisement. I compare its choices with raters who judge honesty, and I limit its weight when random traffic disagrees with it.
- **Guest privacy:** Segments come from the current search, such as party size and dates. I do not infer sensitive traits.

### 9. Serving

- The daily job writes the choice into the listing record, as the source suggests. Search already reads that record, so the added latency is close to zero.
- The cover map holds the shortlists in memory for guests in an experiment. Its lookup is one batch call for 18 listings. No image model runs during a search.
- A host lock or a deleted photo travels on a fast path with a one minute target, because a daily run would be too slow for it.
- If the chosen photo is missing, the service returns the next eligible photo, and then the host's first photo.
- Image files for shortlisted crops are resized ahead of time, so a new cover does not load slowly.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| One cover per listing | More data per photo, easy to explain | Misses differences between guests | When segments show a clear gain in the random traffic |
| Clicks for learning, bookings as a condition | Fast learning with a check on real value | A launch waits for late labels | Use clicks alone only for small, reversible changes |
| Cover stored in the listing record | No extra call and no new failure | One cover for all guests | When covers per viewer prove useful |
| Two stages | A new photo gets a score at once, and each stage is easy to check | The first score can carry a bias into the second | Train one network when random traffic is plentiful |
| Shared model with a listing update | Works for small and new listings | May miss an unusual home | When a listing has enough traffic, its own data takes over |
| Frozen encoder | Cheap and stable | May miss travel details | When fine-tuning wins on randomized pairs |
| Computed ahead of time | Fast and safe serving | Reacts in hours | When real-time context proves useful |
| Uniform exploration | Clean data for any later model | Loses some bookings | Shrink it once the model is stable, but keep some |
| High bar for a change | Protects host trust | Slower gains | Lower it when hosts accept most changes |

## **Failure modes and monitoring:**

| Failure | How I notice | Response |
|---|---|---|
| Cover map is slow for guests in an experiment | p99 latency, share of `fallback` | Show the cover of the listing record |
| Cover points to a deleted photo | Image error rate by source | Next eligible photo, and repair the event stream |
| Host lock is ignored | Audit of served covers against settings | Treat as an incident and roll back the policy |
| Clickbait drift | Clicks up while bookings per click fall | Freeze changes and raise the weight of the booking head |
| Broken outcome join | Ratio of bookings to impressions by hour | Pause training for those days |
| Wrong propensities | Observed photo shares against logged ones | Exclude the period from training and evaluation |
| Embedding version mix | Version count in the scoring job | Block the decision step until versions match |
| One photo type dominates | Share of covers by room type | Review the slice with raters |
| Overfitting to a season, such as snow on cabins in winter and beaches in summer | Lift by month against the 2% holdout, and a test period from another season | Train on a full year, and add season to the context |
| Bias toward stock-photo looks | Share of covers that raters call staged | Lower the weight of the quality score, and add rated pairs |
| New listing with missing photos | Count of listings below 5 photos | Keep the first photo, and ask the host for more |

**Launch steps:** The policy first runs in shadow and writes decisions that nobody sees. Raters check a sample for honesty. It then goes to 1% of guests as a canary, then to the A/B test, and then to all opted-in listings. One flag returns every card to the host's cover.

## **Follow-ups:**

1. **No clickstream data at all:** I start with the second framing. An external CLIP-style model scores each photo for quality and for its match with the title and description. Raters then compare a few thousand pairs of photos from the same home, and I adapt a small network on the frozen embedding to their choices. I check it on held-out pairs. I show the result to hosts as a suggestion first. In parallel I ask for a small experiment that randomizes the cover for 5% of guests, because rated beauty is only a guess about clicks. Once those clicks arrive, they train the second stage, and the external score becomes one of its features.

2. **Clicks up by 3% and bookings flat:** By the reported goal order this looks like a win, so I say why I wait. I do not launch before I know that bookings did not fall. I look at bookings per click, short visits and the confidence interval on bookings. If bookings per click fell, the covers attract the wrong guests. If the interval is wide, the test was too small, and I extend it only through a new planned test.

3. **Training on logged click rates:** Each listing mostly showed one cover, so photo quality is mixed with price, place and position. The model would learn that covers of popular homes are good covers. Randomized pairs inside one listing remove this problem.

4. **One test per listing:** An average listing would need about 1,060 days to compare four covers on clicks. A listing with 100 times the average traffic would need about 11 days. Only the most popular listings can support their own test.

5. **Marketplace gain or a shift between listings:** I compare total bookings per guest across the arms of the guest test. Then I run the test by destination, where most competition stays inside one arm. If both show a gain, the total grew.

6. **New listing or new photo:** A new listing keeps its first uploaded photo until the model has confidence, which is also what the source expects. The quality model scores every new photo with no history, so the photo can enter the shortlist. The system can also show the host a suggestion right after upload.

7. **Per-viewer covers:** I first test whether the best photo really differs by segment, using the random traffic. For example, families may prefer a photo of the yard. I start with about eight segments, which needs only 8.2 GB. A cover for each guest splits the data further and makes a home hard to recognize later.

8. **Host control:** The host sees the current cover, the suggestion and a simple reason. The host can accept, lock or turn the feature off. I never promise a number of bookings, and I report the average effect honestly.

9. **The ranker uses past click rate:** The old rate belongs to the old cover, so the ranker is wrong for a while after a change. The new rate can also raise the listing's position, which mixes two effects. I version the click history by photo, and I test the cover policy with the ranker held fixed.

10. **Misleading photos:** Eligibility rules remove the clear cases before scoring. The booking head lowers photos that attract clicks without bookings. Complaints and early cancellations are guardrails, and raters check a sample each week.

11. **Generative editing:** I would not generate a cover, because the guest pays for a real place. Small corrections such as cropping, rotation and brightness are fine when the host approves them. A generative model could write advice for the host, such as asking for a daytime photo of the main room.

## **What a strong answer shows at each level:**

The report gives no level, so this is this bank's own guide. The source adds one hint: the senior signal is to see that the click rate is biased by the current photo order.

- **Mid-level:** The candidate uses image embeddings, ranks photos by predicted clicks and proposes an A/B test. The candidate needs prompts on booking, cold start and host control.
- **Senior:** The candidate repeats the reported goals, protects bookings, sees that logged clicks are biased and asks for randomized data. The design shares learning across listings, computes covers ahead of time and has a fallback.
- **Staff:** The candidate shows with arithmetic why tests per listing fail. The design handles interference between guests, the loop with the ranker and the price of exploration. The candidate raises honesty and host trust without a prompt and says what evidence would stop the project.

**Common mistakes:** Weak answers jump to an image model before naming the goal. Others treat attractiveness as the label, run one bandit per listing with no shared prior, or forget that the host owns the photos.
