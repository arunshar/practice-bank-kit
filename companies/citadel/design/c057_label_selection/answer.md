# c057 answer: Choose 200 useful items to label out of 1 million

The report does not state the expected answer. This page gives a defensible design, and the interviewer may have had another one in mind.

**Answer in one minute:** "Useful" describes the whole set of 200, because near-copies waste the budget. I turn each item into numbers so that similar items sit close together. I remove duplicates and then split the budget three ways. The first 40 items are uniformly random, and I keep them for an honest check. The next 120 cover the common kinds of item. The last 40 cover groups that the first picks left far away. The function runs once, so it cannot learn from early labels, and variety inside the batch matters most.

## **Clarify:**

Ask these questions first. If the interviewer stays silent, state the default and continue.

| Question | Default |
|---|---|
| What will the labels be used for? | They train a first classifier. |
| What is one item? | It is a short company news text. |
| Is there a model or any label today? | There is none. |
| Are some mistakes or rare cases worth more? | All count equally, but rare groups must be seen. |
| Does "called once" forbid a second round? | Yes, all 200 ids are returned together. |
| May I read the item content? | Yes. |

**If the word "features" causes confusion:** Drop the word. Say "I need a way to tell whether two items are alike, such as shared words, the same sector or a similar size."

**Why random is acceptable:** It is unbiased, it needs no assumptions, and it takes one line. It also repeats common items and often misses rare ones.

**When random cannot be beaten:** If the function sees only opaque ids, the items are interchangeable to it. Every rule then has the same expected value as a random draw. Any gain must come from content, metadata or a model, so asking for one of these is part of the answer.

**What "called once" rules out:** Least recently used and most frequently used are cache policies. They need a history of accesses, and one call has no history. The median and p99 describe a column of numbers, but they do not choose a varied set by themselves. They do help in the scalar variant under **Follow-ups:**.

## **Scale:**

The encoder speed, labeling times and vector sizes below are planning assumptions.

- **Budget share:** 200 / 1,000,000 = 0.02%, so each label stands for 5,000 items.
- **Rare groups under random sampling:** A group with share p is missed with probability (1 - p)^200.

| Group share | Expected random picks | Chance that random misses it |
|---|---|---|
| 5% | 10 | about 0.004% |
| 1% | 2 | 13% |
| 0.1% | 0.2 | 82% |

- **Encoding:** 1,000,000 items at 2,000 items per second take 500 seconds, or about 8 minutes.
- **Raw vectors:** 1,000,000 x 384 numbers x 4 bytes = 1.54 GB.
- **Reduced vectors:** 1,000,000 x 64 numbers x 4 bytes = 256 MB, which fits in memory.
- **Coverage table:** 10,000 candidates x 50,000 reference items x 4 bytes = 2 GB. Building it takes 10,000 x 50,000 x 64 = 32 billion multiply-adds.
- **Tail scan:** 1,000,000 items x 120 picks x 64 = 7.7 billion multiply-adds.
- **People:** 200 items x 2 labelers x 3 minutes = 20 hours. If 15% need a third person for 5 minutes, that adds 30 x 5 = 150 minutes, or 2.5 hours.

The computing takes minutes and the labeling takes about 22.5 hours. It is therefore worth spending more compute to choose better items.

## **API:**

```text
select_for_labeling(pool_uri, budget=200, audit=40, tail=40, seed, encoder_version)
    -> selection_id, rows of (item_id, stage, reason, inclusion_prob or null)

export_label_tasks(selection_id)      -> tasks in shuffled order, with the stage hidden
submit_label(task_id, labeler_id, label, confidence, note)
get_labels(selection_id)              -> settled labels with their stage
```

The same inputs and seed return the same ids. A retry with the same `selection_id` returns the stored rows, so one job cannot spend the budget twice.

## **Data model:**

- **item:** `item_id`, `text_uri`, `published_at`, `ticker`, `sector`, `source_type`, `content_hash`, `dup_group_id`
- **vector:** `item_id`, `encoder_version`, `values[64]`
- **selection:** `selection_id`, `pool_snapshot`, `encoder_version`, `seed`, `budget`, `config`, `code_version`
- **selection_row:** `selection_id`, `item_id`, `stage` (audit, core or tail), `rank`, `reason`, `inclusion_prob`
- **label:** `item_id`, `labeler_id`, `label`, `confidence`, `guideline_version`, `created_at`
- **gold:** `item_id`, `label`, `how_settled`

Only the audit rows have a simple known probability, which is 40 / 1,000,000. The greedy rows store null, because a deterministic choice has no useful sampling weight.

## **Architecture:**

