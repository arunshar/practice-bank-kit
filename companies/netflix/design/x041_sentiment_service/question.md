# x041: Online sentiment analysis service

**Metadata:** kind ml-system-design | topic ML system design | roles Software Engineer or MLE (the report does not say which), Ads | level not stated | round technical phone screen, design discussion without coding | difficulty untagged | reported Apr 2026 (the interview itself is tagged Jan to Mar 2026) | mentions 1

**Source:** a reported Netflix interview (Apr 2026) and a trend guide (Apr 2026).

## Problem

Design an online service that reads a piece of text and says whether its sentiment is positive, neutral or negative. A caller may also ask for a score that says how confident the service is.

The service must do these things:

1. It offers an API that takes text and returns one label, with an optional confidence score.
2. It answers a high rate of live requests with low latency.
3. It runs more than one model version, and it moves traffic to a new version in steps. You may use an A/B test or a plain traffic split.
4. It uses caching and rate limiting. It still gives a useful answer when a part is overloaded or broken, and it recovers when a larger failure happens.
5. It connects to an offline pipeline that prepares training data. A short explanation of this link is enough.

## Examples

The source shows no examples. The cases below were written for this bank to make the behavior concrete, and the scores are illustrative.

| Case | Input text | Label | Confidence | Why the case matters |
|---|---|---|---|---|
| 1 | `The finale was wonderful, I watched it twice.` | positive | 0.97 | This is the simple case. |
| 2 | `The episode is 52 minutes long.` | neutral | 0.94 | The text states a fact without an opinion. |
| 3 | `The app froze again. I give up.` | negative | 0.96 | The words are mild, but the meaning is clear. |
| 4 | `Great, another ad.` | negative | 0.58 | Sarcasm should lower the confidence. |
| 5 | `Loved the cast, hated the ending.` | neutral | 0.45 | The text is mixed, so the label needs a written rule. |
| 6 | empty string | error 400 | none | The service must not invent a label. |

A sample response for case 1 is `{"label": "positive", "confidence": 0.97, "model_version": "s-12", "degraded": false}`.

## Constraints

- The label set has three values, and the confidence score is optional.
- The request rate is high and the latency must be low. The report gives no numbers.
- Several model versions must be able to serve at the same time.
- The service handles user text, so it may receive personal data.
- The round is a conversation. No code was asked for.

## Variants

1. **Design talk without code:** The trend guide lists this question as a phone screen discussion with no coding. This is the only form that was reported.

## Follow-ups

1. How do you split the system into components? The expected parts include an API gateway, preprocessing, model serving, a cache, storage and a queue.
2. How do you collect request logs, predictions, features, and human feedback or labels?
3. How do you monitor latency, throughput and error rate? Which signals stand in for model quality, such as drift and calibration?
4. How do you handle personal data, and how long do you keep each kind of data?
5. The interviewer picks details from your own answer and asks about them in a relaxed way. Expect the depth to follow whatever you mention first.

The candidate heard the result the same afternoon and moved on to the onsite. The later rejection was about team fit and not about this round.

## Assumptions

- **Scope of the task:** The candidate described the task in one line, and the detailed requirements may be an expansion of it. This bank answers the full list, because it covers the short form too.
- **Role:** The report does not say if the loop was for a software engineer or an MLE. The answer covers both serving and modeling.
- **Level:** The report states no level. The answer says what a strong reply shows at each one.
- **Hint:** The hint panel was closed and no solution was shown. Nothing in the answer comes from the source.
- **Callers:** Internal teams call the service, and each team is a tenant with its own quota. An Ads team might score comments about an ad campaign.
- **Load:** The average is 10,000 requests per second, and the peak is 30,000.
- **Latency:** The server-side target is 80 ms at p99 and 25 ms at p50.
- **Availability:** The target is 99.9 percent of requests answered, and degraded answers count as answered.
- **Text length:** The mean is 60 tokens. One model pass reads up to 256 tokens. The online API accepts up to 1,024 tokens and splits longer text into windows.
- **Languages:** The launch covers English and a few large languages. Other languages get an explicit "unsupported" error.
- **Mixed text:** The label is the overall sentiment. When positive and negative parts balance, annotators choose neutral.
- **Meaning of the confidence:** It is a calibrated probability. Among answers with a score near 0.8, about 80 percent should be correct.
- **Use of the output:** The label informs reports and ranking. It does not punish a person automatically.
