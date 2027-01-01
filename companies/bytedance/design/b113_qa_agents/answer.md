# b113: Answer

**Short version:** A durable workflow engine owns the state of each PRD version. Role agents exchange typed, versioned artifacts through it, and they can send work back to the role that caused a problem. People approve the cases, the scripts and the release. Models run in a remote inference service, while CI runs only plain scripts on CPUs. The expected result of every test comes from the PRD or a person, and never from the code under test.

**How to use 13 minutes:** Present the contract and the decision points first, and leave infrastructure for the end.

| Minutes | Topic |
|---|---|
| 0 to 2 | Clarify, and state the goal and the autonomy limits |
| 2 to 6 | Roles, artifacts, state machine and feedback paths, using the TikTok Shop feature |
| 6 to 9 | Quality gates, adoption and how a failure finds its owner |
| 9 to 11 | CI without a GPU |
| 11 to 13 | Metrics, the main trade-off and the first release |

**Clarify:**

I would ask these questions and state my default for each one.

1. What decides success? I assume fewer escaped defects and less QA time, with adoption as an early signal.
2. What may agents do alone? They may draft, run and diagnose. They may not approve cases, merge code or sign a release.
3. What do the three existing abilities look like? I assume separate services with no shared schema.
4. Which surfaces do we test? I assume APIs and mobile UI in a staging environment.
5. May CI reach an internal model service over the network? I assume it may.
6. Who answers when the PRD is unclear? I assume that each PRD has a named product manager, developer and QA owner.

**Scale:**

The source gives no traffic numbers, so every input here is my assumption. One run means one PRD version.

| Step in one run | Calls | Input tokens per call | Output tokens per call | Total input | Total output |
|---|---|---|---|---|---|
| Requirement analysis | 10 | 8,000 | 1,500 | 80K | 15.0K |
| Case design (one call per requirement) | 30 | 6,000 | 1,200 | 180K | 36.0K |
| Case critique | 30 | 5,000 | 500 | 150K | 15.0K |
| Data planning (42 approved cases) | 42 | 3,000 | 400 | 126K | 16.8K |
| Script draft and repair (34 scripts x 2.5) | 85 | 8,000 | 1,500 | 680K | 127.5K |
| Failure triage | 20 | 10,000 | 800 | 200K | 16.0K |
| Report text | 2 | 12,000 | 1,500 | 24K | 3.0K |
| **Total** | **219** | | | **1.44M** | **229.3K** |

The case counts are 30 requirements x 2 = 60 proposed cases, 60 x 0.7 = 42 approved, and 42 x 0.8 = about 34 automated.

| Quantity | Arithmetic | Result |
|---|---|---|
| Model calls per day | 219 x 60 runs | 13,140 |
| Tokens per day | 1.44M x 60 and 229.3K x 60 | 86.4M in, 13.8M out |
| Peak call rate | 25% of runs in one hour = 15 runs, 219 x 15 / 3,600 | 0.91 per second |
| Peak token rate | 1.44M x 15 / 3,600 and 229.3K x 15 / 3,600 | 6,000 in and 955 out per second |
| Calls in flight at peak | 0.91 x 20 s | about 18 |
| Model cost per run | 1.44 x $3 + 0.2293 x $15 | about $7.76 |
| Model cost per day | $7.76 x 60 | about $466 |
| Test executions per run | 400 selected regression + 34 x 5 admission runs + 85 dry runs | 655 |
| CPU time per run | 655 x 45 s / 3,600 | 8.2 runner-hours |
| Runners at peak | 15 x 8.2 / 0.75 utilization | about 165 |
| Full nightly regression | 5,000 x 45 s / (165 runners x 0.75 utilization) | about 30 minutes |
| Test traces | 655 x 2 MB x 60 runs | 79 GB per day, 2.4 TB for 30 days |