```text
 1M raw items (fixed snapshot)
        |
        +--> [A] uniform random 40 ------------------------> AUDIT SET
        |                                                       |
        v                                                       | same story as
 [B] validity filter, near-duplicate groups <-------------------+ an audit item: drop
        |
        v
 [C] frozen encoder -> 384 numbers -> 64 numbers, unit length
        |
        v
 [D] core: greedy coverage ----> 120 items ----+
        |                                      |
        v                                      |
 [E] distance of every item to the core        |
     farthest 1% -> greedy coverage            |
        |                                      |
        +----------> 40 tail items ------------+
                                               v
                       200 shuffled tasks -> 2 labelers -> settle -> gold
                                               |
                160 core and tail labels: train and tune
                 40 audit labels: one final check
```

The audit is drawn from the raw pool before any cleaning. It therefore describes the real pool, including junk and duplicates. Junk receives an "invalid" label.

### ML framing

- **Decision:** The selector chooses a set S of 200 ids. The true goal is a low error on the pool after training on the labels of S.
- **Proxy:** That error is unknown before labeling, so the selector uses coverage. It keeps the average item close to at least one labeled item.
- **Key assumption:** Nearby items usually share a label. If this fails, coverage loses its advantage, so the encoder choice matters.

### Labels

- **Guide:** Write one page with a definition and three examples per class, plus an "unclear" option. The examples come from outside the 200 tasks.
- **Quality:** Report Cohen's kappa, which measures agreement beyond chance. Low agreement usually means that the definition needs work.
- **Bias control:** Hide the later price move from labelers, because hindsight would leak the future into the label. Also hide the stage.

### Features

- **Main input:** Use the text vector from a frozen encoder. Training a new encoder on 160 labels would overfit.
- **Metadata:** Use sector, source type and month to check balance after selection. A minimum quota per sector is an option if the business needs one.
- **Time safety:** Use only facts known at publication time. Record the encoder's training cutoff, because it may already know later events.

### Model and baseline

- **Selection baselines:** Compare with uniform random 200, and with random sampling stratified by sector.
- **Simple selector:** Run k-means with 120 groups and take the real item nearest each center. This is a good first version to say aloud.
- **Downstream baselines:** Use the majority class, a keyword list and a zero-shot language model.
- **Downstream model:** Fit a strongly regularized logistic regression on the 64 numbers. Choose the regularization by cross-validation on the 160 items, and keep duplicate groups in one fold.

## **Deep dives:**

### 1. Greedy coverage for the core 120

Let d(i, S) be the cosine distance from item i to its nearest pick, capped at 1. Choose S to maximize the total drop in distance:

```text
F(S) = sum over reference items i of (1 - d(i, S))
```

This is the facility location objective. Each new pick helps less than it would have helped earlier, so F has diminishing returns. The greedy method therefore reaches at least 1 - 1/e, or about 63%, of the best possible F for the candidates and reference items given. That bound covers F only and promises nothing about model accuracy.

Diminishing returns also make the greedy method fast. An old gain is an upper limit on the current gain, so a heap can skip most updates. This is called lazy greedy.

Comparing all 1 million items with each other needs 10^12 pairs. The job uses 10,000 random candidates and 50,000 random reference items for the core. Common groups survive this sampling, but rare groups may not. A group of 100 items has only one expected candidate, and it has none about 37% of the time.

### 2. The tail 40

The tail stage repairs that weakness by scanning the full pool.

1. Compute the distance from every remaining item to its nearest core pick.
2. Keep the farthest 1%, which is about 10,000 items.
3. Run the same greedy coverage inside this shortlist and take 40 items.

Taking the 40 farthest items directly would collect broken text and one-off oddities. Coverage prefers a far item with many close neighbors, because one label then helps a whole group.

### 3. The audit 40

The core and tail picks are biased on purpose, so accuracy on them does not describe the pool. The 40 random items do, but they are few:

- **Worst-case margin:** 1.96 x sqrt(0.5 x 0.5 / 40) = 15.5 percentage points either way.
- **Zero errors in 40:** The true error rate could still be 7.2% at the one-sided 95% level, because 1 - 0.05^(1/40) = 0.072.

The audit can catch a badly broken model. It cannot rank two similar models. Say this before the interviewer does.

### 4. Code sketch for a shared editor

The phone screen placed this question in the coding half, so be ready to write it. This version uses the standard library, and it expects unit vectors with duplicates already removed. Its audit therefore describes the deduplicated pool, while the full design draws the audit from the raw pool. It uses one sample for both candidates and reference items. Its default sample of 1,000 items keeps the pure Python tables small. The same setting limits the tail shortlist to 1,000 items, while the design calls for about 10,000. A production job would replace the inner loops with matrix operations.

