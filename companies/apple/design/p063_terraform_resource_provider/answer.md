# p063 answer: Terraform provider for asynchronous cloud resources

**Short answer:** The plugin implements create, read, update and delete against an asynchronous API. Each write sends an idempotency token, records the remote ID, polls with a deadline until a final state, and then reads the resource once. Terraform compares configuration, saved state and remote state on each run. The hard part is recovery when the process stops between the API call and the saved state.

**How to use 20 minutes:** Spend 2 minutes on clarifying, 3 on the three states and the schema, 7 on create, read, update and delete, 5 on failures and duplicates, and 3 on drift and questions.

**Clarify:**

The reported prompt was one vague sentence, so restate it before designing. A good opening is: "I will design the plugin that sits between Terraform and our cloud API. I will cover the four operations, polling and recovery. Is that the part you want?"

Then ask these questions:

1. Do we own the cloud API, or must we accept it as it is? I assume we own it, so I can ask for idempotency tokens.
2. Does create return the resource ID at once? I assume that it returns both the resource ID and the operation ID.
3. Which fields can change in place? I assume size and tags can, while region, network, image and name cannot.
4. Are names unique? I assume they are unique per project and region.
5. How long does provisioning take? I assume 4 minutes on average and 10 minutes at the 99th percentile.

**Scale:**

All of these inputs are my assumptions, because the report gives none.

*One apply:* A configuration has 200 instances. Terraform runs 10 operations at once by default.

- The apply takes about 200 / 10 x 4 min = 80 min. Raising parallelism to 50 gives 200 / 50 x 4 min = 16 min. Provisioning time and parallelism decide the total, and polling speed barely matters.

*Polls per create:* The first wait is 5 s, each wait grows by 1.5 times, and the cap is 30 s.

- The first five waits are 5, 7.5, 11.25, 16.9 and 25.3 s, which add to about 66 s.
- The remaining 240 - 66 = 174 s needs 6 more waits of 30 s. The total is 11 polls, and the last one is at about 246 s.
- A fixed 5 s interval needs 240 / 5 = 48 polls. Backoff removes about 77% of them and adds at most 30 s of delay before jitter.

*All customers:* At peak, 2,000 applies run at once with 10 operations each, so 20,000 operations are in flight.

- With backoff the load is about 20,000 x 11 / 246 = 894 polls/s. With a fixed 5 s interval it is 20,000 / 5 = 4,000 polls/s.

*Refresh reads:* Every plan reads every resource. With 50,000 plans per day and 200 resources each, that is 10 million reads per day.

- The average is 10,000,000 / 86,400 = 116 reads/s. A peak of 10 times the average is about 1,160 reads/s, so refresh can cost more than polling.
- One plan with 10 parallel reads of 100 ms sends 100 reads/s. If the limit is 20 requests/s per project, the plugin must slow itself down. The refresh then takes 200 / 20 = 10 s.

*Operation records:* With 500,000 operations per day, 1 KB each and 7 days kept, storage is 3.5 GB. This is small.

**API:**

*Between Terraform and the plugin:* Terraform Core starts the plugin as a separate process and calls it over gRPC. The plugin offers schema, validate, plan, read, create, update, delete and import. Core owns the dependency graph, the plan and the state file.

*Between the plugin and the cloud:*

| Call | Input | Result |
|---|---|---|
| `POST /resources` | client token, desired fields | 202 with `resource_id`, `operation_id` |
| `GET /resources/{id}` | ID | fields, status, `etag`, `current_operation_id`, or 404 |
| `GET /resources?name=&region=` | unique key | zero or one resource |
| `PATCH /resources/{id}` | client token, `If-Match: etag`, changed fields | 202 with `operation_id` |
| `DELETE /resources/{id}` | client token | 202 with `operation_id`, or 404 |
| `GET /operations/{operationID}` | operation ID | `PENDING`, `RUNNING`, `SUCCEEDED` or `FAILED`, with an error code |