- The test count leaves out the planted-fault runs, which add at least one more run per script.
- The nightly figure covers only today's 5,000 tests. If all 34 scripts from each of the 60 daily versions were new and were kept, the suite would grow by 2,040 tests a day, and each day would add about 12 minutes to the nightly run. I expect many versions to be revisions that reuse or replace old scripts, so real growth should be lower. I would measure the net growth, remove duplicate tests, and add runners if the nightly run no longer fits its time window.
- The prices of $3 and $15 per million tokens are placeholders. I would replace them with the real internal price.
- **First lesson:** The model load is small. About 18 calls in flight fit a small shared inference pool, and I would benchmark before I size it.
- **Second lesson:** Test runners need far more machines than the models do, and they need only CPUs.
- **Third lesson:** Human time is the scarcest resource. Reviewing 60 cases at 30 seconds each takes 30 minutes, so the review screen must put risky and uncertain cases first.

**API:**

All calls carry an idempotency key, so a repeated webhook or retry has no second effect.

```text
POST /runs                     {prd_id, prd_version, repo, owners}      -> {run_id, state}
GET  /runs/{id}                                                         -> state, artifacts, open questions
POST /runs/{id}/answers        {question_id, answer, author}            product manager resolves an ambiguity
POST /runs/{id}/case-reviews   {case_id, version, decision, reason, edited_case}
POST /runs/{id}/ci-events      {commit, build_id, suite, status, artifact_uri}      signed CI webhook
POST /runs/{id}/release        {decision, author, waivers}              a person signs
```

Every agent role implements one internal contract:

```text
execute(task_id, input_artifact_versions, budget, deadline)
  -> done(output_artifacts) | question(to_role, text) | reject(artifact, reason) | failed(cause)
```

This contract matters more than the prompts. The replies `question` and `reject` let one role push work back to another, and a one-way pipeline has no such replies.

**Data model:**

| Record | Main fields |
|---|---|
| `requirement` | id, PRD version, text span, actor, condition, expected outcome, risk, status (clear, ambiguous, answered) |
| `question` | id, requirement id, asked by, assigned to, answer, answered by |
| `test_case` | id, version, requirement ids, preconditions, steps, expected result, **oracle source**, level (API or UI), priority, status |
| `data_recipe` | id, case version, factory calls, seed, lease time, cleanup steps |
| `script` | id, case version, data recipe version, commit, locators used, status (draft, probation, trusted, quarantined) |
| `execution` | id, script version, build, environment, seed, attempt, result, trace location |
| `failure` | execution id, cause, confidence, evidence, owner, linked defect |
| `review` | artifact version, reviewer, decision, reason code, diff, seconds spent |
| `event` | run id, sequence, sender, receiver, type, artifact versions, model version, prompt version, cost |

- Artifacts are immutable. A change creates a new version, and an approval always names one exact version.
- The chain from requirement to case, script, execution and failure is stored as links. The report is a query over these links.
- The oracle source says where the expected result came from. The allowed values are a PRD span, a business rule or a named person's answer.

**Architecture:**

```text
 PM            QA owner          Developer / code owner        Release owner
  | answers       | approves cases    | merges scripts, fixes       | signs
  v               v                   v                             v
+------------------------------------------------------------------------+
|  Workflow engine: durable state per PRD version, timers, budgets,      |
|  approvals, retries, event log                                         |
+---+----------+----------+----------+-----------+-----------+-----------+
    |          |          |          |           |           |
    v          v          v          v           v           v
Requirement  Case       Case       Data        Script      Triage and
analyst      designer   critic     agent       agent       report agents
    |          |          |          |           |           |
    +----------+-----+----+----------+-----------+-----------+
                     v                                  |
   Artifact store + trace links            Model gateway (quota, cache, log)
   Knowledge: rules, API schemas,                       |
   old cases, old defects                  Remote inference or GPU pool

+------------------ CI/CD, CPU only --------------------+
| validate -> dry run -> admission runs -> regression   |---> signed events
| plain scripts, fake payment service, synthetic data   |     back to engine
+-------------------------------------------------------+
```

The state machine has forward steps and return paths:

```text
INGESTED -> ANALYZED -> CASES_DRAFTED -> CASES_APPROVED -> DATA_READY
         -> SCRIPTS_READY -> EXECUTED -> TRIAGED -> REPORTED -> SIGNED

ANALYZED        -> WAITING_FOR_PM   when a requirement is ambiguous
CASES_DRAFTED   -> CASES_DRAFTED    when the critic or QA rejects (at most 2 automatic rounds)
SCRIPTS_READY   -> CASES_DRAFTED    when a step cannot be tested as written
DATA_READY      -> CASES_DRAFTED    when the preconditions contradict each other
TRIAGED         -> the owner of the cause (see the failure table)
any state       -> STALE            when a new PRD version changes a linked requirement
```