```python
import heapq
import random

def gap(a, b):
    """Cosine distance of two unit vectors, capped at 1 so outliers cannot dominate."""
    return min(1.0, 1.0 - sum(x * y for x, y in zip(a, b)))

def cover(vecs, pool, ref, near, k):
    """Lazily pick k pool ids that most reduce the summed gap from ref to its nearest pick."""
    near = list(near)
    rows = {c: [gap(vecs[c], vecs[r]) for r in ref] for c in pool}

    def gain(c):
        return sum(n - g for n, g in zip(near, rows[c]) if g < n)

    heap = [(-gain(c), c, 0) for c in pool]
    heapq.heapify(heap)
    picks = []
    while heap and len(picks) < k:
        _, c, seen = heapq.heappop(heap)
        if seen == len(picks):          # The gain is current, so c is the best pick.
            picks.append(c)
            near = [min(n, g) for n, g in zip(near, rows[c])]
        else:                           # The gain is stale, and it can only have shrunk.
            heapq.heappush(heap, (-gain(c), c, len(picks)))
    return picks

def select(vecs, k=200, audit=40, tail=40, pool=1000, seed=7):
    """Return {"audit", "core", "tail"} id lists. vecs are unit vectors, deduplicated."""
    if not 0 < k - audit - tail <= pool or tail > pool:
        raise ValueError("need 0 < k - audit - tail <= pool and tail <= pool")
    n = len(vecs)
    if n <= k:
        return {"audit": [], "core": list(range(n)), "tail": []}
    rng = random.Random(seed)
    audit_ids = rng.sample(range(n), audit)
    held = set(audit_ids)
    rest = [i for i in range(n) if i not in held]

    sample = rng.sample(rest, min(pool, len(rest)))
    core = cover(vecs, sample, sample, [1.0] * len(sample), k - audit - tail)

    used = set(core)
    dist = {i: min(gap(vecs[i], vecs[c]) for c in core) for i in rest if i not in used}
    size = min(pool, max(tail, n // 100), len(dist))
    far = heapq.nlargest(size, dist, key=dist.get)
    return {"audit": audit_ids, "core": core,
            "tail": cover(vecs, far, far, [dist[i] for i in far], tail)}
```

A toy run checked this sketch on 20 synthetic pools of 20,000 vectors with 16 numbers each. Each pool had 30 large groups and one group with a 0.1% share. The sketch picked at least one item from the small group in 20 of 20 pools, and uniform random did so in 4 of 20. Theory predicts 18% for random, or about 3.6 of 20. The groups were well separated, so this only shows that the code behaves as intended. It says nothing about real news text.

With pool size m, core size k and n items, building the core table costs O(m^2 d). The greedy step costs O(k m^2) in the worst case, and the heap usually skips most of that work. The tail scan costs O(n k d), and the tail shortlist needs its own table of the same kind.

### 5. Offline metrics

- **Selection quality without labels:** Report the mean and p95 distance from a pool item to its nearest pick. Report the share of each sector, and count duplicate pairs inside the 200, which should be zero.
- **Proof that it beats random:** Take a similar public dataset that already has labels, and hide the labels. Run each selector with 200 picks and 30 or more seeds. Train the same model and compare macro F1 on a large held-out set. Report the paired difference with an interval.
- **Final model:** Report macro F1 and per-class recall on the audit, always with intervals. Some classes may have only a few audit items.

### 6. Serving, online metrics and feedback

- **Serving:** The selector is one batch job and has no online service. The classifier scores new items in a daily batch and stores its scores with a model version.
- **Online metrics:** Track the rate at which analysts correct a label, the share of low-confidence items, and the time saved per item. Any trading use needs its own out-of-sample test with costs.
- **Feedback loop:** Analysts mostly see items that the model ranks highly. Training only on their corrections would repeat the model's blind spots. Send a small random slice to analysts at all times, and store why each item was shown.
- **Safety:** Check usage rights before text leaves the firm, remove personal data, and keep restricted material away from outside labelers. The first model should support analysts and should not place orders.

## **Trade-offs:**

| Choice | Benefit | Cost | When to switch |
|---|---|---|---|
| Random 200 | It is unbiased and simple. | It repeats common items and misses rare groups. | Use it when content is unreadable or evaluation is the only goal. |
| Coverage | It needs no model or labels. | It depends on the encoder. | Drop it if the proxy test shows no gain over random. |
| Uncertainty top 200 | It targets the decision boundary. | It needs a model and picks near-copies. | Use it over several rounds, together with coverage. |
| Farthest-first | It is short and spreads widely. | It is drawn to outliers. | Use it on clean, bounded data. |
| K-means centers | It is easy to explain. | Small groups can merge into large ones. | Use it as the first version. |
| 40 audit items | They give an honest check. | They leave 160 labels for training. | Raise the audit to 100 if release risk is high, for a margin of about 10 points. |

