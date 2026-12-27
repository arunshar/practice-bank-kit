# l079: Spoken CI/CD and package management questions

- **Kind:** ml-fundamentals (the content is developer infrastructure, and this kind is the closest one in the bank)
- **Topic:** ML system design
- **Roles:** SWE, Infra Eng
- **Level:** Staff, on a team that owns CI/CD and developer experience
- **Round:** onsite behavioral round with a manager, and a related Developer Infra phone screen
- **Reported month:** Aug 2026
- **Mentions:** 1
- **Source:** a reported LinkedIn interview (Aug 2026)

## Problem

You are in the behavioral round of a Staff loop for a team that builds CI/CD and developer tools. The manager first asks about the scope of your past work. The manager then changes direction and asks many spoken questions about CI/CD and package management. You write no code, and the round tests how deep your domain knowledge goes.

The report does not give the exact questions. It says only that there were many of them, that they covered these two areas, and that weak answers on some topics seemed to hurt. Prepare to explain each topic below in about one minute and then defend one level of detail.

1. **CI/CD:** Explain what happens between a commit and production. Cover triggers, build speed, test selection, merge safety, artifacts, rollout and rollback.
2. **Package management:** Explain how versions are declared, resolved, locked, published and secured. Cover conflicts between indirect dependencies.

The topic lists after "Cover" were written for this bank, because the report names only the two areas.

## Examples

The source shows no sample question, input or output. The prompts below were written for this bank. Use them as practice data and do not treat them as reported wording.

| Practice prompt | Data |
|---|---|
| How often does a clean build fail by chance? | 1,000 tests, and each one fails at random with probability 0.001 |
| How many build workers do we need? | 600 builds per hour, 10 minutes each, 70% target utilization |
| Can we merge changes one at a time? | 20 changes per hour, and one validation run takes 30 minutes |
| What does polling cost? | 10,000 repositories, each polled every 30 seconds |
| Which version of `log` gets installed? | `app` needs `a` and `b`, `a` needs `log >=1.2,<2.0`, `b` needs `log >=1.5,<3.0`, and versions 1.2, 1.5, 1.9 and 2.1 exist |
| How many requests does the canary need? | The baseline error rate is 1%, and we want to detect a rise to 1.5% |

## Constraints

- The answers are spoken. There is no editor and no code.
- The round is a behavioral block, so the domain questions share the time with career questions. A behavioral block takes about 45 minutes.
- AI tools are not allowed in this round.
- The bar is Staff. The manager in the report tied the higher Senior Staff level to domain expertise, so depth in this area can affect the level.
- Behavioral grading at Staff rewards a lasting mechanism that changed how a team works. Infrastructure deep dives also expect concrete mechanisms for versions and test reliability.

## Variants

- **Developer Infra phone screen:** A senior manager runs a full hour with no coding. It mixes behavioral questions with a deep dive on experience. The domain questions are how you manage library versions when existing projects move into a monorepo, and how you manage flaky tests. The other prompts are an introduction, a project with great impact and the reason for choosing LinkedIn.
- **CI/CD design round:** The same onsite loop had a system design round about a job scheduler for a CI system. The full design is in l056 (job_scheduler), and its spoken CI questions are listed below.

## Follow-ups

1. In the design round, does the source host push changes to CI, or does CI pull them? The interviewer held that pulling was correct, the candidate held that pushing was normal, and they argued for a long time.
2. In the design round, how does the UI show the standard output of a build?
3. The question pack for this kind of round lists three general follow-ups. They ask why you chose an approach, what you would do differently, and whom else you consulted.

## Assumptions

1. **Unknown questions:** The exact wording was not reported. The answer bank covers the whole domain and gives the four reported questions the most depth.
2. **Tools:** No build tool or language was named. Answers state the general idea first and then name real tools as examples.
3. **LinkedIn internals:** The report says nothing about LinkedIn's own systems. Answers make no claim about them, and the candidate should ask.
4. **Scale:** No numbers were given. Every number in the examples is a practice value chosen for this bank.
5. **Meaning of CD:** The term can mean continuous delivery or continuous deployment. The answers define both, so ask which one the team uses.
6. **Date of the phone screen:** Its month was not stated. The entry keeps the month of the onsite report.
7. **Answer length:** Each first answer takes 30 to 60 seconds, and then the candidate stops for a follow-up.
