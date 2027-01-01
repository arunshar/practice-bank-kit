# w083 answer: Evaluate a self-driving model from replay to simulation

**The short version:** I evaluate in steps that get slower and more realistic: replay of logs, cheap simulation, full simulation, test track, silent runs on real vehicles and a small supervised release. Replay finds wrong perception and wrong single decisions. Simulation finds errors that grow over time and reactions between road users. The report compares the new model with the current one per group of scenarios. The harness itself is under test the whole time, because a wrong simulator gives wrong confidence.

**A 90-second opening for a round without a whiteboard:**

> "I would organize this in three parts. First, there are two ways to test. In replay, the model sees a recording and cannot change it. In simulation, its actions change what happens next. I need both. Second, I want to catch three kinds of failure: the model sees the world wrongly, it plans badly, or it gets into trouble only through its interplay with others. Third, the test system has three problems of its own: it must be fast enough, it must match reality, and it must be reliable when the simulator has a bug. The result is a comparison with the current model for each group of scenarios, and then a release in small steps. Where would you like to go deeper?"

The source recommends this kind of opening. It also says that candidates often fail because they jump to one technique, such as adversarial agents, before they give the frame.

All numbers are practice assumptions from `question.md`. They are not Waymo figures.

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| Is it one end-to-end model or separate modules? | One model, and modules can be tested alone | It decides where I can cut the system to find a fault |
| Which decision does the evaluation support? | Whether this candidate may replace the current model | It needs a comparison and not only a score |
| Where may the vehicle drive? | One city, day and night, light rain | It defines what the library must cover |
| What is the compute budget? | 200 GPUs | It forces a choice of scenarios |
| Is there a safety driver in the first road phase? | Yes | It allows a supervised step |
| What counts as a failure? | Contact, near contact, rule break, harsh braking, no progress | The labels follow from it |

## **Framing:**

**The question in one line:** Is the new model at least as safe as the current one in every important situation, and is it better overall?

This is a comparison under limited samples, and the samples are not drawn from the road. So three things matter: which scenarios we run, how we score them, and how sure we are.

**Three kinds of failure:**

| Kind | Example | Test that finds it |
|---|---|---|
| Perception | A cyclist at night is seen late | Replay with labeled sensor data |
| Planning | The path is poor although the scene is understood | Replay of decisions, then cheap simulation |
| Interplay | The model brakes, the car behind reacts, and a new conflict follows | Full simulation with agents that react |

## **Scale:**

**Why the road alone is too slow:** Suppose that we want to show that a severe event happens less than once per million miles. With zero events, a 95% limit needs about 3 million miles (the "3 divided by n" rule). The fleet drives 300 x 150 = 45,000 miles per day, so this takes 67 days. A new candidate comes every week.

**What the GPUs can do:** 200 GPUs x 24 h x 80% = 3,840 GPU hours per day. At one minute per scenario, this is 230,400 full runs per day.

**How many runs a comparison needs:** Let the current model fail in 2% of a group, and let us detect a change of 0.2 points with 80% power.

```
two separate samples     16 x 0.02 x 0.98 / 0.002^2        = about 78,000 runs per model
same scenarios, paired   7.85 x 0.01 / 0.002^2             = about 20,000 pairs
```

The second line assumes that the two models disagree in 1% of the scenarios. Running both models on the same scenarios and seeds cuts the work to about a quarter.

**What the fixed library can show:** Its 20,000 scenarios are just enough to see a change of 0.2 points over the whole library. One group has only 400 of them. If the models disagree in 1%, a group holds about 4 differing scenarios, and that is too few for a verdict. So each safety group needs many more generated scenarios, and I spend the saved GPU time there.

**A screening plan for 1,000,000 generated scenarios:**

```
full simulation for all            1,000,000 x 60 s    = 16,667 GPU hours = 4.3 days
cheap simulation for all           1,000,000 x 5 s     = 1,389 CPU hours  = 58 cores for one day
full runs for 100,000 + 10,000     110,000 x 60 s      = 1,833 GPU hours  = 48% of one day
```

## **API:**