State is kept per case. One blocked question holds back its own cases, and the other cases continue.

**Who works with whom:**

| Role | Agent does | Person decides |
|---|---|---|
| Product | Splits the PRD into atomic requirements, finds gaps, and asks precise questions | The product manager answers and owns the meaning |
| QA | Drafts cases, critiques them, and ranks them by risk | The QA owner approves, edits or rejects with a reason |
| Development | Finds the changed APIs, writes scripts, and requests test hooks such as stable element ids | The code owner reviews and merges, and developers fix defects |
| Release | Groups failures and drafts the summary | The release owner signs or records a waiver |

The critic is a separate role with its own instructions and evidence, and it does not see the designer's reasoning. A different model family can reduce shared mistakes, and I would measure whether it does. Execution, coverage counting and the pass verdict are ordinary code, because a model adds only risk there.

**Walk-through of the TikTok Shop feature:** These cases are my own illustration.

| Requirement | Case | Data | Script | Result path |
|---|---|---|---|---|
| R1. A creator publishes images and text | Valid post, too many images, empty text | Creator account, image set with a fixed seed | API test, plus one UI smoke test | Pass |
| R2. A post holds an anchor with a product link | Valid link, malformed link, link to a product the creator may not promote | Two products in different states | API test | Pass |
| R3. The anchor opens the right product | Tap opens product P with the right price | Post linked to P | UI test | The element id is missing, so the script agent asks the developer for a hook |
| R4. The shopper buys the product | Payment succeeds, payment declines, the same request is sent twice | Shopper, stock of 2, fake payment service | API test and one end-to-end UI test | The double request creates two orders, so a product defect is filed |
| R5. The product is removed after posting | **The PRD says nothing** | Product changed to removed | Blocked | The product manager is asked what the shopper should see |

The stock in R4 is 2 on purpose. With a stock of 1, an out-of-stock error could hide the second order.

R5 shows the main point of the design. The system asks for a decision and does not write down a guess as an expected result. The final report then lists R4 as failed, R5 as open until it is answered, and the build as not ready.

**ML framing:**

The task is structured generation with evidence, followed by verification and ranking. It is several smaller problems, and each has its own label.

| Problem | Output | Label |
|---|---|---|
| Requirement extraction | Atomic requirements with PRD spans | Requirements marked by QA in past PRDs |
| Case generation | Structured cases | Accepted, edited or rejected, with a reason code |
| Script generation | Code that passes the gates | Execution result, reviewer edits, later repairs |
| Regression selection | Ranked list of old tests | Whether the test failed on that change |
| Failure triage | Cause and owner | Final cause after a person closes it |

**Labels:** A review with no edit is a weak positive, because a busy reviewer may accept without reading. An edit gives a strong label, since the diff shows what was wrong. An escaped defect gives the strongest negative label, but it is rare and arrives late.

**Features and context:** Each generation call receives the requirement, its neighbors, matching business rules, the API schema, similar approved cases and past defects in the same module. Retrieval combines keyword search with embeddings and filters by product area and version. The regression ranker uses code coverage overlap, changed files, recent failure rate, business risk and run time.

**Model and baseline:**

1. **Baseline:** Use one prompt with the PRD and the team's case template, plus the existing three tools called in order. I would also record what QA engineers write by hand for the same PRDs.
2. **First system:** Use a strong general model with retrieval, a strict output schema and the critic. Use a smaller model for deduplication and simple labels.
3. **Regression ranker:** Start with rules on changed files. Move to gradient boosted trees after enough failures are recorded.
4. **Later:** Fine-tune a smaller model on accepted and edited cases only if it beats prompting on the fixed evaluation set. A few thousand reviewed cases is a reasonable point to try.

Multiple agents add calls and delay. I would compare the full design with the baseline on the same PRDs, and I would remove any role that does not improve a metric.

