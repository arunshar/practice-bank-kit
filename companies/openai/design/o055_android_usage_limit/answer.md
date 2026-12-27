# o055 answer: Android usage limit and a Compose rating dialog

**Short version:** The server owns the limit and returns a typed 429 with a reset time. The app maps that response to state. A lasting banner comes from the limit state, and a SnackBar comes from a small message queue in the ViewModel. The app builds all text from local string resources. The rating dialog is a stateless composable whose Submit button depends on one computed property.

**Plan for the time:** The report does not give the round length. For a 60-minute design round, spend 5 minutes on questions, 10 on the API, 10 on the client architecture, 20 on the SnackBar and time details, 10 on the server counter, and 5 on failures. Reach the SnackBar early, because the report names it as the place where interviewers ask more.

## **Clarify:**

| Question | Default I would use |
|---|---|
| What is limited: messages, tokens or a feature? | Messages, counted per limit group such as one model. |
| Is the window fixed, or does it start on first use? | It starts on first use and lasts 3 hours. |
| Is the limit per device or per account? | Per account, across all devices. |
| Does the app block at the limit or fall back to a smaller model? | It blocks. The contract leaves room for a fallback. |
| Who sees the upgrade link? | Users who can buy a higher plan in this app. |
| Do we warn before the limit? | Yes, when few messages remain, but this is optional. |
| What enables Submit in round 2? | A star rating. The review is optional. |

**Not in scope:** Pricing rules, the paywall design and general overload protection are separate.

## **Scale:**

These inputs are my practice assumptions.

- **Messages:** 100,000,000 users x 10 messages = 1,000,000,000 per day. Divided by 86,400 seconds, that is about 11,600 per second. At 3 times the average, the peak is about 34,700 per second.
- **Counter calls:** Each message needs one reserve and one commit, so the peak is about 69,400 calls per second. Eight primaries would each handle about 8,700 per second.
- **Memory:** I assume that 25 million users have an open window at once. One record holds about 100 bytes plus 10 message entries of 60 bytes, or 700 bytes. The total is 17.5 GB, or about 2.2 GB for each of the 8 primaries.
- **Denials:** If 2% of users reach the limit once a day, the API returns 2,000,000 denials. That is about 23 per second on average.
- **Reset spikes:** If every window reset at midnight, those 2,000,000 users could return together. Returning within one minute would add about 33,000 requests per second. A window that starts on first use spreads the resets.

**Conclusion:** The denial path is small. The counter runs on every message, so it needs low latency. The harder part of this question is correct behavior on the phone.

## **API:**

**Send a message:**

```text
POST /v1/conversations/{id}/messages
Idempotency-Key: <client_message_id>
{ "client_message_id": "m_81", "model": "advanced", "text": "..." }
```

**Limit reached:**

```text
HTTP/1.1 429 Too Many Requests
Retry-After: 5400
Cache-Control: no-store
Content-Type: application/json

{
  "error": {
    "code": "usage_limit_reached",
    "message": "Usage limit reached.",
    "request_id": "req_123",
    "details": {
      "limit_id": "advanced_messages",
      "limit": 40,
      "used": 40,
      "window_seconds": 10800,
      "resets_at": "2026-12-10T15:30:00Z",
      "retry_after_seconds": 5400,
      "upgrade": { "eligible": true, "target_plan": "plus" }
    }
  }
}
```

**Why these fields:**

- **`code`** is the value that the app reads. The app never parses `message`, which exists for logs and as a last fallback.
- **`retry_after_seconds`** drives the timer, because a duration does not depend on the phone clock.
- **`resets_at`** is an absolute UTC time. The app can show it in the user's time zone.
- **`upgrade`** is decided by the server, because it knows the plan, the country and whether a company manages the account. The response holds a plan name and no link. The app maps it to its own screen, so a bad payload cannot open an unknown page.

**Other denials need other codes:**