The API must follow three rules:

- The same token with the same body returns the original resource and operation. The same token with a different body returns an error.
- Error codes separate retryable cases from final ones. Quota, validation and permission errors are final.
- A second write during a running operation returns 409 with the current operation ID.

**Data model:**

Three copies of the truth exist, and naming them makes the answer clear.

| Copy | Owner | Meaning |
|---|---|---|
| Configuration | user | what the user wants |
| Terraform state | Terraform Core | what Terraform last recorded, including the remote ID |
| Remote resource | cloud | what exists now |

Read makes the state match the remote resource. Plan compares the configuration with the state. Apply changes the remote resource to match the configuration.

| Field | Kind | On change |
|---|---|---|
| `name` | required | replace |
| `region` | required | replace |
| `image`, `network_id` | required | replace |
| `size` | required | update in place |
| `tags` | optional | update in place |
| `id` | computed | never changes, and it is the lookup key |
| `status`, `ip_address`, `created_at` | computed | no action by itself |
| `timeouts` | optional | local setting, never sent to the API |

The plugin also keeps private data next to the resource in state, such as the last operation ID. Users do not see it in plans.

The cloud side stores a resource row, an operation row and a token row with a unique key on `(project, token)`. It writes all three in one transaction together with a job message. A crash therefore cannot leave an accepted request without a job.

**Architecture:**

```text
 configuration (.tf)            state backend (locked)
        |                              ^
        v                              | save after each resource returns
 +-------------------- Terraform Core ---------------------+
 |  refresh  ->  plan  ->  apply (graph, 10 at a time)     |
 +--------------------------+------------------------------+
                            | gRPC, local process
                            v
 +-------------------- provider plugin --------------------+
 | schema | create read update delete import               |
 | waiter: deadline, backoff, jitter, cancellation         |
 | API client: tokens, error classes, shared rate limiter  |
 +--------------------------+------------------------------+
                            | HTTPS
                            v
 +---------------- cloud control plane --------------------+
 | API -> resource, operation and token tables -> job queue|
 |        workers with leases -> compute, network, storage |
 +---------------------------------------------------------+
```

The remote state machine drives the waiter:

```text
 PENDING --> PROVISIONING --> ACTIVE --> UPDATING --> ACTIVE
    |             |             |
    +--> FAILED <-+             +--> DELETING --> DELETED or 404
```

**Deep dives:**

*1. Create:*

1. Validate the fields, and do this during plan when possible.
2. Generate a client token and keep it for every retry of this request.
3. Send the create. If the response is lost, send the same token again. The server then returns the first result.
4. Put the resource ID and operation ID into the response state before waiting.
5. Poll the operation until it succeeds, fails or hits the deadline.
6. Confirm that the resource is `ACTIVE`, then read it once to fill computed fields.

There is a detail that many answers miss. The plugin cannot write the state file itself. It fills an in-memory response, and Core saves it only after the create call returns. Setting the ID early protects us when we return an error or a timeout. It does not protect us when the process is killed.

| Where it stops | What state holds | What the next run does |
|---|---|---|
| Response lost, process alive | nothing yet | The same token returns the same resource. |
| Final failure, timeout or first interrupt | ID, marked tainted | Read finds it, and the plan replaces it. |
| Process killed before create returns | nothing | A new create gets a name conflict, so no duplicate appears. |

*2. The tainted result:* When create returns an error together with a saved ID, Terraform marks the resource as tainted. The next plan destroys and creates it again. This is right for a `FAILED` instance. It is wasteful when a slow create finishes after our deadline.

I still return an error on timeout, because dependent resources must not start against an instance that is not ready. I set the default timeout to 20 minutes, which is twice the 99th percentile. The error message gives the resource ID and operation ID. It also says that `terraform untaint` keeps the instance if it has become healthy.

