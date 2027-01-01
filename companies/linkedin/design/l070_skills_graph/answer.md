# l070: Skills graph extraction and ranking pipeline, design answer

The source gives more than a billion profiles, tens of millions of live job posts with a daily refresh, and precision before recall. Every other volume, throughput, price and target below is a planning assumption. Say this aloud, and name the figures that you would measure first.

**Short version:** A small tagger finds skill phrases. A linker maps each phrase to a skill ID or to NIL, which means "not in the taxonomy". An edge model combines all evidence for a member and a skill, and a ranker orders the edges. NIL phrases feed a discovery queue that people approve. Human gold labels measure every stage, and cheaper label sources train the models.

**The four layers to draw first:** The source expects these layers, and the interviewer presses on any layer that stays vague. Walk through all four before you go deep.

| Layer | What it does | Stages below | Deep dive |
|---|---|---|---|
| Mining | Parse the text and find phrases that may be skills | Extract | 2 |
| Normalization | Map each phrase to one taxonomy entry | Link | 3 |
| Scoring per profile | Turn all evidence into a confidence score and an order | Score edge, rank | 4 |
| Taxonomy maintenance | Detect, approve and roll out new skills | Discovery and relinking | 5 |

**Plan for 60 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the four layers, 12 on data and labels, 20 on the layers at 5 minutes each, and 13 on metrics, operations and follow-ups.

**Clarify:**

| Question | Default used here | Why it matters |
|---|---|---|
| What does "ranked" mean? | How central and current the skill is for the member | It decides what the labels measure |
| Who reads the graph? | Profile pages, job matching and recruiter search | A wrong public skill costs more than a missing one, and the source says so |
| Does a taxonomy exist? | Yes, with 50,000 curated skills | Otherwise the first project is to build one |
| Do we infer skills that are never named? | Yes, but only as private suggestions | An inference can be wrong or unwelcome |
| Which languages? | English first, with a multilingual model | Labels are needed for each language |
| How fresh? | 5 minutes at p95 for edits | This requires a streaming path beside the batch path |

**Framing:** The problem splits into four predictions, and each one has its own label and metric.

| Stage | Input | Output | Type of task |
|---|---|---|---|
| Extract | Tokens of a document | Spans, plus claimed, wanted or negated | Token tagging and span classification |
| Link | A span with its context | A skill ID or NIL | Retrieval, then classification |
| Score edge | All evidence for a member and a skill | Probability that the edge is correct | Binary classification with calibration |
| Rank | Edges that pass the threshold | An ordered list | Learning to rank |

One large model could do all four. I separate them because each stage can then be measured, fixed and replaced alone. The cost is that errors multiply, so I also measure the full pipeline.

**Scale:**

- **Daily documents:** 10M profile edits + 2M jobs + 3M resumes = 15M per day. That is 15M / 86,400 = 174 per second, or about 870 at a 5x peak.
- **Daily tokens:** 10M x 400 + 2M x 600 + 3M x 800 = 4.0B + 1.2B + 2.4B = 7.6B. That is about 88,000 per second on average and 440,000 at peak.
- **Tagger fleet:** Assume that a small encoder handles 50,000 tokens per second per GPU. The peak needs 440,000 / 50,000 = 8.8 GPUs, or about 15 GPUs at 60% utilization.
- **Linking load:** 15M documents x 20 phrases = 300M per day, which is about 3,500 per second and 17,400 at peak.
- **Linker fleet:** Assume that 90% of phrases have an alias with only one meaning and need no model. The other 1,740 per second get 20 candidates each, which gives about 35,000 pairs per second. At 5,000 pairs per second per GPU, that is 7 GPUs, or 12 at 60% utilization.
- **Daily refresh of jobs:** New and edited posts go through the streaming path, so their results are minutes old. If the interviewer wants every live post processed again each day, that adds 20M x 600 = 12B tokens, or about 67 GPU hours per day for the tagger. The linker adds 20M x 20 phrases x 10% x 20 candidates = 800M pairs, or about 44 GPU hours. The sum of about 111 GPU hours per day is affordable.
- **Full tagger backfill:** 1B x 400 + 20M x 600 = 412B tokens. At 50,000 per second this takes 8.24M GPU seconds, or about 2,290 GPU hours.
- **Full linker backfill:** 1.02B documents x 20 phrases x 10% x 20 candidates = 40.8B pairs. At 5,000 per second this takes about 2,270 GPU hours.
- **Backfill time:** The two add up to about 4,560 GPU hours. On 200 GPUs that is about 23 hours.
- **Edge storage:** 1B members x 15 skills = 15B edges. At 16 bytes each, that is 240 GB, or 720 GB with 3 replicas.
- **Evidence storage:** 1B members x 20 phrases x 40 bytes = 800 GB before replication.
- **Vector index:** 50,000 skills x 10 aliases = 500,000 vectors. At 256 floats of 4 bytes, that is 512 MB.
- **Reads:** 100,000 per second x 1 KB = 100 MB/s, which an ordinary key-value store can handle.