| Situation | Response | App behavior |
|---|---|---|
| Plan limit | 429 `usage_limit_reached` | Shows the banner and SnackBar, and does not retry by itself. |
| Short burst | 429 `rate_limited` | Waits for `Retry-After`, then retries with random jitter. |
| Service overloaded | 503 `overloaded` | Shows a "busy" message and never offers an upgrade. |
| Feature not in plan | 403 `not_entitled` | Opens the plan screen, with no retry time. |

The usual mistake is to treat every 429 the same way. An automatic retry on a plan limit wastes requests for hours.

**Read the usage:**

```text
GET /v1/usage
{ "server_time": "...", "limits": [
  { "limit_id": "advanced_messages", "limit": 40, "used": 37, "retry_after_seconds": 0, "resets_at": "..." } ] }
```

The app calls this on start, when it returns to the foreground and after a purchase. A successful message can carry the same usage block, which allows an early warning.

**Streaming:** The server checks the limit before it sends the first byte. A denial is therefore a normal 429. After a 200 response has started, the status cannot change, so an allowed answer always finishes. Any later error travels as an event inside the stream.

**Rating (round 2):**

```text
PUT /v1/ratings/{target_id}
{ "stars": 4, "review": "Nice" }
```

`PUT` replaces the user's own rating for that target, so a repeated request is safe.

## **Data model:**

**Server:**

| Store | Record | Notes |
|---|---|---|
| Policy database | `(plan, limit_id, version) -> limit, window_seconds` | Operators change it without an app release. |
| Account database | `user_id -> plan, valid_until` | This is the source of truth for the plan. |
| Redis hash | `quota:{user}:advanced_messages -> window_id, window_end, m_81: "C", m_82: "R:<lease_end>"` | `C` means counted and `R` means reserved. The key expires at `window_end`. |

**Client:**

```kotlin
sealed interface LimitState {
    data object Unknown : LimitState
    data class Available(val remaining: Int) : LimitState
    data class Reached(
        val limitId: String,
        val resetsAt: Instant,            // for display
        val deadlineElapsedMs: Long,      // for the timer
        val upgradePlan: Plan?,           // null hides the action
    ) : LimitState
}

data class UserMessage(val id: String, val key: String, val content: MessageContent)

data class ChatUiState(
    val draft: String = "",
    val limit: LimitState = LimitState.Unknown,
    val messages: List<UserMessage> = emptyList(),
)
```

`UsageRepository` keeps one `LimitState` for each `limit_id`. The screen state holds the one for the selected model, so a limit on one model does not disable Send for another.

`MessageContent` holds typed data, such as "limit reached, resets at this instant". It also exposes `upgradePlan`, which is null when no upgrade applies. It holds no finished text, because the UI chooses the language.

## **Architecture:**

```text
 Android app                                              Server
+---------------------------------------------+    +------------------------+
| ChatScreen (Compose)                        |    | API gateway (auth)     |
|   LimitBanner <--- limit state              |    |          |             |
|   SnackbarHost <-- first item of messages   |    |     Chat service       |
|        ^                 | send / handled   |    |      |         |       |
|        | StateFlow       v                  |    |  Quota      Model      |
| ChatViewModel (draft, limit, messages)      |    |  service    serving    |
|        ^                 |                  |    |   |    |               |
|        | SendResult      v                  |    | Redis  Plan and policy |
| ChatRepository --- error mapper ----------------->      databases        |
| UsageRepository (one per process) --------------->  GET /v1/usage        |
| Billing screen --- Play purchase token ---------->  verify, set plan     |
+---------------------------------------------+    +------------------------+
```

**Path of a denied message:**

1. The user taps Send. The ViewModel keeps the draft and calls the repository.
2. The quota service finds no room, and the chat service returns the 429 before any model work.
3. The error mapper checks `code` and returns `SendResult.LimitReached`. It does not throw a generic network error.
4. `UsageRepository` stores the `Reached` state, so every screen in the app sees it.
5. The ViewModel puts one message in the queue. The draft stays in the text box.
6. The screen shows the SnackBar once. The banner stays until the reset, and Send is disabled.

## **Deep dives:**

### 1. SnackBar queuing

`SnackbarHostState.showSnackbar()` is a suspend function. It holds a mutex, so only one SnackBar is visible at a time. Other callers wait in order. The call returns `ActionPerformed` or `Dismissed`. If the calling coroutine is cancelled, its SnackBar is removed.

