# w083: Evaluate a self-driving model from replay to simulation

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, SWE | level not stated | round onsite system design, 60 minutes, spoken only | reported month Jan 2026 | mentions 1 | difficulty hard | frequency label: single report

**Source:** a reported Waymo interview (Jan 2026). The question was last asked in Jan 2026, and the source lists one related report dated Mar 2026. The source gives one open question and five sub-questions that came up in the round. It gives no numbers and no example data. Its topic tags are ML system design, evaluation, simulation and ML knowledge.

## Problem

A team hands you a new self-driving model. How do you find out whether it is good enough? Design the complete evaluation system, from the first check of a new model to the decision to put it on the road.

The interviewer leaves the question open on purpose. You choose the structure. The round has no whiteboard and no notes, so you must explain the whole design in speech.

These sub-questions came up in the reported round:

1. **Rare events:** How do you simulate road events that are rare or that you have never seen?
2. **Realism:** How do you notice that the picture from the simulator does not match the real world?
3. **Limited compute:** Your compute budget is fixed. How do you still get to thousands of simulation runs?
4. **Speed:** How do you make the simulation itself faster?
5. **Simulator bugs:** A bug in the simulator has damaged a large group of evaluation runs. What do you do?

## Examples

The source shows no examples. This one was made for this bank.

**Example (reading a result):** A cheap simulator screens 1,000,000 generated scenarios. It sends the 100,000 that look most dangerous to the full simulator, and the model fails in 4,000 of them. As a check, 10,000 random scenarios from the other 900,000 also run in the full simulator, and the model fails in 20 of them. Say what you can conclude about the failure rate over all scenarios, and about the cheap simulator.

## Constraints

- The round is verbal, so the answer needs a structure that a listener can follow without a picture.
- The source gives no fleet size, compute budget or safety target. Ask for them, or use the assumptions below.

## Variants

The source reports no other version. These practice versions were written for this bank:

1. **One component:** Evaluate only the perception model, or only the planner.
2. **New city:** The same model must be judged for a city with little recorded data.

## Follow-ups

The source says that item 1 comes up reliably. The others are ours.

1. Tell me about a time when your simulator or your test setup was wrong. What did you do?
2. A new model is better in replay and worse in simulation. Which result do you trust?
3. How do you know that the library of scenarios covers enough?
4. How many runs do you need to show that a new model is not worse?
5. Your report has 50 groups of scenarios, and two of them look worse. Do you stop the release?
6. Why not train the model directly on the failures that the tests find?
7. Which results from the road do you use, and how?
8. Your score improves for months, and the road shows no progress. What is going on?

**Related questions in this bank:** w082 covers the log and metric pipeline behind such an evaluation.

## Assumptions

Each number is a choice made for practice. None comes from the source or from Waymo.

- **Model:** One model takes sensor data and returns a planned path. Perception and planning can also be tested alone.
- **Compute:** There are 200 GPUs, and 80% of their time can be used.
- **Full simulation:** One scenario of 30 seconds with rendered sensors needs 60 seconds on one GPU.
- **Cheap simulation:** The same scenario without sensors, with simple vehicle motion, needs 5 seconds on one CPU core.
- **Library:** It has 20,000 fixed scenarios in 50 groups, plus generated ones.
- **Road fleet:** There are 300 vehicles that each drive 150 miles per day.
- **Release rhythm:** A new candidate model arrives every week.
- **Current model:** One model is on the road now, and each candidate is compared with it.