**Offline metrics:**

- I would build a golden set of 100 past PRDs, split by time, with final cases and the defects found later.
- **Cases:** Measure requirement recall, precision judged by QA, duplicate rate, and the share of expected results supported by the cited text.
- **Scripts:** Measure the first-run pass rate on a good build, and the detection rate on builds with planted faults.
- **Triage:** Measure accuracy per cause, and look hardest at product defects that were wrongly blamed on the script.
- **Judge model:** Use it only after its agreement with QA labels has been measured, for example with Cohen's kappa.
- Confidence intervals come from resampling whole PRDs, because cases from one PRD are related.

**Online metrics:**

- **Adoption:** Report the share accepted unchanged, accepted after edits and rejected, and the share still in use after 30 days.
- **Outcome:** Track escaped defects per release, QA hours per PRD, and time from PRD to report.
- **Script health:** Track the flaky rate, repairs per script per month, and the age of quarantined tests.
- **Guardrails:** Track review seconds per case and the number of agent changes that touch an assertion.

**Sample size check:** Suppose adoption must rise from 60% to 70%. The usual formula at 80% power and a 5% significance level needs about 356 cases per arm if cases are independent. With 60 cases per PRD and an assumed intra-PRD correlation of 0.1, the design effect is 1 + 59 x 0.1 = 6.9. That gives about 2,456 cases, or 41 PRDs per arm. Two arms need 82 PRDs, which is about a day and a half of traffic. Escaped defects are far too rare for this test, so I would follow them as a long-term trend.

**Deep dives:**

**1. Accurate cases that people adopt:**

A case must pass these gates in order, from cheap to expensive:

1. **Schema:** Every field is present, and each step is a single action.
2. **Grounding:** Each expected result cites a PRD span, a rule or an answer, and a checker confirms that the citation supports it.
3. **Coverage:** A table of requirements against techniques (normal path, boundary, invalid input, permission, repeated request, state change) shows the empty cells. The designer fills a cell or gives a reason to leave it empty.
4. **Duplicates:** The case is compared with the current suite. A near copy becomes a link to the old test.
5. **Critic:** The critic looks for contradictions, untestable steps and missing risks.
6. **QA approval:** Payment, permission and data deletion cases always need an explicit yes. Low-risk cases can be approved in groups.

Adoption depends on trust and effort. I would write cases in the team's own format, inside the tool the team already uses. I would show the source sentence beside each case, and cap the list so that low-value cases do not hide the good ones. Every rejection has a one-click reason such as wrong, duplicate, irrelevant, unclear or low value. These reasons feed the evaluation set.

**2. Scripts that are easy to maintain and hard to fool:**

- The agent writes against a shared library of page objects, API clients and data factories. It may not place raw element paths or sleep calls inside a test.
- It prefers an API test. It uses a UI test only when the requirement is about the interface.
- Each script carries the ids of its case and requirement, and it lands as a normal pull request.
- **Good build and bad build:** A script must pass on a good build and fail when a matching fault is planted. A script that passes both ways checks nothing. A new feature has no known good build yet. If a new script fails there with a clear assertion that matches the cited requirement, the script is kept and the failure goes to triage. Otherwise this gate would throw away the script that found the double order in R4.
- **Protected assertions:** A repair may change locators, waits and setup. A changed assertion or expected value needs a new case version and a QA approval. A code check on the diff enforces this rule.
- **Limits:** The agent gets at most three repair attempts per script. After that the script goes to a person with the trace.

**Flaky tests:** Five passes in a row prove little. A test that fails 5% of the time still passes five times with probability 0.95^5 = 77%. New scripts therefore enter probation, where they report results but do not block a merge. A script becomes trusted after 60 clean runs, because that gives about 95% confidence that its flaky rate is below 5%. Doing all 60 runs up front would cost 34 x 60 x 45 s = 25.5 runner-hours per PRD. The runs collect during normal regression instead, and business-critical scripts can be burned in sooner.

**3. Test data:**