```
POST /v1/evaluations  {candidate, baseline, library_version, simulator_version, plan}  -> evaluation_id
GET  /v1/evaluations/{id}/report      -> per group: difference, interval, runs, missing, verdict
GET  /v1/evaluations/{id}/failures?group=&kind=
POST /v1/scenarios    {origin, tags, parameters, expected_behavior}
POST /v1/simulators/{version}:quarantine   {reason, affected_tags}
```

An evaluation always names a baseline. The system refuses a comparison across two simulator versions.

## **Data model:**

| Record | Main fields |
|---|---|
| Scenario | id, version, origin (log, generated, incident, adversarial), tags, parameters, seed policy |
| Run | key made from model, simulator commit, scenario version, settings and seed, plus outcome, metrics and log link |
| Group | tag rule, share of real driving, severity class, margin that is allowed |
| Canary | scenario with a result that a person checked |
| Gap record | scenario pair, real value, simulated value, simulator commit |
| Verdict | evaluation, group, difference, interval, decision, approver |

The run key also saves compute. If the same key exists with a valid result, the run is not repeated.

## **Architecture:**

```
 real drives --> log mining ---+                          +--> canary scenarios
 incidents ----> rebuild ------+--> scenario library -----+
 generator ----> search -------+          |
                                          v
 candidate model ----------------> evaluation planner (what to run, how often)
 current model ------------------>        |
              +---------------------------+------------------------+
              v                           v                        v
        1. replay                  2. cheap simulation     3. full simulation
        perception, single         simple motion, no       rendered sensors,
        decisions                  sensors                 reacting agents
              +---------------------------+------------------------+
                                          v
                      metrics --> comparison per group --> verdict
                                          ^                   |
              gap monitor (real against simulated)            v
                                          ^          test track -> silent mode
                                          |          -> supervised release -> wider release
                                          +-------- road results ------+
```

**How to say this without drawing:** "Scenarios come from three places: real logs, past incidents and a generator. A planner decides what to run. Three test levels run from cheap to expensive. Their results meet in one comparison per group. After that the model goes to the track, then silently onto vehicles, then to a small release. Results from the road flow back to the library and to the check of the simulator."

## **Labels:**

- **Perception:** People or a strong offline model label objects in logs. The offline model may use future frames, which the vehicle cannot do.
- **Behavior in replay:** The recorded human path is one good answer and not the only one. A different path is no error by itself.
- **Simulation:** Labels come from rules: contact, time to contact, lane and signal rules, braking, jerk and progress. Rules give the same answer each time and need no person.
- **Unclear cases:** A near contact can be the fault of the other driver. People review a sample of failures and mark the cause, so that the count means something.

## **Features:**

These describe a scenario. The planner and the report use them for grouping and choice.

- Place: junction type, number of lanes, speed limit, map region.
- Conditions: light, rain, road surface.
- Road users: number, type, distance, hidden areas.
- Motion: closing speed, smallest time to contact, cut-in angle.
- History: how often recent models failed here, and how much two models disagreed.

## **Model and baseline:**

**Baselines for the comparison:** The current model on the road is the main one. A simple rule-based driver that keeps distance and brakes is a second one. If the candidate loses to the simple driver in some group, something is broken.

**Models inside the evaluation:** The test system contains models too, and each one needs its own check.

| Model | Job | First version | Better version |
|---|---|---|---|
| Other road users | React to our vehicle | Keep lane and distance by rule | Behavior learned from logs |
| Screening model | Guess which scenarios will fail | Time to contact in cheap simulation | A classifier trained on past full runs |
| Gap detector | Tell real from simulated data | Compare histograms | A classifier on sensor features |

## **Deep dives:**

### 1. Replay and simulation

**Replay (open loop):** The model gets a recorded drive and says what it would do at each moment. The recording goes on as it was. Replay is cheap, uses real sensor data and finds perception faults well. Two weaknesses matter. Small errors never add up, because each moment starts from the recorded position. The distance to the human path is also a weak measure of good driving.

**Simulation (closed loop):** The model moves the vehicle, and the next picture depends on it. A small drift can become a large error, and the other road users can react. This is closer to the real task, and it costs more and depends on the simulator.

**A common mix is risky:** Some tools let our vehicle move freely while the other road users repeat the recording. If our vehicle brakes earlier than the human did, the car behind drives into it, although a real driver would brake. I count such contacts from behind separately, and I use reacting agents once our path differs from the recording by more than about 2 meters.