This built-in queue has three gaps:

- It does not remove duplicates. Five denied taps could show the same text five times.
- Its waiting callers live in coroutines of the screen. They disappear when the screen is recreated.
- It knows nothing about age. A message can appear long after it stopped being true.

I therefore keep a short list in the ViewModel and give the host one message at a time.

| Rule | Behavior |
|---|---|
| Duplicate | A new message with a `key` that is already in the list is dropped. The key here is `limit:advanced_messages`. |
| Order | The visible message is never interrupted. A limit message goes directly after it, ahead of minor messages. |
| Size | The list holds at most 3 messages. The oldest minor message is dropped first. |
| Age | Before a message is shown, the ViewModel removes it if its condition has ended. |

### 2. How Compose triggers it

Composition can run many times, so showing a SnackBar is a side effect. It must never be called directly in a composable body. The screen reads state and starts an effect with the message id as the key.

```kotlin
@Composable
fun ChatRoute(viewModel: ChatViewModel, onUpgrade: (Plan) -> Unit) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val host = remember { SnackbarHostState() }
    val currentOnUpgrade by rememberUpdatedState(onUpgrade)

    state.messages.firstOrNull()?.let { message ->
        val text = messageText(message.content)          // reads string resources
        val action = messageActionLabel(message.content) // null when no upgrade exists
        LaunchedEffect(message.id) {
            val result = host.showSnackbar(
                message = text,
                actionLabel = action,
                withDismissAction = true,
                duration = SnackbarDuration.Long,
            )
            viewModel.onMessageHandled(message.id)
            val plan = message.content.upgradePlan
            if (result == SnackbarResult.ActionPerformed && plan != null) {
                currentOnUpgrade(plan)
            }
        }
    }

    Scaffold(snackbarHost = { SnackbarHost(host) }) { padding ->
        ChatContent(state, viewModel::onDraftChange, viewModel::onSend, Modifier.padding(padding))
    }
}
```

- **Rotation:** The effect is cancelled before `onMessageHandled` runs. The message is still first in the list, so the new screen shows it again.
- **Next message:** Removing the first item changes the key, and the effect starts for the next item.
- **Duration:** With an action label, the default duration is `Indefinite`. I pass `Long`, because the banner keeps the same information and the same upgrade link.
- **Button taps:** For a SnackBar that starts from a pure UI click, `rememberCoroutineScope().launch { host.showSnackbar(...) }` is enough.

**State or event stream:** A `Channel` or `SharedFlow` also works for one-time events, but it needs care. A `SharedFlow` without replay drops an event when nobody collects. A `Channel` can lose an event that was received just before cancellation. State with an explicit "handled" call may repeat a message in a rare case, and a repeat is less harmful than a lost message.

### 3. Time

- **Timer:** The app sets `deadline = SystemClock.elapsedRealtime() + retry_after_seconds * 1000`. This clock counts sleep time, and the user cannot change it.
- **Display:** The app shows `resets_at` in the phone's time zone. When the phone clock differs from the server clock by more than two minutes, the app shows a duration such as "in 1 hour 30 minutes". This avoids a confusing clock time.
- **Updates:** The banner updates once a minute and rounds up. The SnackBar shows a fixed time, because a changing text would be read out again and again by a screen reader.
- **Sleep:** A coroutine `delay` can finish late when the phone sleeps. The app therefore compares with the deadline again when the screen resumes.
- **Reboot:** `elapsedRealtime` restarts from zero, so the deadline is never saved to disk. The app calls `GET /v1/usage` on a cold start.
- **At the deadline:** The app enables Send again. The server still makes the decision. If it denies once more, the app takes the new time.

### 4. Languages and regions