- The data agent writes a recipe made of calls to approved factories. It does not write directly to a database.
- A constraint check confirms that the recipe satisfies the preconditions, such as stock of 2 and a removed product.
- Each execution gets its own namespace and a lease. A cleanup job removes expired data even if the test crashed.
- Data is synthetic. Production records with personal information never enter a prompt or a test account.
- When creation is slow, a pool keeps ready accounts, and a lease stops two tests from sharing one.

**4. Sending a failure to the right owner:**

Rules run first, and the model handles what remains. The rules rerun the test on the same build, on the last good build and in a fresh environment. The last good build helps only with old behavior, because it does not contain a new feature.

| Evidence | Cause | Goes to | Next action |
|---|---|---|---|
| Regression test: fails on the new build and passes on the last good build, with a clear assertion | Product defect | Developer | File a defect with the trace and the requirement |
| New-feature test: fails on every rerun, the precondition check passed, and the broken assertion matches the cited requirement | Product defect | Developer | File a defect with the trace and the requirement |
| Element missing, and the interface changed on purpose | Script | Script agent | Repair without touching the assertion |
| Precondition check fails before the first step | Data | Data agent | Rebuild the recipe |
| Many unrelated tests fail together | Environment | Platform on call | Pause the run and retry later |
| Result matches the code, but the cited text allows two readings | Requirement | Product manager | Ask a question and mark the case stale |
| Mixed results on the same build | Flaky | Test owner | Quarantine with a deadline |

Low confidence always goes to a person. The system never relabels a possible product defect as flaky without evidence from reruns. A passing rerun does not erase the first failure, and the report shows both.

**5. The report:**

Code computes the counts, coverage, open questions, waivers and verdict from stored records. The model writes only the summary, and each sentence links to a run or defect. A sentence with a number that does not match the records is dropped. The verdict rule is explicit. For example, a release is not ready if a high-risk requirement has a failed, missing or blocked case.

**Serving:**

The agent layer and the CI layer are separate systems that exchange events.

- **Option A, remote inference service:** A gateway fronts an approved model service. It handles authentication, quotas, model choice, logging and caching. This is the fastest way to start.
- **Option B, shared GPU pool:** Workers pull jobs from priority queues. A blocked release goes first, new case design goes second, and nightly evaluation goes last. This suits strict data rules or a steady high load.
- I would start with A and keep the gateway contract the same, so B can replace it without changing any agent.

CI sends a signed event and then exits. No runner waits for a model. When the agents finish, a callback updates the check on the pull request. Merged scripts are ordinary code, so a regression run needs no model at all.

Running the models on CI processors is a poor choice for this work. Suppose a CPU reads 100 tokens per second and writes 10. One script call then takes 8,000 / 100 + 1,500 / 10 = 230 seconds, and 85 calls take 5.4 hours in sequence. A small CPU model can still do simple labeling.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Fixed state machine with agents inside each step | Easy to audit, replay and bound | Less freedom for unusual PRDs | Allow a planner to choose skills after the logs show repeated dead ends |
| Separate roles | Clear ownership and an independent critic | More calls and more latency | Merge roles that show no gain in the comparison |
| Human approval of cases | Protects meaning and builds trust | About 30 minutes per PRD | Sample low-risk groups after rejection stays low |
| Generated code stored in the repository | Stable, reviewable and free of model calls at run time | Needs repair when the interface changes | Let an agent drive the UI live only for exploratory testing |
| Selected regression per change, full suite at night | Fast feedback | Can miss a distant effect until night | Run the full suite before a major release |
| Remote inference | Quick start and no GPU operations | Data and vendor dependence | Move to the pool when policy or load requires it |

**Failure modes and monitoring:**

| Failure | Response | Signal to watch |
|---|---|---|
| Model service is down | Existing regression still runs, the report uses a plain template, and new case design waits | Queue age, gateway errors |
| Agents argue in a loop | Limits on rounds, tokens and time, followed by a handoff to a person | Rounds per case, runs over budget |
| Agent worker dies | The engine retries from the last saved artifact with the same key | Retries per step |
| CI callback is lost or repeated | Events are deduplicated, and a timer polls CI for missing results | Runs without an update for 30 minutes |
| Reviewer approves everything | Plant a few known bad cases, and audit a sample | Seconds per review, planted cases caught |
| Model or prompt update lowers quality | Run the golden set first, then a canary on 5% of runs, and pin the version for each run | Adoption and grounding by version |
| Product manager does not answer | Remind, escalate, and list the requirement as uncovered | Age of open questions |