**How I use both:** Replay runs on every code change. Simulation runs for every candidate. If they disagree, I read examples from both, as follow-up 2 describes.

### 2. Rare and unseen events

The library has four sources.

1. **Logs:** I mine the drives for hard braking, short time to contact and large disagreement between two models. I search past simulation runs for the same signs.
2. **Variation:** I take a real incident and change one thing at a time: speed, timing, light, rain, the intent of another driver. One incident becomes hundreds of related tests.
3. **Generation:** A parametric description, such as "cut-in from the right", has ranges for gap, speed and angle. Sampling from these ranges covers cases that nobody recorded.
4. **Search:** An agent learns to cause failures, for example with reinforcement learning. Its reward needs a penalty for unnatural driving. Without it, the agent simply rams our vehicle, and that teaches nothing.

**The most important rule:** Search and mining answer "can it fail?", and they do not answer "how often does it fail?". The hard cases are over-represented. I keep two sets apart:

- A *representative set* follows the real mix of situations. Only this set gives rates.
- A *stress set* holds the hard cases. I use it to find failures and to check that old failures do not return.

**When I need a rate from chosen samples:** I give each scenario a weight, which is its probability in reality divided by the probability that I chose it. The random control sample in the example does the same thing in a simple form.

**The example from the question:**

```
found in the promoted 100,000                   4,000 failures
estimated in the other 900,000                  900,000 x 20 / 10,000 = 1,800 (95% interval about 1,100 to 2,800)
failure rate over all 1,000,000                 (4,000 + 1,800) / 1,000,000 = 0.58%
share of failures that the screen caught        4,000 / 5,800 = 69%
```

The rate of 4% in the promoted group says little about all scenarios. The cheap simulator misses about 3 of 10 failures, so the control sample must stay in the plan.

### 3. Does the simulator match the world?

I check at three levels, from the picture to the decision.

| Level | Check | What it can miss |
|---|---|---|
| Sensor data | Compare distributions: brightness, object size, number of LiDAR points at each distance | Equal averages can hide a wrong detail |
| Perception output | Render a recorded scene again, run the same detector on both versions, and compare what it finds per distance and object type | It covers only recorded scenes |
| Decision | Run the same scenario in simulation and on a test track, and compare braking time, path and smallest gap | It is expensive, so few scenarios get it |

**A classifier as detector:** I train a small model to tell real frames from rendered ones. If it cannot do better than chance, its features see no difference. If it can, I look at what it uses. A difference in the sky may not matter, and a difference in wet road reflections may matter a lot.

**The decision counts:** The real question is whether the gap changes what the vehicle does. I therefore rank gaps by their effect on the planner. A pretty picture with a wrong decision is worse than an ugly one with the right decision.

**Finding the source of a gap:** I replace one part at a time. Real sensor data with simulated motion tests the motion model. Simulated sensor data on the recorded path tests the rendering.

**Using the gap:** Each group of scenarios has a gap score. Where the score is poor, a good simulation result does not count as evidence, and the group needs track or road data.

### 4. Many runs on a fixed budget

- **Choose:** The screening plan above uses 48% of one day where the direct way needs 4.3 days.
- **Do not repeat:** The run key finds runs that were already done. Results of the current model are used again until the simulator or the library changes.
- **Stop early:** If a candidate fails clearly in a safety group after 20% of the runs, I stop. The rule for stopping is fixed before the start, because looking often and stopping at a good moment gives false success.
- **Spend where it is unclear:** Groups with wide intervals get more runs, and settled groups get fewer.
- **Survive lost machines:** Workers on cheap machines can vanish at any time. Each run saves its state every few seconds of simulated time, and another worker goes on from there.
- **Order of the queue:** Canaries come first, then safety groups, then the rest.

### 5. Faster simulation