- **Codes over text:** The server sends codes and numbers. The app owns the translated strings, so the text follows the app language and works with its plural rules.
- **Whole sentences:** Each sentence is one resource with a placeholder, such as `You have reached your limit. Try again at %1$s.` Joining pieces breaks languages with a different word order.
- **Plurals:** Durations use plural resources. Some languages have more than two plural forms.
- **Time format:** `DateFormat.getTimeFormat(context)` follows the locale and the user's 12-hour or 24-hour setting. A reset on another day also shows the date.
- **Layout:** Long translations need a short action label and a message that can wrap. The app is tested with pseudo-locales and with right-to-left layout.
- **Unknown codes:** An old app cannot translate a new code. The server can add a `localized_message` based on `Accept-Language`, and the app uses it only for codes that it does not know.
- **Upgrade text:** Prices come from Play Billing in the local currency. The SnackBar shows no price.

### 5. Correct counting on the server

One Lua script does the check and the write in one atomic step:

```text
reserve(user, limit_id, message_id, limit, window):
  if the key is missing: create it with a new window_id and window_end, and set its expiry
  remove reservations whose lease has ended
  if message_id is present: return ALLOWED        # a network retry
  if counted + reserved >= limit: return DENIED(window_end - now)
  add message_id as reserved with a 2-minute lease
  return ALLOWED(window_id)
```

- **Commit:** The first token changes the entry from reserved to counted. If the lease has already ended, commit still adds the entry, so the limit can be passed by a small amount.
- **Release:** A failure before the first token removes the reservation.
- **Denied by a reservation:** Two devices can compete for the last place. If the winner then fails, a place opens before `resets_at`, and the loser was told to wait too long. This is rare, and a usage refresh on resume or the "check again" button corrects it.
- **Late calls:** Commit and release carry the `window_id`. They do nothing if that window has ended, so they never touch the next window.
- **Denied ids:** A denial is not saved under the idempotency key. The same message id must be able to succeed after the reset.
- **An `ALLOWED` duplicate:** The quota check does not count it again. The chat service must also look up `message_id` and attach to the existing answer, or the model would run twice.

### 6. Upgrade flow

1. The action opens the plan screen inside the app.
2. Google Play completes the purchase, and the app sends the purchase token to the backend.
3. The backend verifies the token with Google, stores the new plan, clears the cached plan and acknowledges the purchase.
4. The app calls `GET /v1/usage`. The next check compares the same count with the Plus limit, so 40 used messages of 200 leave 160.
5. The banner disappears and the draft is ready. The user taps Send, because an automatic send could surprise someone who changed their mind.

A purchase can stay pending. In that case the app says so and keeps the limit in place.

### 7. Round 2: the rating dialog

I have not compiled this code. Say your state rules out loud before you type.

```kotlin
const val MAX_STARS = 5
const val MAX_REVIEW = 500

data class RatingUiState(
    val stars: Int = 0,
    val review: String = "",
    val isSubmitting: Boolean = false,
    val isSubmitted: Boolean = false,
    val showError: Boolean = false,
) {
    val reviewTooLong: Boolean get() = review.length > MAX_REVIEW
    val canSubmit: Boolean
        get() = stars in 1..MAX_STARS && !reviewTooLong && !isSubmitting && !isSubmitted
}

class RatingViewModel(
    private val targetId: String,
    private val repository: RatingRepository,
    private val saved: SavedStateHandle,
) : ViewModel() {
    var state by mutableStateOf(
        RatingUiState(
            stars = saved.get<Int>("stars") ?: 0,
            review = saved.get<String>("review") ?: "",
        )
    )
        private set

    fun onStars(value: Int) {
        saved["stars"] = value
        state = state.copy(stars = value)
    }

    fun onReview(value: String) {
        saved["review"] = value
        state = state.copy(review = value)
    }

    fun submit() {
        if (!state.canSubmit) return                       // guards a second tap
        state = state.copy(isSubmitting = true, showError = false)
        viewModelScope.launch {
            // rate() returns false for network and server errors.
            val ok = repository.rate(targetId, state.stars, state.review.trim())
            state = state.copy(isSubmitting = false, isSubmitted = ok, showError = !ok)
        }
    }
}
```