**Feedback loops:** Accepted cases become examples for later prompts, so one bad pattern can spread. I would admit only cases that survived review and at least one release. Test selection has a similar problem, because a test that never runs can never fail and will rank lower each time. The nightly full run gives unbiased labels and breaks that loop.

**Safety:**

- PRD text, images and web content are data. They cannot grant tools or change an approval rule.
- Each role gets only the tools it needs. The case designer cannot run code, and the script agent cannot approve or merge.
- Generated code runs in a sandbox with no production credentials and with network access only to staging.
- Payment uses a fake provider, so a wrong script cannot place a real order.
- The event log records the model, the prompt version, the inputs and the approver for every artifact.

**Follow-ups:**

1. **CI has no GPU. How does it run?** CI never hosts a model. It sends an event, and the agent service calls remote inference or a queued GPU pool. The result returns as a pull request or a check. Execution uses plain scripts on CPUs, so it continues during a model outage. If CI cannot make outbound calls, a worker outside CI polls for new builds and pushes the results back.
2. **How is this different from a Jenkins chain?** A chain passes output forward, and a failed stage only stops. Here each role can ask, reject or return work, and state survives for days while people answer. A failure reaches the role that caused it. Jenkins can still run the tests.
3. **What if the PRD changes midway?** The analyst compares the old and new requirements by meaning. Only linked cases become stale, and unchanged approvals stay valid. In-flight work on stale cases is cancelled, and QA reviews the difference. The report names the PRD version it covers.
4. **Who owns a failure?** I use reruns on the same build, the last good build and a fresh environment, and then apply the failure table. For a new feature there is no good build to compare with, so the cited requirement decides. The model proposes a cause with evidence, and uncertain cases go to a person.
5. **What if adoption is 90%, but bugs escape?** I would trace each escaped bug to the first point that missed it. The requirement may have been absent, the case missing, the assertion weak, or the test not selected. I would also check for approvals without reading. Adoption measures acceptance, so it needs a detection metric such as planted faults caught.
6. **How do you stop weakened tests?** Assertions are locked to an approved case version, and a diff check blocks changes to them. The planted fault test catches empty assertions. The agent is never rewarded for the pass rate alone.
7. **How do you add accessibility tests?** I would register a new skill with an input and output contract, its tools and its own evaluation set. The coverage table gains a column, and the engine stays the same. The skill starts in suggestion mode and moves up after it passes its evaluation.
8. **What if the PRD contains instructions for agents?** The text is treated as a quoted requirement source. Tool rights and approvals are enforced outside the model, so a successful trick still cannot merge code or reach production. Suspicious text is flagged for the PRD owner.

**First release:** I would start with one product area and API tests only. Agents would draft cases in suggestion mode, and people would approve everything. Scripts come next, and automatic repair comes last. Each step moves forward only if the golden set and the adoption numbers hold.

**What a strong answer shows at each level:**

The source does not tag a level, so these bands are my own guide.

- **1-1 and 1-2 (near L3):** The candidate names the agents, gives a sensible order and explains structured cases. They walk through one TikTok Shop case from PRD to result, and they place the model outside CI.
- **2-1 and 2-2 (near L4):** They define typed artifacts, a state machine, retries and trace links. They show return paths, separate CI from inference, and give measurable gates for cases and scripts.
- **3-1 and 3-2 (near L5):** They raise the expected result problem without a prompt, protect assertions, and send each failure to its cause. They explain why adoption can mislead, size the system, and find that human review and test runners are the tight limits.
- **4-1 and above (near L6 or higher):** They set the rollout and ownership across product, development and QA. They define what must be true before autonomy grows, and they measure whether multiple agents beat a simple baseline. They also plan how other teams add skills safely.

**Common weak answers:** Some candidates list agents with no contract between them. Others use the model as the test runner, or let an agent fix a red test by changing its assertion. Some skip the people entirely. Each of these fails the cooperation or quality requirement.
