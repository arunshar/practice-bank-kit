# x040: Web portal for an ML platform

**Metadata:** kind ml-system-design | topic ML system design | roles Software Engineer (ML portal team) | level not stated | round second virtual onsite, round 2, 60 minutes | difficulty untagged | reported Apr 2026 | mentions 1 (the trend guide counts the same report)

**Source:** a reported Netflix interview (Apr 2026).

**Context:** The candidate had prepared for infrastructure work, but that position closed. The recruiter then moved the candidate to a team that builds a portal for ML engineers. The round leaned toward full-stack and front-end design, and the interviewer was a full-stack engineer. The candidate answered the front-end part poorly, did well on model monitoring, and passed.

## Problem

ML engineers and data scientists use many separate tools to take a model from an idea to production. Design one web application that covers this whole path. It should feel like MLflow with more features.

The portal has five jobs:

1. It records experiments.
2. It keeps a registry of models.
3. It deploys models.
4. It promotes models to production.
5. It monitors models that are running.

The discussion should cover these five parts:

- **Users and journeys:** Say who uses the portal, such as an ML engineer or data scientist, a reviewer and a platform admin. Describe the main work of each one. Then follow one model from a new experiment to a model version, registration, deployment, promotion, and monitoring with alerts.
- **REST API:** Give the method and the main request and response fields of the core calls. They must cover these areas:
  - creating and finding experiments and runs
  - logging parameters and metrics
  - registering and finding models and versions, with approvals and state changes
  - creating deployments in dev, stage and prod, with canary and rollback
  - reading monitoring metrics and setting alert rules
- **Database schema:** Propose the tables and their fields. Candidate names are `users`, `experiments`, `runs`, `run_metrics`, `artifacts`, `models`, `model_versions`, `deployments`, `promotion_events`, `alerts` and `monitoring_timeseries`. Explain the primary keys, foreign keys, indexes and common queries. Two sample queries are run metrics over a time range and the deployment history of a model or version.
- **Front end and GraphQL:** If you choose GraphQL, outline the schema and say what is a query and what is a mutation. Explain how you handle N+1 calls, authorization, paging and caching. Also lay out the pages for the experiment list, run detail, model and version, deployment, and monitoring.
- **Other needs:** Cover these three groups:
  - role-based access, audit logs and separation of sensitive data
  - isolation between teams and projects, quotas and a high write rate
  - consistency, idempotency, retries and event-driven steps for promotion and deployment

## Examples

The source shows no sample requests or responses. It gives these scale numbers to guide trade-offs.

| Quantity | Value |
|---|---|
| Active users | 10,000 |
| Teams | 1,000 |
| Experiment runs | 200,000 per day |
| Metric points in one run | 50 to 500 |
| Monitoring points from one deployed model | 10 to 100 per minute |
| Monitoring window that must be fast | the last 30 days |
| Older monitoring data | may move to colder storage |

## Constraints

- The discussion lasts 60 minutes and must reach all five parts.
- The API must cover every area in the list above.
- Queries over the last 30 days of monitoring data must be fast. The source gives no latency number.
- The source does not say how many models are deployed.
- GraphQL is optional.

## Variants

The source shows no variants.

## Follow-ups

The first four come from the write-up of the question.

1. How do you model the states of a model version? The states named are registered, validated, approved, deployed, production and archived.
2. How do you build the approval flow and a safe rollback for promotion to production?
3. How do you compute and show data drift and data quality, such as PSI and percent empty, and how do you set up alerts?
4. Which storage do you choose for time series queries, and why?

The interviewer also asked spoken JavaScript questions in this round.

5. How do promises differ from async/await, and how does each one handle errors?
6. How are closures used?
7. How does the event loop treat microtasks and macrotasks?

Entry x044 (javascript_async_basics) holds the full answers to items 5 to 7.

## Assumptions

1. **Scale numbers:** The numbers come from the write-up and the candidate did not confirm them. I use them as given.
2. **Deployed models:** I assume 5,000 deployed models, which is 5 per team.
3. **Peak load:** I assume that peak traffic is 5 times the daily average.
4. **Fast query:** I set the goal at p95 under 1 second for a 30-day monitoring chart, and under 300 ms for list pages.
5. **Scope:** The portal records and controls work. Existing platforms run the training jobs and serve the predictions, and the portal calls them through adapters.
6. **API style:** SDKs and CI jobs use REST. The browser uses a thin GraphQL layer over the same services.
7. **States:** Approval state lives on the version. The words deployed and production are derived from deployment records, because one version can run in several environments.
8. **Approval:** Production needs an approval from someone other than the requester. Dev and stage need none.
9. **Metric rule:** One run, metric name and step hold one value. If a client sends that step again, the last write wins.
10. **Freshness:** Logged metrics may appear a few seconds late. Approvals and deployment changes must be visible at once.
11. **Labels:** True outcomes can arrive days or weeks after a prediction, and some models never get them.
12. **Raw features:** The portal stores feature statistics only. It never stores raw feature rows.
13. **Region:** The portal runs in one region across three zones. Model serving does not depend on it.
14. **Team isolation:** All users are employees. Isolation is logical by default, and sensitive projects get stricter rules.