The 40, 120 and 40 split is a judgment. The proxy test can compare it with 20, 140 and 40 or with 40, 160 and 0.

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| The encoder groups by writing style and ignores meaning. | Neighbors of labeled items often disagree on the label. | Try another encoder, or add keyword features. |
| The tail fills with junk. | Many tail items are marked invalid. | Tighten the filter and shrink the tail. |
| One news story appears many times. | Several picks share a story and a day. | Group by story before selection. |
| A class has almost no labels. | The class count is under about 10. | Report the gap and ask for a targeted second batch. |
| Labelers disagree. | Kappa is low. | Fix the guide and relabel the disputed items. |
| The audit leaks into training. | An audit story also appears in the training set. | Drop the training copy and block the release until it is clean. |
| The pool shifts later. | New items sit farther from the 160 training items. | Label a fresh random slice and rerun the selection. |
| A retry selects a different 200. | Two selections exist for one snapshot. | Use the stored `selection_id` and seed. |

## **Follow-ups:**

1. **What is useful?** I would define it as the drop in error per label. I would then ask whether a certain mistake costs more, and weight those items if so.
2. **How do you sample?** I combine 40 random, 120 coverage and 40 tail items. Each part has a separate job.
3. **Why is random not optimal?** It ignores what the items contain. It misses a 0.1% group 82% of the time, and it can pay twice for the same story.
4. **Why does one call matter?** Adaptive active learning needs labels between rounds. With one call, variety must be built in from the start.
5. **What if the interviewer rejects features?** I ask for any rule that says whether two items are alike. If no such rule exists, I return a random 200 and explain why nothing beats it.
6. **Why not the 200 least certain items?** They tend to be near-copies from one confusing region, and some are simply ambiguous. An early model can also be sure and wrong. I would shortlist the most uncertain 1% and run coverage inside it.
7. **How do you prove the gain?** I use the paired test on a labeled proxy dataset with many seeds. The 40 audit items are too few for that proof.
8. **What if the target kind is one in 10,000?** The pool holds about 100 such items, and random finds 0.02 of them on average. I need a clue, such as keywords, a few known examples to search near, or a rule. I would spend most of the budget on those matches and keep the random audit.
9. **What about 100 million items?** The encoding takes about 14 hours on one worker at the same speed, or under one hour on 16. The core stage keeps its sample sizes. The tail scan is 100 times larger, but it splits cleanly across machines. Each machine can return its farthest items.

**Practice variant, scalar items:** Sort the numbers and cut them into 200 bins of 5,000 items. Pick one random item from each bin. This covers every percentile, so it uses the median and p99 idea properly. For a skewed value such as trade size, give the top bins extra picks.

**Practice variant, existing model:** Replace the distance score in the tail stage with the model's uncertainty. Move budget from the core to that stage, for example 40 audit, 60 core and 100 uncertain.

**Practice variant, evaluation only:** Do not use coverage picks. Split the pool by model score, sample randomly inside each group, and weight each group by its pool share. Accuracy near 90% then has a margin of at most about 4 points under proportional allocation, because 1.96 x sqrt(0.9 x 0.1 / 200) = 4.2 points.

**Practice variant, given score:** Keep a heap of the 200 best items while you scan the pool once. This costs O(n log k) time and O(k) memory, where n is 1,000,000 and k is 200. One call never repays the cost of a full sort or an index. This may be what the interviewer meant by "called once", so ask whether a score exists. The weakness is that the top 200 can be near-copies.

**Practice variant, two rounds:** Use 100 items for the audit and coverage in the first round. Train a model, then use its uncertainty plus coverage for the second 100.

## **What a strong answer shows at each level:**

The report covers one experienced-hire screen. The bars below are this bank's judgment and are not a published rubric.

- **New graduate:** They ask what an item is, offer random sampling first, and explain how it wastes labels. They reach clustering with one pick per group.
- **Experienced engineer:** They define "useful" without help and explain why one call favors variety. They separate training items from audit items, show the arithmetic, and can write the greedy selection.
- **Senior engineer:** They say when random is the best choice. They handle rare groups and outliers differently, admit how weak 40 audit items are, and plan a fair test against random.
- **Staff engineer:** They question the budget and link label value to a business decision. They propose a cheap second round, and they cover hindsight bias, data rights and feedback loops.

**Behavior in this round:** The interviewer may give almost nothing back. State one assumption, draw the pipeline, and ask one yes-or-no question at a time. Listing many statistics without a goal is the main trap in the reported exchange.
