# b113: Agent workflow from requirements document to test report

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** phone screen (60 min, about 13 min of design before a long coding block) | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported ByteDance interview (Aug 2026).

## Problem

Your team wants AI agents to carry a feature through testing. The process begins when a product manager hands over a product requirements document (PRD). It finishes when a test report is ready for the release decision. Design this workflow.

The team already has three separate abilities. One turns a PRD into test cases, one turns a case into test data, and one turns data into an automation script. Your design must join them into a single flow and add execution and reporting.

The system must meet these needs:

1. **Useful cases:** The test cases must be correct and relevant, and QA engineers must be willing to adopt them.
2. **Maintainable scripts:** Manual cases become automated scripts that people can still read and change months later.
3. **Test data:** Each case gets the data it needs, either newly created or found in an existing pool.
4. **Execution and report:** The system runs functional tests and regression tests, and then writes the report.
5. **Real cooperation:** The design must model how product, development and QA people work together. The interviewer will not accept a pipeline that only places separate model calls inside CI stages.
6. **Quality control:** The design needs evaluation and control points that protect the accuracy, the relevance and the adoption of the cases.
7. **No GPU in CI:** The CI/CD environment has no GPU, and the system must still work.
8. **Change over time:** Requirements change, and new testing skills are added. The system must absorb both without a rewrite.

## Examples

The source gives one feature to walk through, which belongs to TikTok Shop:

- A creator uploads images and text for a post.
- The creator attaches an anchor, which is the tappable link element on the post, and a product link.
- A shopper follows the link, views the product and buys it.

Walk this feature through case design, data generation, automation, execution and the report.

The source gives no sample cases or outputs.

## Constraints

- CI has no GPU.
- The source gives no other scale, so ask for it or state your own.
- The design part lasts about 13 minutes, so the order in which you present matters.

## Variants

The sources show no variant. The bank adds two forms to practice:

- **Bare prompt:** You hear only "design a QA workflow with agents, from the PRD to the report". You must bring out the roles, the control points and the CI limit through your own questions.
- **Two deployments:** Present the same workflow once with a remote inference service, and once with a shared GPU pool and asynchronous scheduling.

## Follow-ups

The source shows one follow-up:

1. CI has no GPU capacity. How does the system run?

These practice follow-ups were written for this bank:

2. How is this different from a Jenkins pipeline with a model call in each stage?
3. The PRD changes after half of the cases are approved. What happens?
4. A test fails. How do you decide whether the product, the script, the data, the environment or the requirement is wrong?
5. The adoption rate is 90%, but bugs still reach production. What do you check?
6. How do you stop an agent from weakening a test so that it passes?
7. The team wants to add accessibility tests next quarter. What changes?
8. The PRD contains text that tries to give instructions to the agents. What happens?

## Assumptions

Each item below resolves a point that the source leaves open.

1. **One reported follow-up:** The short listing cuts off its last sentence, and the question page shows the same sentence in full. It asks about CI without a GPU, so there is no second hidden follow-up.
2. **Existing abilities:** The source does not describe the three tools. I assume each one is a callable service with no shared schema and no memory of the others. I wrap each one behind a typed contract and can replace it later.
3. **Order of steps:** The third ability is named as data to script. I assume that a script needs the approved case and a data recipe, so its input holds both.
4. **Scale:** I assume 60 PRD versions per working day, with 30 atomic requirements in each and 60 proposed cases.
5. **Existing suite:** I assume 5,000 automated regression tests with an average run time of 45 seconds.
6. **Surface:** I assume API tests and mobile UI tests. API tests are preferred because they break less often.
7. **Autonomy:** Agents propose artifacts. A QA owner approves cases, a code owner merges scripts, and a person signs the release decision.
8. **Missing requirements:** When the PRD is silent, the agent asks the product manager. It never invents an expected result.
9. **Environment:** Tests run in an isolated staging environment with synthetic accounts and a fake payment provider. No real order or payment happens.
10. **CI without a GPU:** CI runners have only CPUs, but they can reach an internal service over the network. If even that is forbidden, a separate worker pulls jobs and returns results.
11. **Data rules:** PRDs and code are confidential. The model service must be approved for them and must run in a permitted region.
12. **Latency:** Case design may take minutes because people review it. I target a first case draft within 15 minutes, and a final test run within 15 minutes after the scripts merge.