1. **Less detail where it does not matter:** A planner test needs no camera pictures. I give the planner object lists with realistic errors, and I render only when perception is under test.
2. **Shared beginnings:** Twenty variants of a 30-second scenario may differ only in the last 10 seconds. I simulate the first 20 seconds once, save the state and branch. That costs 20 + 20 x 10 = 220 simulated seconds in place of 600, which is 2.7 times less.
3. **Batches:** The model processes frames from many scenarios in one GPU batch. This works while the scenarios run in step.
4. **No idle time:** Rendering, model and physics run as a pipeline, so the GPU does not wait for the CPU.
5. **Shorter scenarios:** Many log scenes have 20 quiet seconds. I start 5 seconds before the critical moment, after the model has had time to build its view of the scene.

**A check for each shortcut:** I run 1% of the scenarios with and without it. If the verdicts differ more than two normal repeats do, the shortcut goes out.

### 6. A bug in the simulator

**Before it happens:**

- Each run stores the commit of the simulator, and a comparison needs the same commit for both models. A release counts only results from the simulator version that is current at that time.
- Canary scenarios have a result that a person checked. They run before each batch.
- A new simulator version first runs against the old one with the same driving model. Any large change must be explained.

**When it happens:**

1. **Stop:** Quarantine the version, and stop release decisions that depend on it.
2. **Measure the damage:** Find all runs with this commit and the affected tags. The stored metadata makes this a query.
3. **Find the change:** Search between the last good and the first bad commit by halves, with one failing canary as the test.
4. **Repair:** Mark the runs as invalid and keep them. Run the affected groups again for the candidate and for the current model on the fixed version.
5. **Look back:** Check each release that used the bad runs. If a model is on the road because of them, its safety case is open again. I would limit its use until the new results are in.
6. **Learn:** Add a canary that would have caught the bug.

**The subtle case:** A bug can make both models better by the same amount. The comparison still looks fine, and the absolute numbers are wrong. Only canaries and the gap check can see this.

### 7. A report that supports a decision

- **Group, and do not average over everything:** One number over all scenarios can hide a worse result for pedestrians at night.
- **Compare in pairs:** I take the difference per scenario, and then a bootstrap over scenarios inside each group. Seeds of one scenario stay together.
- **Ask the right question:** For a safety group, the test is "not worse by more than the margin". A missing proof of harm is no proof of safety.
- **Correct for many groups:** With 50 groups and a 5% error rate, 2 or 3 look worse by chance. I name the safety groups in advance, correct for the count, and repeat suspicious groups with new seeds.

## **Offline metrics:**

| Order | Metric | Detail |
|---|---|---|
| 1 | Contact rate, by severity and by fault | Zero events are shown with an upper limit |
| 2 | Near contacts, time to contact below 1.5 s | More frequent than contacts, so they show change sooner |
| 3 | Rule breaks | Signals, stop lines, right of way |
| 4 | Comfort | Distribution of jerk and harsh braking, with the 99th percentile |
| 5 | Mission completed, time lost | A vehicle that never moves is safe and useless |

The order matters. A gain in comfort cannot pay for a loss in safety.

## **Online metrics:**

- **Silent mode:** The new model runs on the vehicle without control. I count how often it would act differently from the current model, and I send those moments to simulation.
- **Supervised release:** I track interventions per 1,000 miles. A person may take over too early, so each takeover is replayed in simulation to see what would have happened.
- **Wider release:** I track hard braking, contacts, blocked traffic, calls for remote help and complaints per mile, and I compare them with the current model in the same area and hours.

## **Serving:**

The evaluation runs as a service with a queue. Replay gives an answer within an hour of a code change. The fixed library needs 40,000 full runs for both models, which is about 4 hours. The screening plan adds about 11.5 hours per model, so it runs over the following day. Results go to a report page with a clear verdict per group and links to the failed runs. A release needs a passed report and a named person who approves it.

## **Feedback loops:**

- **Good loop:** Each surprise on the road becomes a scenario, and the library grows where reality was harder than expected.
- **Dangerous loop:** If teams train on the test scenarios, the score rises and real driving does not. I keep a hidden set that nobody can train on, and I renew part of it every month.
- **Copied blindness:** If agents in the simulator learn from the same logs as the driving model, both may share the same blind spot. Generated cases and incident reports help against this.

## **Safety:**