*3. Duplicates after a crash:* A random token dies with the process, so it cannot help a later run. The unique name does that job. On a name conflict, the plugin looks up the existing resource by name and region.

- If the token recorded on that resource equals the token of this run, we created it, so we continue waiting. After a crash the tokens never match, because the new process has a new token.
- If the token differs, we stop and tell the user to import the resource by ID. Adopting it silently could take over an instance that belongs to another team.

*4. Read and drift:* Read fetches by ID and maps every managed field into state. It must report the real value even when that differs from the configuration, because this is how Terraform sees drift.

| Outside change | Read result | Next plan |
|---|---|---|
| Resource deleted | 404, so remove it from state | create |
| Size or tags edited | new value saved in state | update back, unless `ignore_changes` covers the field |
| Immutable field differs | new value saved in state | replace |
| No change | same values | no changes |

Only a real 404 for the right project and region means absence. A 403, a timeout or a 5xx must return an error. Treating one of them as a deletion would make Terraform build a second copy.

Read must also avoid false differences. It normalizes values such as letter case, keeps system tags out of `tags`, and exposes backend-only values as computed fields.

*5. Update:* The plugin sends only the changed fields with the `etag`. A 412 response means that somebody changed the resource after our read, so we return an error and ask for a new plan. Then we poll the operation and read once.

Size and tags may need two API calls, so one can succeed before the other fails. After a failure, the plugin reads the resource again and saves the observed values. The next plan then contains only the remaining work. It must never save the planned values as if they had been applied.

Immutable fields carry a "requires replacement" mark in the schema. Terraform deletes and then creates by default.

*6. Delete:* If state holds no resource ID, there is nothing to delete and the call succeeds. Otherwise the plugin sends the delete and treats an immediate 404 as success. If the resource is already `DELETING`, it joins that operation. It polls until it sees 404 or `DELETED`, and only then does the resource leave the state. If the deadline passes, the entry stays in state, so the next run can finish the job. Some errors need a person, such as deletion protection, and these fail at once.

*7. Waiter policy:*

| Event | Action |
|---|---|
| Pending state | Wait 5 s, multiply by 1.5, cap at 30 s, and add 20% jitter. |
| 429 or 503 with `Retry-After` | Wait at least that long. |
| Network error or selected 5xx | Retry with backoff until the deadline. |
| 400, 401, 403 or quota error | Fail at once. |
| 409 with a running operation | Wait for that operation to end. Then repeat a delete, but ask for a new plan on an update, because the `etag` has probably changed. |
| Operation `FAILED` | Fail at once with the error code, message and operation ID. |
| 404 on the resource just after create | Allow a grace period of 60 s, because reads can lag. |
| 404 on an old operation | Fall back to the resource status, because operation records expire. |
| Unknown status | Fail with a clear message, and do not loop until the deadline. |
| Context cancelled | Stop polling, return the known ID and an error. |

I poll the operation first, because it carries the reason for a failure. I then check the resource, because its status is what users depend on. A failed poll says nothing about the operation itself, so the plugin must never send a second create because a poll failed.

*8. Cancellation:* The first interrupt asks the plugin to stop, and the plugin returns quickly with what it knows. The remote operation keeps running. Cancelling it automatically could leave a half-built instance, so I would offer that as a separate user action. A second interrupt can kill the process, and the crash case above then applies.

*9. Repeated apply:* A second apply refreshes by ID, finds no difference and makes no write. The state lock stops two applies on one state. The unique name and `etag` protect against two different states or a console user.

**Trade-offs:**

| Decision | Choice | Alternative and when it wins |
|---|---|---|
| Waiting | Block until ready | Returning early is faster, but dependents may fail. An optional `wait_for_ready = false` suits standalone resources. |
| Progress signal | Polling | Webhooks need a public address on the user's laptop or build machine. Long polling is a good later step, because it cuts calls and delay. |
| Token | Random per create | A token hashed from the name survives a crash. It can also replay an old result after a delete and recreate. |
| Name conflict | Stop and ask for import | Automatic adoption is convenient, but it can take over the wrong resource. |
| Timeout on create | Error and tainted state | Success with a warning avoids replacement, but it lets dependents run too early. |
| Replacement order | Delete, then create | `create_before_destroy` reduces downtime. It needs unique names, so we add a `name_prefix` option. |

