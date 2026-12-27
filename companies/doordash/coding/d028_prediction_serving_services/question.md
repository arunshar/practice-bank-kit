# d028: AI Code Craft for MLE: real-time prediction services

- **Kind:** coding
- **Topic:** ML system design
- **Roles:** MLE
- **Round:** AI Code Craft (AI tools allowed)
- **Level:** untagged
- **Reported month:** untagged
- **Mentions:** 1
- **Source:** a reported DoorDash interview (month untagged)

**What the source gives:** Only a short summary was available, and its end was cut off. It names the three services, the real API calls, the mock classifier and the topics that are out of scope. The API below, all the numbers, the variants and the follow-ups are mine.

## Problem

Build a prediction system that runs on your own machine and stays up. Its three services talk to each other over real API calls:

- a feature store, which holds the current facts about each delivery
- a model registry, which holds model versions and says which one is deployed
- an inference service, which answers "will this delivery be late?"

The model is a mock classifier for late deliveries. You do not train a model, and nobody judges how good the model is.

Use this contract for practice. All bodies are JSON.

**Feature store:**

| Call | Body | Answer |
|---|---|---|
| `PUT /features/{delivery_id}` | `{"event_time": t, "features": {name: number}}` | `200 {"stored": [names]}` |
| `POST /features:lookup` | `{"delivery_ids": [...], "names": [...]}` | `200 {"rows": [...]}` |

A row is `null` for an unknown delivery. Otherwise it maps each name that was found to `[value, event_time]`.

**Model registry:**

| Call | Body | Answer |
|---|---|---|
| `POST /models/{name}/versions` | a model | `201 {"version": n}` |
| `GET /models/{name}/versions/{n}` | none | `200` with the model |
| `PUT /models/{name}/deployment` | `{"version": n}` | `200` with the deployment |
| `GET /models/{name}/deployment` | none | `200` with the deployment |

A model is an object with `weights`, `defaults`, `bias`, `threshold` and `max_age_seconds`. The score is $s = bias + \sum_i w_i x_i$, and the probability of a late delivery is $1 / (1 + e^{-s})$. A default replaces a feature that is missing or too old.

**Inference service:**

| Call | Body | Answer |
|---|---|---|
| `POST /predictions` | `{"delivery_id": id}` | `200` with a prediction |
| `GET /ready` | none | `200` or `503` |
| `GET /metrics` | none | `200` with counts |

A prediction has `delivery_id`, `model_version`, `probability`, `is_late`, `defaulted_features` and `model_stale`. The last field is true when the latest attempt to check the registry failed.

Every service also answers `GET /health` with `200 {"status": "ok"}`. An error has the form `{"error": {"code": ..., "message": ...}}`.

In code, write `FeatureStore`, `ModelArtifact`, `ModelRegistry`, `InferenceService`, the two HTTP clients and `RunningService`. `LocalSystem` starts everything.

## Examples

The source shows no examples. These are mine. They all use this model as version 1 of `late-delivery`:

```json
{"weights": {"prep_minutes": 0.1, "distance_km": 0.2},
 "defaults": {"prep_minutes": 15, "distance_km": 4},
 "bias": -3, "threshold": 0.5, "max_age_seconds": 600}
```

| Delivery | Fresh features | Score | Probability | is_late | defaulted_features |
|---|---|---|---|---|---|
| d1 | prep 20, distance 5 | 0 | 0.5 | true | none |
| d2 | prep 10, distance 5 | -1 | 0.26894... | false | none |
| d3 | prep 20 | -0.2 | 0.45016... | false | distance_km |
| d9 | never written | none | none | none | the answer is 404 |

## Constraints

The source gives no limits. These are mine:

- Each service listens on its own port of 127.0.0.1.
- Requests can arrive in parallel.
- A body holds at most 1,000,000 bytes, and an id or name holds 1 to 200 characters.
- A number is finite and at most $10^{12}$ in size.
- One bad request must not stop a service.
- Use only the Python standard library.

## Variants

The source shows none. These are mine:

1. **Batch:** `POST /predictions:batch` takes `{"delivery_ids": [...]}` with 1 to 100 ids and returns `{"predictions": [...]}` in the same order. An unknown delivery gets `{"delivery_id": id, "error": "unknown_delivery"}` and does not spoil the batch.
2. **Trial version (canary):** A deployment may add `canary_version` and `canary_percent`. That share of the traffic buckets gets the trial version, and a delivery keeps its version between calls.
3. **Rollback:** Deploying an older version takes effect without a restart of the inference service.
4. **Separate processes:** Each service can run in its own process, and the loss of the registry process must not stop predictions.

## Follow-ups

The source shows none. These are likely ones, written by me:

1. What does the caller see when the feature store or the registry is down?
2. What is lost when a service restarts, and how would you fix it?
3. How would you cut latency at 10,000 predictions per second?
4. How do you avoid a difference between training features and serving features?
5. What would you monitor?
6. A client repeats a model registration after a timeout. What happens?
7. How would you check the code that the AI assistant wrote?

## Assumptions

- **Entity:** A prediction is about one delivery, and features are stored per delivery.
- **Older writes:** For each feature, the reading with the larger `event_time` wins. On a tie, the later arrival wins. An older reading is left out and is absent from `stored`.
- **Freshness:** Age is the current time minus `event_time`, in epoch seconds. An age equal to `max_age_seconds` is still fresh. A future `event_time` counts as fresh, because clocks differ a little.
- **Decision edge:** A probability equal to the threshold is late.
- **Known delivery without usable features:** The model scores it with defaults and lists every defaulted name.
- **Unknown delivery:** The single call answers 404.
- **Feature store down:** The answer is 503. A guess from defaults alone would say nothing about that delivery.
- **Registry down:** The service keeps the model that it has loaded and sets `model_stale`. Without a loaded model, the answer is 503.
- **Model refresh:** The inference service checks the deployment again when `refresh_seconds` have passed (5 by default). A gap of exactly that length is due. A failed check waits for the next due time.
- **Versions:** They start at 1 for each model name and never change. Registration does not deploy.
- **Trial traffic:** The bucket is the first 8 bytes of the SHA-256 digest of the UTF-8 id, read as a big-endian integer, modulo 100. A bucket below `canary_percent` gets the trial version, so 0 sends nothing and 100 sends everything. The two versions must differ.
- **Status codes:** 400 is for bad input, 404 for a missing thing or route, 413 for a body that is too large, 500 for a bug and 503 for a dependency fault.
- **Storage:** Data stays in memory for this round.
- **Security:** The services listen only on this machine, and there is no sign-in.
