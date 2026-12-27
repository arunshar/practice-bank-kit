# d043: ML knowledge and discussion round

- **Kind:** ml-fundamentals
- **Topic:** evaluation and experiment design
- **Roles:** MLE, RS
- **Level:** untagged (one reported variant is for Senior MLE and one is for PhD interns)
- **Round:** onsite, 60 minutes, spoken
- **Reported month:** Jul 2026
- **Mentions:** 6
- **Source:** a reported DoorDash interview (Jul 2026)

## Problem

You have a one-hour conversation about applied machine learning, and you write no code. The interviewer chooses each topic and decides when to go deeper. Your task is to show that you know a wide range of applied ML and can use it on a delivery marketplace.

Be ready to talk about each of these areas:

1. **A/B testing:** State a hypothesis, plan the sample size, reduce variance with CUPED and explain a confidence interval.
2. **Ranking metrics:** Choose among click-through rate (CTR), conversion rate (CVR) and revenue per session. Explain how offline NDCG or AUC relates to online conversion.
3. **A ranker with several goals:** Put conversion, delivery time, freshness and ad slots into one ranked list.
4. **Marketplace experiments:** Decide between a switchback test and an ordinary A/B test. Detect a novelty effect and choose guardrail metrics.
5. **Offline and online disagreement:** Explain why a model that won offline did not launch. Discuss data leakage and feature differences between training and serving.
6. **ML in production:** Explain how you monitor a live ML system and how you debug it.
7. **Your recent work:** Describe the methods that you used. Expect questions on why you chose them and how they behaved after launch.

## Examples

The source gives topics only. It has no sample dialogue and no numbers. The prompts below were written for this bank, so use them as practice data and not as reported wording.

| Practice prompt | Data |
|---|---|
| Size a test on conversion. | Baseline CVR is 10 percent. The smallest useful lift is 2 percent relative. Use a two-sided 5 percent level and 80 percent power. |
| Read this result. | Each arm has 200,000 users. Control has 20,000 orders and treatment has 20,500 orders. |
| Score this ranked list. | The relevance grades from top to bottom are 3, 2, 0, 1. |
| Rank two restaurants. | A has a predicted CVR of 0.12 and a 45 minute ETA. B has a predicted CVR of 0.10 and a 25 minute ETA. |
| Check this traffic split. | The plan was 50/50. The counts are 50,600 and 49,400. |
| Test a new dispatch rule. | It changes how orders are assigned to dashers in 20 regions. |

## Constraints

- The round lasts 60 minutes and has no coding.
- The interviewer leads, so you cannot fix the order of topics.
- The ML system design round covers infrastructure in more depth than this one does.
- The interviewer may be a backend engineer. In that case, the answer needs more intuition and less notation.
- The reported difficulty is medium and the reported frequency is medium.

## Variants

1. **PhD intern loop:** One of the two virtual onsite rounds is a lighter ML case analysis. It checks the same breadth with less depth.
2. **Senior MLE loop:** The round may be built on your resume. You explain which methods you used, why they suited the product, and what went wrong in a model or an experiment.

## Follow-ups

1. You propose a ranker with two heads. How would you use one joint loss, and when is it better?
2. How do you compute power and the minimum detectable effect (MDE), and which techniques reduce variance?
3. How do you design a switchback, and what goes wrong with it?
4. How does the elasticity of supply and demand change your experiment or your model?
5. What do you do when the treatment effect differs by region?
6. Give a specific case where an offline metric improved and the online metric did not. What did you find?
7. Why did you choose the methods in your recent work, and how did they behave after launch?
8. Use a marketplace example, such as dasher allocation, surge or restaurant ranking.

**Reported emphasis:** This round goes deeper into A/B testing than most MLE rounds do. Marketplace topics such as switchbacks, elasticity and regional effects also come up more than at similar companies. Weak explanations of an offline and online gap are a common reason for a poor result.

**Reported preparation advice:** Review switchback design, and have two or three marketplace examples ready. Prepare three stories. They cover an A/B test that you designed and launched, a ranking model with offline and online results, and a gap between offline and online metrics whose cause you found. Practice the comparison of two heads plus lambda with a joint loss until it takes less than two minutes.

## Assumptions

1. **Level:** The report has no level tag. The answers are written for a mid-level to senior MLE.
2. **CVR:** The report does not define it. Here it means orders divided by clicks inside a funnel, and orders divided by users in the A/B test examples. Say which one you mean.
3. **Session:** A session ends after 30 minutes without activity. This is a common convention and not a known DoorDash rule.
4. **Freshness:** It can mean new restaurants or recent features. Here it means exposure for new or recently changed restaurants.
5. **Ad slots:** Ads are assumed to compete for a few marked positions, with a limit on ad load.
6. **Lambda:** It is the weight that turns a second goal, such as minutes of delivery time, into units of the first goal.
7. **Test settings:** The default is a two-sided 5 percent level, 80 percent power and equal arms. The user is the unit unless marketplace interference rules that out.
8. **Launch questions:** A candidate without a launched ranking model should say so and offer the closest true example.
9. **Company practice:** The report does not describe DoorDash's internal systems. The answers present general methods and never claim to describe those systems.