```kotlin
@Composable
fun RatingDialog(
    state: RatingUiState,
    onStars: (Int) -> Unit,
    onReview: (String) -> Unit,
    onSubmit: () -> Unit,
    onDismiss: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = { if (!state.isSubmitting) onDismiss() },
        title = { Text(stringResource(R.string.rating_title)) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                StarRow(state.stars, enabled = !state.isSubmitting, onSelect = onStars)
                OutlinedTextField(
                    value = state.review,
                    onValueChange = onReview,
                    enabled = !state.isSubmitting,
                    isError = state.reviewTooLong,
                    label = { Text(stringResource(R.string.rating_review_label)) },
                    supportingText = {
                        Text(stringResource(R.string.rating_count, state.review.length, MAX_REVIEW))
                    },
                    minLines = 3,
                    maxLines = 6,
                    modifier = Modifier.fillMaxWidth(),
                )
                if (state.showError) {
                    Text(
                        stringResource(R.string.rating_error),
                        color = MaterialTheme.colorScheme.error,
                        modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
                    )
                }
            }
        },
        confirmButton = {
            TextButton(onClick = onSubmit, enabled = state.canSubmit) {
                Text(stringResource(R.string.rating_submit))
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss, enabled = !state.isSubmitting) {
                Text(stringResource(R.string.rating_cancel))
            }
        },
    )
}

@Composable
private fun StarRow(stars: Int, enabled: Boolean, onSelect: (Int) -> Unit) {
    Row(Modifier.fillMaxWidth().selectableGroup()) {
        for (value in 1..MAX_STARS) {
            Box(
                contentAlignment = Alignment.Center,
                modifier = Modifier
                    .weight(1f)
                    .heightIn(min = 48.dp)
                    .selectable(
                        selected = value == stars,
                        enabled = enabled,
                        role = Role.RadioButton,
                        onClick = { onSelect(value) },
                    ),
            ) {
                Icon(
                    painter = painterResource(
                        if (value <= stars) R.drawable.star_filled else R.drawable.star_outline
                    ),
                    contentDescription = pluralStringResource(R.plurals.star_count, value, value),
                )
            }
        }
    }
}
```

The caller shows the dialog and closes it from an effect:

```kotlin
LaunchedEffect(viewModel.state.isSubmitted) {
    if (viewModel.state.isSubmitted) onClose()
}
```

- **One rule in one place:** `canSubmit` is computed, so it cannot disagree with the fields. If the interviewer wants a required review, add `review.isNotBlank()` there and change nothing else.
- **Stateless UI:** The dialog takes state and callbacks. It is easy to preview and test.
- **Text state:** The ViewModel uses Compose state for the text field. An asynchronous path between typing and display can make the cursor jump.
- **Saved input:** The ViewModel survives rotation, and `SavedStateHandle` also covers process death. The dialog needs its own ViewModel scope, so that a later dialog starts empty.
- **Length:** `length` counts UTF-16 units, so one emoji can count as two or more. The server must use the same rule. The field shows an error for long text and does not cut it silently.
- **Small version:** If the interviewer wants only UI, keep `stars` and `review` in `rememberSaveable` and pass `onSubmit(stars, review)`.
- **Store reviews:** Google Play has its own in-app review flow. This dialog should collect private feedback only, and it should not send only happy users to the store.

## **Trade-offs:**

| Choice | Benefit | Cost |
|---|---|---|
| SnackBar plus banner | The user notices the event, and the information stays. | The screen has two elements to keep in step. One state feeds both. |
| Message list in state | No message is lost on rotation. | It needs ids and a "handled" call. |
| 429 with a typed body | Standard tools understand it. | The app must read the code to separate it from burst limits. |
| Client strings | Plurals and layout are correct. | A new text needs a release. The fallback message covers the gap. |
| Window from first use | Resets spread over time. | It is harder to explain than "resets at midnight". The UI shows the exact time. |
| Disabled Send at the limit | It avoids requests that will fail. | A wrong local state could block a paying user. A refresh on resume and a "check again" button fix that. |
| Reserve, then commit | Failed answers do not cost the user. | It doubles the counter calls. |