The serving side is modest. The hard parts are the labels, the backfills and the changes to the taxonomy. The vector index fits in the memory of each linker process, so a separate vector database is not needed.

**API:**

```text
GET /v1/members/{member_id}/skills?limit=10&view=owner
200 OK
{
  "member_id": 42,
  "graph_version": "g-118",
  "skills": [
    {"skill_id": "S101", "name": "Python (Programming Language)",
     "rank": 1, "confidence": 0.98, "status": "CONFIRMED"}
  ]
}

GET /v1/jobs/{job_id}/skills
  returns skill_id, required or preferred, confidence

GET /v1/members/{member_id}/skill-suggestions      (visible to the member only)
  returns skill_id, confidence, the text that supports it

POST /v1/members/{member_id}/skill-feedback
{"skill_id": "S205", "action": "ACCEPT" | "REJECT" | "PIN" | "REMOVE",
 "suggestion_id": "sg-9", "idempotency_key": "k-1"}

POST /internal/taxonomy/changes
{"type": "ADD" | "MERGE" | "SPLIT" | "ALIAS" | "RETIRE", "payload": {...},
 "approved_by": "reviewer id"}
```

The `view` parameter is `owner`, `internal` or `public`, and it never widens access. The service checks the caller first. The owner and internal views include `confidence`. The public view returns confirmed skills in rank order and leaves `confidence` out.

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| skill | skill_id | name, definition, type, status, redirect_to, taxonomy_version |
| alias | normalized text, language, skill_id | source, prior probability, ambiguous flag |
| skill_relation | skill_id, type, other skill_id | parent, related or used with, weight |
| mention | document id, document version, span | phrase, skill_id or NIL, status, confidence, pipeline_version |
| member_skill | member_id, skill_id | probability, rank score, state, evidence count, last used date |
| job_skill | job_id, skill_id | required or preferred, confidence |
| label | label_id | item, answer, source, rater, guideline version, date |
| feedback | event id | member, skill, action, model version, position shown |

- **Stable IDs:** A skill ID never changes its meaning and is never reused. Names can change.
- **Reverse index:** The `mention` table can also be read by skill ID and by normalized phrase. A taxonomy change can then find the affected documents without a full scan.
- **Member choice wins:** A rejection or removal is stored as a fact. No later model run may bring the skill back.

**Architecture:**

```text
 profile edits   resumes (with consent)   job posts
        \               |                  /
         +------- change event log -------+
                        |
             parse, clean, detect language
                        |
             tagger: spans and claim status
                        |
             linker: alias table -> retrieval -> scorer
                  |                       |
               skill ID                  NIL
                  |                       |
             mention store         discovery: count, cluster
                  |                       |
             edge scorer           human taxonomy review
                  |                       |
               ranker              new taxonomy version
                  |                       |
      member_skill, job_skill       relink affected
        key-value stores            mentions only
                  |
    profile page, job matching, recruiter search
                  |
    accept, reject, pin, remove -> labels -> training -> release gate
```

- **Streaming path:** An edit triggers all stages for that document and then recomputes the edges for that member.
- **Batch path:** The same model code runs over all documents after a major release. Sharing the code prevents differences between the two paths.
- **Safe repeats:** The write key is (document id, document version, pipeline version). A repeated event changes nothing, and an older document version never overwrites a newer one.
- **Release bundle:** The tagger, taxonomy, alias table, vector index, thresholds and ranker ship together under one version. A new encoder with an old vector index would return wrong neighbors without raising an error.
- **Serving:** Reads fetch stored results, and no model runs at read time. A model outage makes the data older but does not break the profile page.

**Deep dives:**

**1. Data collection and labels:**

