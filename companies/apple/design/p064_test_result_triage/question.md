# p064: Finer test result classes and triage

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software QA Engineer (Accessories) | **Level:** untagged | **Round:** onsite panel | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Sep 2026). The report was posted in September, and its tag places the interview between January and March 2026.

## Problem

You are responsible for a platform that runs regression tests and performance benchmarks automatically. It has two weaknesses today.

1. A regression test can end in only three ways, which are Pass, Fail and False Failure. False Failure means that the output changed between runs but is still an acceptable answer.
2. A benchmark returns performance numbers and no verdict. The platform has no shared way to grade them, so people still read some results by hand.

Design a mechanism that classifies results more finely and then triages them. Your design must cover five parts.

1. **Failure classes:** Use at least seven classes. Three rank functional problems as blocking, major or minor. The other four are crashes, issues that are already tracked, faults in the test infrastructure, and results that are probably false failures.
2. **Metadata and next action:** State what the platform records for each class and what happens next. Possible actions are an automatic retry, routing to an owner, filing a bug, matching a known issue and escalating.
3. **Benchmark grades:** Compare each result with a baseline, and set severity rules. The rules must separate normal variation, acceptable regressions, concerning regressions and severe regressions.
4. **Less manual review:** Explain how people review fewer results while false positives and false negatives both stay under control.
5. **Proof that it works:** Choose measures of success. Include the false-failure rate, the manual-review rate, the time to detect an issue and the resources used.

## Examples

The report gives one formula and one sample policy. It gives no sample test results.

For a metric where a lower value is better:

```text
regression percent = (current - baseline) / baseline * 100
```

| Change against baseline | Sample label |
|---|---|
| 1 to 3 percent | noise, depending on variance |
| 3 to 5 percent | watch |
| 5 to 10 percent | major |
| over 10 percent | severe |

These numbers are only an illustration. Each metric and product needs its own limits.

The three cases below were made for this bank, so that you can check your grading rules.

| Metric | Direction | Baseline | Current | Regression |
|---|---|---|---|---|
| Connection time | lower is better | 200 ms | 212 ms | 6 percent |
| Throughput | higher is better | 500 units/s | 440 units/s | 12 percent |
| Memory peak | lower is better | 100 MB | 102 MB | 2 percent |

## Constraints

- The report states no traffic, storage, latency or team size. Ask for them, or state your own numbers.
- Some correct tests do not give identical output on every run, so an exact comparison is not always valid.
- One noisy benchmark run must not become a bug by itself.
- Fewer reviews must not come at the price of more missed regressions or much more test compute.

## Variants

- **Spoken project version:** The interviewers asked these points as questions about the candidate's past QA work, after a presentation of about half an hour. The written design prompt above is a reconstruction by the source.
- **Scoring version in the same loop:** A panel pair, one focused on benchmarks and one on regression, asked for a partial score on a simple string check. The body of the report describes a palindrome percentage. A later reply by the same candidate describes an anagram score, where one character off earns 9/10 and two off earn 8/10. Both test the same idea, which is a graded result in place of pass or fail.

## Follow-ups

Reported in the interview:

1. Have you classified regression results more finely than pass, fail and false failure? For example, how do you separate a major crash from a minor failure?
2. A benchmark has no pass or fail. Who judges the different performance metrics?
3. Is there a rating system for benchmark results?
4. How do you make sure that the benchmarks themselves are valid?

Related questions from the hiring manager round of the same loop:

5. How do you lower the false-failure rate when a correct test can give different results?
6. How do you lower the use of the shared compute cluster and shorten benchmark run time?

Extra practice questions, which were not reported:

7. How do you tell a flaky test from a real bug that appears only sometimes?
8. What happens when one bad build makes thousands of tests fail?
9. How do you catch a metric that gets 1 percent worse every week?

## Assumptions

1. **Scale:** The report gives none. This entry assumes 5 builds a day, 4,000 regression tests and 5 device setups, which is 100,000 results a day.
2. **Failure rate:** This entry assumes that 2 percent of results fail. That number and the failure mix in the answer are planning inputs, and they need real data.
3. **Class structure:** The seven failure classes are not exclusive, because a crash can also be a known issue. The answer stores separate fields and computes one display label from them.
4. **False Failure:** The old label mixes two cases. Valid variation in output is a test oracle problem. An unstable test is a flakiness problem. The answer handles them separately.
5. **Benchmark grade names:** The prompt says normal, acceptable, concerning and severe, while the sample policy says noise, watch, major and severe. The answer maps them in that order.
6. **Band edges:** The sample bands share their edges and do not cover 0 to 1 percent. The answer uses under 3, 3 up to but not including 5, 5 up to but not including 10, and 10 or more.
7. **Retry limit:** The answer uses two extra runs for a suspected flaky failure, which is the example in the source.
8. **Latency target:** A crash should reach an owner within 10 minutes of the test ending. Other failures should be triaged within 1 hour. These are stated choices.
9. **Scope:** Test scheduling, the device lab and the bug tracker already exist. The design connects to them.
10. **Authority:** Component owners approve thresholds, and a release manager can approve a waiver. The platform never waives a severe result by itself.
