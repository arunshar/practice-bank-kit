# d028 solution: real-time prediction services

Only a cut-off summary of this question was available. The contract and the numbers are my choices, and `question.md` lists them.

**Clarifying questions:**

- What should run at the end of the round, and what will you ask me to show?
- Do you want three processes, or are three ports in one process enough?
- Who writes features, and how old may a feature be before the model should ignore it?
- Should a prediction fail when a feature is missing, or should it use a default?
- How fast must a newly deployed model take effect?
- What should callers get when the feature store or the registry is down?
- Is losing data on a restart acceptable for the demo?

**Brute force:** The inference service asks the registry for the deployment and the model on every prediction, and it asks the feature store for one feature at a time. With $F$ features and a batch of $B$ deliveries, that is $B(F + 2)$ network calls. It is simple and correct when everything is up. It is slow, and a registry outage stops all predictions.

**Optimal approach:** Split the state by how often it changes. Features change all the time, so read them on each request, with one lookup for the whole batch. Model versions never change, so load each one once and keep it while it is deployed. The deployment changes rarely, so check it again every few seconds.

The path of one prediction is this:

```text
 feature writer                       model owner
      | PUT /features/{id}                 | POST versions, PUT deployment
      v                                    v
+----------------+                 +----------------+
| feature store  |                 | model registry |
| :8001          |                 | :8002          |
+----------------+                 +----------------+
      ^ POST /features:lookup              ^ GET deployment, every 5 s
      | (every request)                    | GET version, once per version
      |                                    |
      +-------- +--------------------+ ----+
                | inference service  |
                | :8003              |
                +--------------------+
                      ^ POST /predictions
                      |
                   caller            (all arrows are HTTP with JSON)
```

Four design points matter most:

1. **Whole replacement:** The model state is never edited in place. The service loads the deployment and every version that it needs, and only then swaps one reference. A request sees the old state or the new one. It cannot see a mix.
2. **Single refresh:** When a check is due, one request does it. The other requests keep using the loaded model, so a slow registry delays one caller at a time.
3. **Rules stored with the model:** The defaults and the age limit belong to the version, so a rollback restores them too.
4. **A core without HTTP:** `InferenceService` accepts any object with the right methods. Most tests use the in-memory store and a clock set by hand. The HTTP tests then check the real wiring.

**Why it is optimal:** The task has no single best algorithm, so this is an argument about network calls. A prediction needs the current features, and they live in another process. With no feature cache, at least one feature call per request is needed, and this design makes exactly one when nothing fails. Between refreshes, it makes no registry call. The price is that a new deployment can take up to `refresh_seconds`, plus the time until the next request and the load time, to take effect.

**Complexity:** Let $B$ be the batch size, $F$ the number of features in the deployed models and $V$ the number of loaded versions (1 or 2).

- A write of $k$ features takes $O(k \log k)$ time, because the answer is sorted.
- A batch takes $O(BF + F \log F)$ time and one feature call. Collecting the names takes $O(VF)$ time, and sorting them once per batch gives the $F \log F$ term. Each model sorts its own names once, when it is created.
- The feature store uses memory for each delivery and feature. It never removes old deliveries, so a real system needs an expiry rule.
- The inference service keeps at most two versions.

**Variants:**

- **Batch:** The whole batch uses one model state and one lookup. An unknown delivery becomes an error row, so the other 99 still get answers.
- **Trial version (canary):** A hash of the delivery id picks the bucket. The same delivery gets the same version on every call and on every copy of the service. Python's built-in `hash` for strings changes between processes, so it does not fit. When the percentage grows, deliveries that already had the trial version keep it.
- **Rollback:** It is a deployment of an older version. The next refresh picks it up.
- **Separate processes:** `solution.py` has the commands `feature-store`, `registry` and `inference`. A test starts three processes, kills the registry and checks that predictions continue. The `run` command puts all three on three ports of one process for a quick demo, so a crash of that process stops all of them.

**Follow-ups:**