I give this part a full share of the time, because the source grades it as much as the modeling. The interviewer expects an open comparison of three label sources.

| Question | Weak labels from co-occurrence | Seeds from annotators | Language model labels above a threshold |
|---|---|---|---|
| How are they made? | A phrase that often appears near known skills or role keywords is marked as a likely skill | Trained people label a small, chosen set and write the guideline | A model labels a phrase in its context and gives a confidence |
| Cost per label | Almost zero | Highest | Low |
| Typical error | Related words that are not skills, such as "agile team" | Few errors, but slow and limited in coverage | Consistent mistakes that look convincing |
| Best use | Volume for pretraining the tagger and the edge model | Evaluation, calibration and hard cases | Main training set after an audit |

My plan uses all three in order. Annotators build the seed and gold sets first. Weak labels then give volume, and the language model labels the phrases that weak rules cannot decide. Every source is measured on the same gold set.

- **Annotator throughput:** At 30 seconds per judgment, one person makes 120 judgments per hour, or 720 in six productive hours. Ten annotators make 7,200 per day, which is 3,600 items with two raters each.
- **Language model calibration:** The confidence that a model states is not a probability. I run the model on gold items, compare its confidence with the share of correct answers, and fit a calibration curve. I then keep only labels above the lowest threshold that reaches 95% precision on held-out gold items. I check this again for each language and after each change of model or prompt.

All the sources that I would use are these:

| Source | Strength | Weakness | Use |
|---|---|---|---|
| Expert gold labels | Highest quality | Slow and costly | Evaluation first, then calibration |
| Skills that members listed | Very large | Many are missing, old or inflated | Weak positives for edges |
| Alias matches and co-occurrence in text | Free | Wrong for ambiguous words and for related words that are not skills | Weak labels for the tagger |
| Large language model labels | Cheap and handles context | Makes consistent mistakes | Training, after an audit against gold |
| Endorsements from other members | Comes from outside the member | People endorse friends and popular skills | A feature for the edge model and a weak positive |
| Accept, reject and pin actions | Reflects the member's view | Only covers what we showed | Edge and rank training, with bias correction |
| Skills confirmed by a job poster | Clear intent | Posters copy old templates | Training for job skills |

- **Guideline first:** Write rules with examples before any labeling. The rules must settle hard cases, such as whether "machine learning engineer" names a skill or a title. They must also separate "used", "wants to learn" and "has not used".
- **Two raters:** Two people label each gold item, and an expert settles conflicts. Report Cohen's kappa, which measures agreement beyond chance. Low agreement usually means that the guideline is unclear, so fix the guideline before adding labels.
- **Gold set size:** To measure 95% precision within 1 point at 95% confidence, use n = 1.96² x 0.95 x 0.05 / 0.01² = about 1,825 judgments. Ten slices need about 18,250. At 30 seconds per judgment and two raters, that is about 304 hours of work, or about 5 days for ten annotators.
- **Independence:** That formula assumes independent items, so I sample one phrase per document. Many phrases from one resume would make the error bar look too small.
- **Recall needs a different set:** Checking the model's output can only measure precision. For recall, raters mark every skill in a random set of whole documents without seeing the model's output.
- **Missing is not negative:** A member who does not list SQL may still know SQL. I therefore treat unlisted skills as unlabeled. Reliable negatives come from rejections and from human review.
- **Active learning loop:** Each week, collect the candidates whose confidence is near the threshold or on which two models disagree. Remove near-duplicates, and send about 10,000 items to annotators, which is about 3 days of work for ten people with two raters. Add the answers to the training set, retrain, and release only if the gold metrics do not fall. Keep a separate random sample for metrics, because the chosen hard cases do not represent real traffic.
- **Splits:** Split by member and by employer, so that copied job text does not appear on both sides. Test on a later time period than training. Hold out some skills completely to test how the linker handles unseen entries.
- **Leakage:** When the listed skills are the label, remove that list from the input. Otherwise the model learns to copy it.

**2. Extraction model:**

