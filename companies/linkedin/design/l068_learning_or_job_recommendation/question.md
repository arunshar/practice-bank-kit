# l068: LinkedIn Learning course or job recommendation

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE
- **Level:** untagged
- **Round:** phone screen (about 20 minutes) and onsite system design (60 minutes)
- **Reported month:** Oct 2026
- **Difficulty:** medium
- **Mentions:** 3 related discussions, with 1 report in the Q4 window and a "low" frequency tag
- **Source:** a reported LinkedIn interview (Oct 2026)

## Problem

A member opens LinkedIn, and one module shows recommended items. The items are LinkedIn Learning courses in one version of the question and job postings in the other. Design the system that picks and orders these items for each member.

The system can use three kinds of input about the member:

1. It can use the profile, such as titles, skills, seniority and location.
2. It can use the jobs that the member applied to recently.
3. It can use the behavior history, such as views, clicks, saves and course activity.

The system must do three things:

1. It returns a ranked list of the items that this member is likely to engage with.
2. It still works for a member with little history and for an item that was just added.
3. It tells the member why each item is there. One reason could be that a course teaches skills from the jobs the member applied to last week.

## Examples

The source gives no worked example. The small case below was made for private study, and it shows the expected shape of the output for the course version.

| Input | Value |
|---|---|
| Profile skills | SQL, Python, Excel |
| Application 1, last week, required skills | SQL, Python, Airflow |
| Application 2, last week, required skills | SQL, Airflow, Spark |
| Application 3, last week, required skills | SQL, Python, Tableau |

The skills that the jobs ask for and the profile lacks are Airflow (2 of 3 jobs), Spark (1 of 3) and Tableau (1 of 3).

| Rank | Course | Reason shown |
|---|---|---|
| 1 | Airflow basics | Airflow is required by 2 of the 3 jobs you applied to last week |
| 2 | Spark for SQL users | Spark is required by a job you applied to, and you already know SQL |
| 3 | Tableau essentials | Tableau is required by a job you applied to last week |

An introductory SQL course should rank low, because the member already lists SQL.

## Constraints

- **Latency:** Candidate generation and ranking together take less than 200 ms.
- **Retrieval quality:** The first stage aims for high recall over the whole catalog.
- **Ranking quality:** The last stage aims for high precision in the 10 items that are served.
- **Freshness of learning:** New feedback reaches the models within hours. A loop that takes days is too slow.
- **Scale:** The source gives no traffic or catalog numbers, so the candidate must propose them.

## Variants

1. **Onsite version (60 minutes):** Design the full recommender for courses or for jobs, as described above.
2. **Phone screen version (about 20 minutes):** Predict whether a member will click a job that is already on the screen. The inputs are member features, the job content and past interactions. The interviewer expects the candidate to raise these six points without a prompt:
   - the data that is needed, including past interactions
   - the parts of the system
   - the training method and the loss function
   - the supervision signal
   - the way to prevent data leakage
   - the way to obtain embeddings for members and items

## Follow-ups

1. How do you engineer features for the job or course side? This is the deep dive that comes back most often. It covers parsing a posting into required skills, level, location and salary band, and then crossing them with the profile.
2. How do you balance engagement, business value and fairness in one ranking?
3. How do you calibrate the predicted probability when other logic consumes it, such as budgets for promoted courses or rules about which slot an item may take?
4. How do you explain a recommendation in production, and why would you avoid running LIME or SHAP on every prediction?
5. How do you run the A/B test? Cover the split into treatment and control, counterfactual evaluation, novelty effects, and the gap between a proxy metric and the business metric.

## Assumptions

- **Courses or jobs:** The answer designs jobs first, because jobs are the harder case for scale and freshness. It marks each place where courses differ.
- **Traffic:** The module serves 50 million members a day with 3 requests each. This number is an assumption for sizing and is not a LinkedIn figure.
- **Catalog:** There are 20 million live jobs, 500,000 new jobs a day and 25,000 courses. These numbers are also assumptions.
- **Latency target:** The 200 ms limit is read as the p99 on the server side.
- **Output size:** One request returns 10 items, and the client can ask for further pages.
- **Meaning of "engage":** A click is the fast signal. The main goal is a qualified application for jobs, and real learning progress for courses.
- **Meaning of "online learning loop":** Member features update in seconds or minutes, and the ranker updates every few hours. Updating weights on every single event is out of scope.
- **Promoted items:** They exist and use the calibrated probability. The auction itself is out of scope.
- **Skill taxonomy:** A service that maps text to standard skill IDs already exists, and this design calls it.
- **Private data:** The member's applications are visible only to that member and to the employers involved. A reason never exposes them to anyone else.