1. **What does the caller see in an outage?** If the registry is down, predictions continue with `model_stale` set to true. If no model was ever loaded, the caller gets a 503. In that state each request tries the registry, and the requests wait in line behind one lock. A short pause after a failed first load would fix that. If the feature store is down, the caller gets a 503 after two attempts. Each network step has a limit of 0.5 seconds. That is not a limit on the whole request, so I would add a total deadline before production. I would also stop calling a store that keeps failing for a short time (a circuit breaker). If the product prefers a rough answer, the caller can use a simple rule and label it.
2. **What is lost on a restart?** Everything in the store and the registry is in memory, so it is lost. I would move the registry to a database first, because version numbers must never be reused. The code trusts that a version number names one model forever. A registry that restarts empty and hands out version 1 again would break that. Features could go to Redis or be rebuilt from an event log. A supervisor such as systemd or Kubernetes would restart a crashed process.
3. **How do you reach 10,000 predictions per second?** I would measure first. The first steps are reused connections, batches, and several copies of the inference service behind a load balancer, which works because that service holds no unique data. Python threads do not speed up the scoring math in the standard build, so I would use more processes. A short feature cache helps only if slightly older features are acceptable.
4. **How do you avoid a training and serving difference?** I would use one definition for each feature in both places. I would log the exact feature values with each prediction and train from those logs. For older data, training must join each label with the features known at that moment. The `event_time` field makes that possible, but this store keeps only the latest value, so history needs its own table.
5. **What would you monitor?** I would watch the error rate, latency at the 50th and 99th percentile, the share of defaulted features, the age of features, failed refreshes and the count per version. The share of late predictions can show drift early. True labels arrive after the delivery, and then I would check calibration and accuracy.
6. **What about a repeated registration?** It creates a second version with the same content. That is harmless here, because registration does not deploy. For clean history, the client can send a request key, and the registry returns the first version for a repeated key. The inference service retries only calls that read, so it cannot cause this.
7. **How do you check AI code?** I would write the contract first and ask for one service at a time. I would read the places where services meet, the locks and the error paths by hand. Then I would run one real request through all three services, kill the registry and send the request again. I would also name what is not tested, such as long runs and heavy load.

**Pitfalls:**

- A version of 0 or -1 can silently pick the wrong model from a Python list. The registry checks the range.
- `str.isdigit` accepts digits such as a superscript two, and `int` may then fail. The route compares with the ten ASCII digits.
- Python's `json` accepts `NaN`. One such value makes every later score useless, so the server rejects it.
- `math.exp` overflows for a large positive argument. The code uses a second form for negative scores.
- `urllib` follows proxy settings from the environment, and these can break local calls. The client uses `http.client`.
- The default queue of `HTTPServer` holds 5 waiting connections, and a burst can overflow it.
- `HTTPServer` has a setting, `allow_reuse_port`, that lets two servers share one port. The code states that it is off, so a forgotten old copy causes a clear error.
- One `event_time` far in the future blocks every later update of that feature, and the reading always counts as fresh. This store accepts it. A real one should reject times more than a small limit ahead of its clock.
- `unquote` turns bytes that are not UTF-8 into one replacement character, so two different ids could share a row. The server asks for strict decoding and answers 400.
- A new model must not replace the old one before it is fully loaded.
- A retry of a call that writes can repeat its effect. Only reads are retried here.
- `/health` says that the process is alive. `/ready` says that it has a model. Restarting a healthy process because the registry is down would throw away the loaded model.

**How to say it in the interview:**

1. "First I want to agree on the demo. I will start three services, deploy a model, write features and get a prediction. Then I will kill the registry and show that predictions continue."
2. "The model is a mock, so I will spend the time on contracts and failure behavior. Here are the endpoints and the rules for old and missing features."
3. "I will ask the assistant for the feature store and the registry first, because they are small. I will read the code and call each one before I go on."
4. "The inference service reads features on every request and refreshes the model every few seconds. It swaps a model only after a full load."
5. "Now I will test the edges: a probability equal to the threshold, a feature exactly at the age limit, an unknown delivery and both outages."
6. "To close, the data is in memory, there is no sign-in and I have not run a load test. I would add a durable registry first, and then a total deadline and feature logging."

**Running it:** The tests open ports on 127.0.0.1. A sandbox that forbids local ports makes them fail with "Operation not permitted". `python3 solution.py run` starts the demo on ports 8001 to 8003.