- **Baseline:** Match the alias table against the text with an Aho-Corasick automaton, which finds all dictionary phrases in one pass. It is fast and easy to explain. It misses new phrases, and it wrongly tags words such as "go" and "excel" in ordinary sentences.
- **Model:** Use a small multilingual transformer encoder that tags the start, inside and outside of each span. A second head predicts claimed, wanted or negated for profiles, and required or preferred for jobs.
- **Features:** The model sees the text, the section name and the document type. Dictionary matches enter as an extra input feature, which helps with rare product names.
- **Language model help:** Offline, a large language model proposes extra candidates, such as new spellings, short forms and skills that a sentence implies. They enter the alias table or the training set only after the checks in deep dive 1. The model does not run for each document in production.
- **Training:** Pretrain on weak labels, then finish on human and audited labels. Drop the dictionary feature at random during training, or the model will learn only the dictionary.
- **Implied skills:** "Led a team of 4" names no skill. The edge model handles this case by using titles and nearby skills, and the result stays a suggestion.

**3. Linking to the taxonomy:**

1. **Direct match:** Fold case, spacing and punctuation first, so that "Pytorch", "PyTorch" and "pytorch" become one key. If the normalized phrase has one meaning in that language, return its skill ID. This handles "k8s" cheaply.
2. **Candidates:** Otherwise collect about 20 candidates from the alias table, from character n-grams and from vector search. Character n-grams catch typing errors, and vectors catch different words with the same meaning.
3. **Scoring:** A cross-encoder reads the phrase, its context and the definition of one candidate together. It returns a score for each candidate and for NIL.
4. **Decision:** Take the best candidate only if it passes a calibrated threshold. Otherwise return NIL.

- **Loss:** Use softmax cross-entropy over the candidates plus NIL. Pick hard negatives that look alike, such as Java and JavaScript.
- **Caching:** Cache a result by phrase only when the phrase has one meaning. "Spark" needs its context, so the cache key for it must include the context.
- **Granularity:** If the text supports only a parent skill, link to the parent. Do not guess the child.
- **Error budget:** With 90% span recall, 98% candidate recall and 95% linking accuracy, end-to-end recall is about 0.90 x 0.98 x 0.95 = 84%. A better cross-encoder cannot recover a skill that candidate retrieval missed.

**4. Edge confidence and ranking:**

- **Feature vector:** One row describes one member and one skill. The source names four signals, which are mention frequency, recency, endorsements and co-occurrence with role keywords. I expand them to about 220 numbers.

| Group | Examples | Count |
|---|---|---|
| Mention frequency | For 8 sections: count, count in the current job, distinct documents, best, mean and lowest linker confidence | 8 x 6 = 48 |
| Recency | For 8 sections: counts that fade with 4 half-lives, plus months since last use and years of use | 8 x 4 + 2 = 34 |
| Endorsements | Log count, recent count, count from people who hold the skill, count from colleagues, share of the member's total | 12 |
| Role co-occurrence | Association of the skill with title, title family, industry, employer and seniority in 3 time windows, plus 50 groups of role keywords | 5 x 3 + 50 = 65 |
| Fit with other skills | Similarity to the member's other skills and to skills of people with the same title | 20 |
| Source and claim status | Resume or profile, claimed or wanted, member action, assessment | 20 |
| Skill level facts | Popularity, ambiguity, age in the taxonomy | 20 |

  The total is 48 + 34 + 12 + 65 + 20 + 20 + 20 = 219.

- **Edge model:** Use gradient-boosted trees on these features, with isotonic calibration. Trees handle mixed scales and missing values, train quickly and show which features matter. Do not multiply evidence as if it were independent, because a resume and a profile often hold the same copied sentence.
- **Weak signals:** Cap the effect of raw counts and endorsements. Friends endorse each other, and popular skills collect endorsements without evidence.
- **Threshold:** Choose it on gold data for each language and use. Public display needs high precision, because the source puts precision before recall. When the score is between the two thresholds, show nothing in public and ask the member privately. Candidate retrieval for search can accept a lower threshold.
- **Ranking baseline:** Sort by a hand-set score made of edge probability, use in the current job, recency and how specific the skill is.
- **Ranking model:** Use LambdaMART, which trains trees on pairs and weights each pair by its effect on NDCG. NDCG rewards placing the most relevant items first.
- **Ranking labels:** Raters grade how central a skill is to a profile from 0 to 3. Pinned skills add preference pairs. Clicks need care, because people click what appears at the top.
- **Position bias:** Shuffle the suggestions for a small share of traffic to estimate how much position alone changes clicks. Then weight each click by the inverse of that effect.
- **Context:** The stored order is general. A job matcher takes the edges and applies its own ranking, so one list does not have to serve every purpose.

