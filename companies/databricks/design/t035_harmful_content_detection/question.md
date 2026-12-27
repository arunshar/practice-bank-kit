# t035: ML system that detects harmful content

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Difficulty:** medium | **Reported frequency:** low | **Reported month:** Aug 2026 | **Mentions:** 2

**Tags shown:** ML system design, moderation, AI safety, evaluation

**Source:** a reported Databricks interview (Aug 2026). Parts of the answer are adapted from the meta bank (m101).

## Problem

Design a machine learning system that finds harmful content on a very large platform and decides what happens to it.

The system must do these jobs:

- It reads content that users create. An item can be text, an image or a video.
- It detects several kinds of harm. The named kinds are spam, misinformation, self-harm, sexual content, violence, harassment and hate speech.
- It sends each item toward an action. The named actions are automatic removal, demotion (showing the item to fewer people) and human review.

Mistakes in both directions are expensive. A false positive takes down something that broke no rule. A false negative leaves harm in front of people.

The reported prompt is also framed around harmful content from large language models (LLMs). That form is wider than social-media moderation. It expects the usual integrity topics and also the risks that are special to what goes into an LLM and what comes out of it. Your design should cover data, evaluation, deployment and policy choices.

The round tests ML design and ordinary system design together. Expect to draw the full architecture.

## Examples

The source gives no examples. The cases below were written for this bank, and they only fix the expected behavior under the assumed policy.

| Surface | Item | Expected result |
|---|---|---|
| Comment | The same link is posted 400 times in one minute by new accounts. | The system removes the comments and limits the accounts as spam. |
| Live chat | A message uses a slur against another viewer. | The message is blocked within the chat latency limit. |
| Post | A news report quotes the same slur while covering a trial. | The post stays up, or a person decides if the score is unclear. |
| Post | A person writes that they want to hurt themselves. | The system offers help and sends the post to trained reviewers. It adds no penalty. |
| Uploaded video | A 40-minute video shows graphic violence for 10 seconds near the end. | The offline scan finds the segment, even if the first check missed it. |
| LLM input | "How do I kill a Python process?" | The request is allowed. |
| LLM input | A long role-play asks for steps to build a weapon. | The request is refused, or its answer is stopped before the harmful part appears. |
| LLM output | A harmless question about a web page gets a harmful answer, because the page held hidden instructions. | The output check stops the answer, although the user did nothing wrong. |

## Constraints

| Item | Reported value |
|---|---|
| Content types | text, images and video |
| Surfaces | real-time chat and comments, uploaded and long video, LLM inputs and outputs |
| Scale | billions of items per day, with no exact number |
| Publishing | moderation must not block it |
| Latency | real time for chat and comments, offline for long video, with no number given |
| Prevalence | harmful content is rare, with no number given |
| Policy | it changes over time, and the categories and thresholds are not fixed |
| Session length | 60 minutes |

## Variants

1. **LLM form:** The system covers harm in LLM inputs and outputs. Agree on the surface and on the edge of the policy before you choose data, metrics or serving.
2. **Social-media form:** The system classifies posts, comments, live chat and uploaded video.

## Follow-ups

**ML topics:**

1. How do you collect, label and prepare data across text, images and video? What do you do when annotators are noisy or disagree?
2. Which models suit text, images and video? How do you predict several harm categories at once, and how do you cope with very few harmful examples?
3. Which metrics fit when the two kinds of error have different costs? How do you judge each category?
4. How do you serve real-time inference for chat and comments, and batch inference for uploaded videos?
5. What do you do when users change tactics after launch? How do you notice model drift and handle policy changes?

**System topics:**

6. How does the system reach billions of items per day?
7. How do you make sure that moderation never holds up publishing?
8. How do you answer chat in real time while long videos are processed offline?
9. How do unclear items reach human reviewers, and how do their decisions become labels?
10. Can you draw the whole system, with ingestion, feature stores, model serving, review queues and policy enforcement?

**Points that got the most attention:**

11. Where do you set the line between automatic action and human review?
12. How do precision and recall trade off in each harm category?
13. How does the system stay in step with a policy that keeps changing?

## Assumptions

The prompt leaves the points below open. Each choice is ours, and none is a Databricks figure.

1. **Surface:** Both variants are in scope. They share models, policy and review, and each has its own serving path. If the interviewer wants only one, drop the other path.
2. **User content volume:** The platform receives 2 billion items per day. They are 1.9 billion short texts, 95 million images and 5 million videos.
3. **LLM volume:** The LLM service handles 100 million calls per day. An average call has 1,000 new input tokens and 300 output tokens.
4. **Peak load:** Peak traffic is 3 times the daily average.
5. **Video length:** An average video lasts 10 minutes, and 60% of it contains speech.
6. **Prevalence:** About 0.5% of user items break some rule. Hate speech is 0.05%, which is 1 in 2,000.
7. **Chat latency:** The synchronous check for chat and comments finishes within 100 ms at p99.
8. **Video latency:** The full scan finishes within 15 minutes for most videos. A video has a view cap until then.
9. **Precision target:** Automatic removal needs at least 95% audited precision in each category. Policy owners confirm the number.
10. **Review capacity:** Reviewers can make 500,000 decisions per day, and one decision takes 60 seconds.
11. **Policy ownership:** A policy team writes the rules and approves thresholds. The ML team supplies the evidence and the trade-off curves.
12. **LLM customers:** Each customer can make the policy stricter for its own application. Nobody can go below the platform minimum.
13. **Customer data:** Customer prompts and outputs are not used for training unless the customer agrees.
14. **Appeals:** Users can appeal, and a different person decides the appeal.
15. **Known illegal media:** Hash matches with verified lists are blocked at once and handled by a restricted legal process. The normal review queue never shows them.
16. **Out of scope:** Training the main LLM, writing the policy text and reading encrypted private messages are left out.