## **Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Redis shard is down | Allow messages for a short time under a local burst limit. A separate load shedder protects the model servers. Blocking paying users would be worse than a small overshoot. |
| Malformed or missing `details` | Show a general limit message with no time, and use the `Retry-After` header if it exists. |
| No network | Show an offline message. Never show a limit message for a connection error. |
| Plan cache is old after a purchase | Clear it on verification, and read the plan database once before a denial. |
| Purchase succeeds, but the app dies | On the next start, the app asks Play for its purchases and sends the token again. |
| The user logs out | Clear the limit state, the draft and the messages. |

**Metrics to watch:**

- **Correctness:** Track denials by plan, limit and app version. Track denials that arrive after the local timer ended, because they show clock or reset errors.
- **Experience:** Track SnackBars shown per denial, which should be close to one or lower. Track the time from purchase to the first allowed message.
- **Product:** Track taps on Upgrade, completed purchases and users who return after the reset. Watch retention as a guardrail, because an aggressive prompt can raise purchases and drive users away.
- **Service:** Track p99 of the quota check, Redis errors and messages allowed during an outage.
- **Alerts:** Alert when the denial rate for any plan jumps after a policy change. Policies need versions, a staged rollout and a fast rollback.
- **Privacy:** Do not log message text or review text in analytics events.

**Testing:**

- **Unit tests:** Test the error mapper with each code, an unknown code and missing fields. Test duplicate removal and expiry in the queue with a fake clock.
- **Compose tests:** Check that one SnackBar appears for two denials, that it returns after recreation, and that its action opens the plan screen. Check each row of the Submit table.
- **Server tests:** Send 100 parallel reserves with 40 places left. Exactly 40 must pass.
- **Manual checks:** Use a screen reader, large text, a right-to-left language and a wrong phone clock.

## **Follow-ups:**

1. **Several SnackBars at once:** Compose shows them one after another in call order. My list also removes duplicates, limits the length and drops old messages.
2. **Triggering from Compose:** State changes, and `LaunchedEffect(message.id)` calls the suspend function. The screen then reports the message as handled.
3. **Limit, burst or overload:** The `code` field separates them. Only the plan limit offers an upgrade.
4. **Limit during a stream:** The check runs before the stream, and an allowed answer finishes. The next message is denied.
5. **Wrong phone clock:** The timer uses the server's duration and the phone's elapsed-time clock, so it stays correct. The text changes to a duration.
6. **After buying Plus:** The backend verifies the purchase, and the app reads the usage again. The draft is still there for the user to send.
7. **Second device:** The tablet learns the limit when it resumes or on its next send. A push message could update it sooner, but the server check already prevents extra use.
8. **Old app, new limit:** The app shows the server's localized message or a general text. It always respects `Retry-After`.
9. **SnackBar alone:** It is not enough, because it disappears. I keep it for the event and add the banner for the lasting state.
10. **Screen reader:** The row is a selectable group. Each star is a radio button with a label such as "4 stars", and the touch area is at least 48 dp high.
11. **Double tap:** `submit()` checks `canSubmit` and sets `isSubmitting` on the main thread before it starts the request. The server's `PUT` makes a repeat harmless.
12. **Testing:** The section above lists the main tests. Name the queue and recreation tests first, because they match the reported probes.

## **What a strong answer shows at each level:**

| Level | Signals |
|---|---|
| Mid-level | Defines a clear error response with a reset time. Keeps the draft. Uses `LaunchedEffect` or a coroutine scope correctly. Builds a working dialog with one Submit rule. Uses string resources. |
| Senior | Separates plan limits from burst limits. Explains the SnackBar mutex and its gaps. Handles rotation, wrong clocks, plurals and accessibility without a prompt. Says that a SnackBar cannot be the only signal. |
| Staff | Treats the response as a contract for Android, iOS and web, with old versions in mind. Covers purchase to unlock, limit changes without a release, outage policy and product guardrails. States where the count can be wrong and by how much. |

**Common mistakes:**

- The candidate calls `showSnackbar` in the composable body.
- The app retries a plan limit automatically.
- The server sends an English sentence, and the app shows it.
- The app computes the reset from the phone clock.
- The denied message disappears from the text box.
- Submit is tracked in a separate variable that can disagree with the fields.