**5. New skills and a changing taxonomy:**

1. **Collect:** Normalize the NIL phrases and count distinct members and employers for each one. Count people, because one person can repeat a phrase many times.
2. **Filter:** Require, for example, 50 members and 10 employers. This limits spam, and it keeps rare personal text away from reviewers.
3. **Cluster:** Group similar phrases by embedding, so that spellings of one new tool arrive together.
4. **Detect:** Flag a cluster when two things are true at once. Its embedding is far from every taxonomy entry, and its use is rising.
   - Novelty is 1 minus the highest cosine similarity to any skill, where each skill is represented by its name, its aliases and its definition. I choose the threshold on past examples, by replaying the weeks before terms such as RAG, MoE and Vector DB became common.
   - Growth compares this week's count of distinct people with a baseline from earlier weeks.
   - A cluster that is close to an entry and rising is usually a new alias, so it goes to the alias queue.
   - An embedding of a short new term alone is weak, because the encoder may never have seen it. I therefore average the embeddings of the sentences around it. Novelty alone also flags typing errors and internal project names, and the growth and spread rules remove most of them.
5. **Draft:** A language model suggests one of three results: a new alias, a new skill with a parent and a definition, or noise.
6. **Approve:** A person decides. At 200 items per day and 3 minutes each, this takes 10 hours, or about 2 reviewers.
7. **Relink:** Find the documents through the reverse index and process only those.

- **Add an alias:** This changes the linker data and relinks the matching NIL phrases.
- **Merge:** The old skill gets a redirect to the new one, and reads work at once. A background job combines duplicate edges on a profile.
- **Split:** A redirect cannot decide which new skill applies, so every affected mention must be scored again. For 100M mentions x 20 candidates, that is 2B pairs, or about 111 GPU hours.
- **Undo:** Each change is a versioned event with a reviewer, so a bad merge can be reversed from the stored mentions.

**6. Relations between skills:**

Parent links come from curation. Related links come from co-occurrence, scored with normalized pointwise mutual information and a minimum count. This score compares how often two skills appear together with what chance predicts. It prevents common skills such as Microsoft Office from linking to everything.

**Offline metrics:**

| Stage | Metrics |
|---|---|
| Extraction | Span precision, recall and F1, plus accuracy of the claim status |
| Linking | Candidate recall at 20, accuracy, and precision and recall for NIL |
| Edge | Precision and recall at the threshold, calibration error |
| Ranking | NDCG at 10, and share of profiles whose top 3 are judged correct |
| Discovery | Share of proposals approved, and days from first use to approval |
| Full pipeline | Edge precision and recall on whole documents |

Report each metric by language, region, job family, document type and skill popularity. An average hides failures on rare skills, so also give each skill equal weight in a macro average.

**Online metrics:**

- **Direct:** Measure the accept rate, the reject rate and the later removal rate for suggestions.
- **Downstream:** Measure qualified applications from job matching and successful recruiter searches.
- **Guardrails:** Watch complaints, removals, read latency and differences between groups.
- **Experiment design:** A new graph changes which members appear in recruiter search, so members in the two test arms affect each other. Randomize the profile page by member. For search, randomize by recruiter and keep both graph versions available.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Separate stages | Clear metrics and separate fixes | Errors multiply | A joint model wins clearly on full-pipeline gold data |
| Small encoder in production | Low cost and stable output | Needs training labels | Volume is low or a language has no labels |
| People approve new skills | Protects a shared vocabulary | Slower | Low-risk aliases can be approved automatically |
| Precomputed results | Fast, reliable reads | Backfills and stale data | Ranking depends strongly on the query |
| Precision before recall for public skills | Protects trust | Fewer skills shown | Private suggestions can use a lower threshold |
| Fixed taxonomy with NIL | Shared meaning for every product | Lags behind new terms | Search can also use raw phrase embeddings |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Parser breaks on a new resume format | Spans per document fall for one file type | Stop publishing for that type and keep the old edges |
| Ambiguous alias becomes direct | One skill grows suddenly | Block that alias, then relink its mentions |
| Encoder and index versions differ | Candidate recall falls on fixed test phrases | Refuse to start unless the bundle versions match |
| NIL rate rises | NIL share by language and job family | Check for a new trend, a new language or a model fault |
| Streaming lag | Age of the oldest unprocessed event | Add workers and pause the backfill |
| Bad batch release | Large change in edges for a fixed member sample | Switch the version pointer back |
| Rejected skill returns | Audit of edges against stored rejections | Block the release, because this breaks a promise to the member |