**Failure modes and monitoring:**

| Failure | Defense | Signal |
|---|---|---|
| Worker dies during provisioning | Lease expires and another worker resumes an idempotent step | age of the oldest running operation |
| Operation never finishes | Server-side deadline moves it to `FAILED` | operations older than 20 minutes |
| Rate-limit storm | Shared client limiter, jitter, `Retry-After` | 429 rate per project and plugin version |
| Orphan after a crash | Unique name, creation token stored on the resource | name conflicts followed by imports |
| Bad plugin release causes endless diffs | Test that a second plan is empty | updates that change nothing, by version |
| Wrong credentials look like deletion | 403 is an error, never absence | spikes in recreates for one project |
| Capacity shortage in a region | Final error with a clear code | failed creates by region and code |

- **Service metrics:** I would track create success rate, operation time at the 50th and 99th percentile, polls per operation and repeated-token hits.
- **Plugin side:** The plugin sends its version in the user agent and prints operation IDs in errors and debug logs. It never logs secrets.
- **Alert example:** Page the team when the create failure rate stays above 5% for 10 minutes in one region, with user validation errors excluded. The threshold is a starting assumption.

**Follow-ups:**

The report listed none. These answers cover the practice follow-ups in `question.md`.

1. **Killed process:** State holds nothing, but the instance exists. The next create hits the unique name, and the plugin asks the user to import the ID. No duplicate is created.
2. **Late success after a timeout:** The resource is in state and tainted, so the plan shows a replacement. The user can check it, run `terraform untaint` and keep it. A longer create timeout prevents a repeat.
3. **Replacement without downtime:** Use `create_before_destroy` with generated names. Move traffic at a load balancer after the new instance is healthy. A database also needs replication or a restore, so I would add `prevent_destroy` to it.
4. **1,000 resources and a rate limit:** Share one limiter across all plugin calls and respect `Retry-After`. Add a batch read to the API. Split a very large state into smaller ones, because every plan refreshes the whole state.
5. **Existing resource:** Import takes the remote ID and runs Read to fill the state. The user writes matching configuration and checks that the plan is empty.
6. **Testing:** Run the plugin against a fake API with a controllable clock. Inject a lost create response, a 429, a failed operation, a late 404 and a cancel. Keep a small set of real tests for create, empty second plan, update, import, outside deletion and destroy.
7. **Password:** Marking a field as sensitive hides it in output, but the value still sits in state. Prefer a reference to a secret store or a password that the service manages. Recent Terraform versions also support write-only arguments, which stay out of state. Encrypt the state and restrict access in every case.

**What a strong answer shows at each level:**

- **New graduate (the reported level):** You restate the vague prompt and name the four operations. You explain that a write returns early, so the plugin polls until a final state with a timeout. You treat 404 correctly in Read and Delete, and you separate retryable errors from final ones.
- **Mid level:** You separate configuration, state and remote resource. You add idempotency tokens, replacement fields, backoff with jitter, drift handling and partial update recovery.
- **Senior:** You explain that Core saves state only after the call returns, and you work through each crash point. You cover tainted resources, safe adoption, lagging reads and rate limits. You also shape the API contract.
- **Staff:** You set one asynchronous operation standard for every service, so one waiter and one test kit serve all resource types. You cover version upgrades, state migration, rollout safety and fleet metrics.

**Questions to ask the interviewer:** The candidate felt that this part was also judged. Good choices are "Which resource types cause your team the most drift?" and "How does your team recover when an apply stops halfway?"