- No single score can release a model. Each safety group has a veto.
- Each step to the road is small, and a fast way back to the old model exists.
- The evaluation team does not report to the team that builds the model, or at least an independent reviewer signs the verdict.
- Results outside the tested conditions do not count. A model that was not tested in snow does not drive in snow.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Replay and simulation | Each finds what the other misses | Two systems | Keep both |
| Cheap screen before full runs | About 9 times less GPU time in the example | It missed 31% of the failures | Lower the threshold for safety groups |
| Learned road users | They react in a natural way | They can be wrong in rare scenes | Use rules in rare scenes |
| Fixed library | Results can be compared over months | Teams adapt to it | Renew a part and keep a hidden set |
| Paired runs on one simulator version | About a quarter of the runs | The current model runs again after each simulator change | Keep it |
| Veto per safety group | No hidden harm | False alarms slow releases | Repeat with new seeds before the final verdict |

## **Failure modes and monitoring:**

| Failure | How it is seen | Response |
|---|---|---|
| Simulator drifts from reality | The gap score rises in a group | Count less on this group and use track data |
| Crashed runs are ignored | The share of missing runs rises | Report them, and block the verdict above 2% |
| Results change between equal runs | Repeats of the same key differ | Measure the noise, and fix the seeds and the order of operations |
| Library is out of date | Road events have no similar scenario | Add them, and track this share every month |
| Screening model gets old | The control sample finds more failures | Train it again on new full runs |
| Queue is too slow | Age of the oldest job | Cut low-value groups and never the safety groups |

## **Follow-ups:**

1. **A time when the test setup was wrong:** Tell a true story of your own: what was wrong, how you noticed it and what you changed. If you have none about a driving simulator, say so.
2. **Better in replay, worse in simulation:** "I trust neither number until I have read the failures. If the contacts come from behind and the other cars only repeat a recording, simulation is unfair. If the vehicle drifts slowly out of its lane, simulation found a real fault that replay cannot see. In doubt, the model does not go out."
3. **Coverage:** "I compare the library with the road. For each road event of the last month, I ask whether a similar scenario existed. The share without one is my measure of what we miss. I also look at empty cells in the table of conditions, such as rain, night and cyclist."
4. **Number of runs:** "It depends on the failure rate, the change that matters and the pairing. For 2%, a change of 0.2 points and paired runs, about 20,000 scenarios. For very rare events, I need near contacts or weighted samples, because direct counting takes too many runs."
5. **Two of 50 groups look worse:** "By chance alone I expect 2 or 3. I repeat those two groups with new seeds and more scenarios. If one is a safety group and the result holds, the release stops."
6. **Training on the failures:** "Part of them should go to training, and the test needs others. I split by incident, so that variants of one incident never sit on both sides."
7. **Results from the road:** "Silent mode gives disagreements, and takeovers give hard cases. I replay both in simulation. Rates from the road need miles, so they confirm a release and cannot drive weekly choices."
8. **Score rises, road does not improve:** "I suspect that teams fit the library. I check the hidden set, the age of the scenarios and the gap score. If the hidden set shows no progress, the public score has lost its meaning."

**Variant, one component:** For perception, I use labeled logs, recall by distance and type, and the effect of misses on the planner. For the planner, I feed correct object lists and then lists with realistic errors. Good parts do not guarantee a good whole, so the closed loop stays.

**Variant, new city:** I start with maps and generated scenarios for local features, such as trams or steep hills. I use wider margins, drive more supervised miles, and trust the simulator less until the gap is measured there.

## **What a strong answer shows at each level:**

The report does not state a level. This guide is the bank's judgment.

- **Mid level:** The candidate explains replay and simulation with their weaknesses, builds a library with tags, and names safety, comfort and progress metrics.
- **Senior:** The candidate also gives the frame first and returns to it after each sub-question. They separate finding failures from measuring rates, compare in pairs per group, and have a full plan for a simulator bug.
- **Staff:** The candidate also treats the harness as a product that can be wrong. They size the runs, keep a control sample for the screen, link the gap to the weight of evidence, and protect the test set from the teams that use it.

**Common mistakes:**

- The candidate starts with adversarial learning and never gives the whole picture.
- A failure rate from chosen hard cases is reported as the failure rate on the road.
- One average score decides the release.
- After a simulator fix, only the new model runs again.
- The candidate needs a drawing to explain the design. Practice the spoken version twice with a timer.