**Release steps:** Pass the gold set, then run in shadow mode. Compare edge changes and have people review a sample of them. Next, release to 1% of members and widen step by step. During a backfill, live edits write to both the old and the new graph version, so the switch loses no edits.

**Feedback loops:** The system suggests a skill, the member accepts it, and the next model trains on that acceptance. Popular skills then grow only because they were shown. I store whether each label followed a suggestion, give those labels less weight, and keep a small random exploration slice. Gold labels come from random sampling, so they stay outside the loop.

**Safety, privacy and fairness:**

- **Consent:** Use a resume only for the purposes that the member accepted. Deleting a resume also removes its mentions, and the affected edges are recomputed.
- **Sensitive traits:** Some phrases hint at health, religion, politics or union work. A reviewed block list keeps these out of inference and discovery.
- **Fairness:** Do not use name, age, gender or photo as features. Check quality by region and language, and by group where the law and consent allow it. Inference from titles can repeat old hiring patterns, so audit it separately.
- **Member control:** Show the text that supports a suggestion. Let the member reject it permanently.
- **Hostile text:** A resume may contain instructions aimed at a language model. Treat documents as data, give the labeling model no tools, and accept only output that matches the schema.

**Follow-ups:**

1. **Which labels do you use?** I use all three sources for different jobs. Annotators give the gold and seed sets, weak labels from co-occurrence give volume, and language model labels fill the middle after a calibration check on gold. Ten annotators finish about 3,600 double-rated items per day.
2. **How do you build the features and the score?** One row per member and skill holds about 220 features from mention frequency, recency, endorsements, role co-occurrence and the smaller groups in deep dive 4. Gradient-boosted trees give the score, and isotonic calibration turns it into a probability that can be compared with a threshold.
3. **How do you find a new skill?** Use the discovery steps in deep dive 5. The key points are an embedding that is far from every entry, rising use, distinct employers, human approval and targeted relinking.
4. **How do you use human time on unsure cases?** I run the weekly active learning loop from deep dive 1. It takes candidates near the threshold, sends them to two raters, retrains, and releases only if the gold metrics hold.
5. **What happens on a merge or a split?** A merge uses a redirect and is quick. A split needs new scoring for each affected mention, because the old ID does not hold enough information.
6. **How do you label with missing skills?** Treat the data as positive and unlabeled. Take negatives from rejections and human review, and measure recall on fully labeled documents.
7. **How do you add a language with few labels?** Start with the multilingual encoder and translated aliases. Add language model labels, then have native speakers audit them. Launch private suggestions first, and publish only after that language passes its own gate.
8. **Would you use a large language model for everything?** I would use it as a teacher and as a drafting tool. Suppose input costs $0.10 and output costs $0.40 per million tokens. One backfill reads 412B tokens, which costs $41,200. It writes about 300 tokens for each of 1.02B documents, or 306B tokens, which costs $122,400. The total is about $164,000, and it repeats after each major change. The price is possible, so I would first compare quality, output stability and speed. A distilled small model also gives a calibrated score more easily.
9. **How do you handle keyword stuffing?** Give little weight to a bare list of skills with no support in the work history. Limit how much repetition can add. Flag profiles whose skills rarely occur together, and send them for review without automatic punishment.
10. **How do you classify a candidate into a category and attributes?** Reuse the graph. Retrieve the closest categories from the ranked skills and titles, then score each one with the same candidate-plus-NIL method. Fill the attributes from stored evidence, and return "unknown" when the evidence is weak.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate covers all four stages, gives a dictionary baseline and names sensible metrics. The candidate knows that aliases can be ambiguous.
- **Senior:** The candidate also designs the label sources, handles missing labels, includes NIL and calibrates thresholds. The scale arithmetic leads to a choice, such as avoiding a separate vector database. The design covers safe repeats, backfills and rollback.
- **Staff (the level in both reports):** The candidate treats the taxonomy as a shared contract between many teams. The answer covers versioning, merges and splits, feedback loops, experiment interference and ownership of the review process. Candidate reports say that a design kept inside one service caps a candidate at Senior, so describe the consumers and the migration plan.
