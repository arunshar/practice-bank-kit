# o055 answer: Android usage limit and a Compose rating dialog

**Short version:** The server owns the limit and returns a typed 429 with a reset time. The app maps that response to state. A lasting banner comes from the limit state, and a SnackBar comes from a small message queue in the ViewModel. The app builds all text from local string resources. The rating dialog is a stateless composable. One computed property enables Submit, and a successful submission replaces the form with a confirmation view.

**Plan for the time:** The report does not give the round length. For a 60-minute design round, spend 5 minutes on questions, 15 on the API contract, 10 on the client architecture, 15 on the SnackBar and time details, 10 on concurrency, lifecycle and the server counter, and 5 on failures. Start with the contract, because the report says that the round is mostly about it. Reach the SnackBar by the middle, because the report calls it a trap for people who have not practiced it.

## **Clarify:**

| Question | Default I would use |
|---|---|
| What is limited: messages, tokens or a feature? | Messages, counted per limit group such as one model. |
| Is the window fixed, or does it start on first use? | It starts on first use and lasts 3 hours. |
| Is the limit per device or per account? | Per account, across all devices. |
| Does the app block at the limit or fall back to a smaller model? | It blocks. The contract leaves room for a fallback. |
| Who sees the upgrade link? | Users who can buy a higher plan in this app. |
| Do we warn before the limit? | Yes, when few messages remain, but this is optional. |
| Must the upgrade link be a link inside the text, or is a SnackBar action enough? | An action button. Deep dive 2 shows the link version. |
| What enables Submit in round 2? | A star rating and review text. I ask whether spaces alone count, and my default is no. |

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
    "message_key": "limit.model_reached",
    "details": {
      "limit_id": "advanced_messages",
      "model_name": "Advanced",
      "limit": 40,
      "used": 40,
      "window_seconds": 10800,
      "resets_at": "2026-12-10T15:30:00Z",
      "retry_after_seconds": 5400,
      "upgrade": { "eligible": true, "target_plan": "plus", "link": "app://plans/plus" }
    }
  }
}
```

**How the app learns about the limit:** The status 429 says that the request was refused. The `code` says why. The app needs both, because a short burst limit also uses 429. The answer to the sent message carries everything that the SnackBar needs, so the app makes no second request.

**Who renders what:**

| Field | Use in the app |
|---|---|
| `code` | The app reads it to choose the behavior. The user never sees it. |
| `message_key` | The app looks up its own translated sentence. It uses a general limit sentence for an unknown key. |
| `message` | It exists for logs and as a last fallback. The app never parses it. |
| `model_name` | The app shows it as it is, inside the translated sentence. |
| `retry_after_seconds` | The app formats it as "retry after 2 hours" and starts its timer from it. A duration does not depend on the phone clock. |
| `resets_at` | The app formats this absolute UTC time in the user's time zone for the banner. |
| `limit`, `used` | The app formats the numbers for the locale if the design shows them. |
| `upgrade.eligible`, `target_plan` | The server decides them, because it knows the plan, the country and whether a company manages the account. Without them the link is hidden. |
| `upgrade.link` | The app opens it only when it matches the app's own list of screens. A bad payload therefore cannot open an unknown page. |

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
        val modelName: String,
        val upgradePlan: Plan?,           // null hides the action
    ) : LimitState
}

data class UserMessage(val id: String, val key: String, val content: MessageContent)

data class ChatUiState(
    val draft: String = "",
    val isSending: Boolean = false,
    val limit: LimitState = LimitState.Unknown,
    val messages: List<UserMessage> = emptyList(),
)
```

`UsageRepository` keeps one `LimitState` for each `limit_id`. The screen state holds the one for the selected model, so a limit on one model does not disable Send for another.

`MessageContent` holds typed data, such as "the limit of this model was reached, wait 5,400 seconds". It also exposes `upgradePlan`, which is null when no upgrade applies. It holds no finished text, because the UI chooses the language.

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

**Two messages in quick succession:** The result depends on how the code triggers them, so say which version you mean.

| Trigger | What the user sees |
|---|---|
| Two coroutines call `showSnackbar` | The second SnackBar waits until the first one ends. `Short` lasts about 4 seconds and `Long` about 10 seconds, so the second one appears late. |
| One `LaunchedEffect` keyed by the error, and the second error is different | The key changes, so the first effect is cancelled. The first SnackBar disappears at once and the second one appears. The first may never be read. |
| One `LaunchedEffect` keyed by the error, and the second error is equal | The key does not change, so nothing happens. A real second event stays silent. |
| The code calls `host.currentSnackbarData?.dismiss()` and then shows the new one | The latest message wins on purpose. |
| A message list with one id per event, as below | Each message appears once and in order, and duplicates are dropped by rule. |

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
- **A real link:** The report asks for a hyperlink. Material's own pattern is the action button, so I ask whether that is enough. If it is not, I draw the SnackBar content myself and put the link in the text. I have not compiled this code.

```kotlin
SnackbarHost(host) { data ->
    Snackbar {
        Text(buildAnnotatedString {
            append(data.visuals.message)
            data.visuals.actionLabel?.let { label ->
                append(" ")
                withLink(LinkAnnotation.Clickable("upgrade") { data.performAction() }) {
                    append(label)
                }
            }
        })
    }
}
```

- **Button taps:** For a SnackBar that starts from a pure UI click, `rememberCoroutineScope().launch { host.showSnackbar(...) }` is enough.

**State or event stream:** A `Channel` or `SharedFlow` also works for one-time events, but it needs care. A `SharedFlow` without replay drops an event when nobody collects. A `Channel` can lose an event that was received just before cancellation. State with an explicit "handled" call may repeat a message in a rare case, and a repeat is less harmful than a lost message.

### 3. Time

- **Timer:** The app sets `deadline = SystemClock.elapsedRealtime() + retry_after_seconds * 1000`. This clock counts sleep time, and the user cannot change it.
- **SnackBar:** It says "retry after X hours", as the report asks. I round up, so 5,400 seconds becomes 2 hours, and a user who waits that long does not meet the same denial. Below one hour I show minutes. The text does not change while it is visible, because a screen reader would read every change aloud.
- **Banner:** It shows the exact `resets_at` in the phone's time zone. When the phone clock differs from the server clock by more than two minutes, the banner shows a duration such as "in 1 hour 30 minutes". This avoids a confusing clock time. A banner with a duration updates once a minute and rounds up.
- **Sleep:** A coroutine `delay` can finish late when the phone sleeps. The app therefore compares with the deadline again when the screen resumes.
- **Reboot:** `elapsedRealtime` restarts from zero, so the deadline is never saved to disk. The app calls `GET /v1/usage` on a cold start.
- **At the deadline:** The app enables Send again. The server still makes the decision. If it denies once more, the app takes the new time.

### 4. Languages and regions

- **Codes over text:** The server sends codes and numbers. The app owns the translated strings, so the text follows the app language and works with its plural rules.
- **Whole sentences:** Each sentence is one resource with placeholders. Joining pieces breaks languages with a different word order.
- **Plurals:** The sentence with the wait is a plural resource, and minutes get a second one. English has two forms, and some languages have more.

```xml
<plurals name="limit_model_reached_hours">
    <item quantity="one">%1$s has reached its usage limit. Retry after %2$d hour.</item>
    <item quantity="other">%1$s has reached its usage limit. Retry after %2$d hours.</item>
</plurals>
```

- **Time format:** `DateFormat.getTimeFormat(context)` follows the locale and the user's 12-hour or 24-hour setting. A reset on another day also shows the date.
- **Layout:** Long translations need a short action label and a message that can wrap. The app is tested with pseudo-locales and with right-to-left layout.
- **Unknown codes:** An old app cannot translate a new code. The server can add a `localized_message` based on `Accept-Language`, and the app uses it only for codes that it does not know.
- **Upgrade text:** Prices come from Play Billing in the local currency. The SnackBar shows no price.

### 5. MVVM, concurrency, navigation and lifecycle

The report says that the round can widen to these topics. This ViewModel covers most of them. I have not compiled it.

```kotlin
class ChatViewModel(
    private val chat: ChatRepository,
    private val saved: SavedStateHandle,
) : ViewModel() {
    private val _uiState = MutableStateFlow(ChatUiState(draft = saved.get<String>("draft") ?: ""))
    val uiState: StateFlow<ChatUiState> = _uiState.asStateFlow()

    fun onDraftChange(text: String) {
        saved["draft"] = text
        _uiState.update { it.copy(draft = text) }
    }

    fun onSend() {
        val now = _uiState.value
        if (now.isSending || now.draft.isBlank() || now.limit is LimitState.Reached) return
        _uiState.update { it.copy(isSending = true) }
        viewModelScope.launch {
            val result = chat.send(now.draft)   // suspends, never throws for server errors
            if (result is SendResult.Accepted) saved["draft"] = ""
            _uiState.update { old ->
                when (result) {
                    is SendResult.Accepted -> old.copy(isSending = false, draft = "")
                    is SendResult.LimitReached -> old.copy(
                        isSending = false,
                        limit = result.limit,
                        messages = old.messages.enqueue(result.toUserMessage()),
                    )
                    is SendResult.Failed -> old.copy(
                        isSending = false,
                        messages = old.messages.enqueue(result.toUserMessage()),
                    )
                }
            }
        }
    }

    fun onMessageHandled(id: String) {
        _uiState.update { it.copy(messages = it.messages.filterNot { m -> m.id == id }) }
    }
}
```

- **Helper:** `enqueue` applies the rules of deep dive 1 for duplicates, order and size.
- **MVVM:** The ViewModel holds state and rules. The composable draws the state and reports events. The repository hides HTTP and maps error codes to `SendResult`. The ViewModel has no `Context` and no finished text, so plain unit tests can cover it.
- **Concurrency:** `onSend` runs on the main thread, so the check of `isSending` and the write cannot interleave with a second tap. The text field is disabled while `isSending` is true. `MutableStateFlow.update` retries its block when another thread changed the value, so the block must have no side effects. The repository moves network and disk work off the main thread.
- **Rotation:** The ViewModel survives, so the request continues and the new screen reads the result.
- **Leaving the screen:** `viewModelScope` is cancelled when the user leaves for good, but the server may have accepted the message. The repository therefore runs the send in an application scope, and `chat.send` only waits for its result. It stores the message with its `client_message_id` first, and a retry reuses that id.
- **Process death:** `SavedStateHandle` restores the draft. The repository first finishes a stored send with its old id, and the ViewModel clears the restored draft when the server accepts that message. Otherwise the user could send the same text twice under two ids. The limit state is read again from `GET /v1/usage`.
- **Lifecycle:** `collectAsStateWithLifecycle` stops the collection while the app is in the background. The state still updates in the ViewModel, and the screen reads the latest value on return.
- **Navigation:** The ViewModel does not hold the navigation controller. The screen receives `onUpgrade` as a callback, and the navigation graph maps it to the plan screen. On return, the back stack still holds the chat screen and its ViewModel, so the draft is there.

### 6. Correct counting on the server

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

### 7. Upgrade flow

1. The action opens the plan screen inside the app.
2. Google Play completes the purchase, and the app sends the purchase token to the backend.
3. The backend verifies the token with Google, stores the new plan, clears the cached plan and acknowledges the purchase.
4. The app calls `GET /v1/usage`. The next check compares the same count with the Plus limit, so 40 used messages of 200 leave 160.
5. The banner disappears and the draft is ready. The user taps Send, because an automatic send could surprise someone who changed their mind.

A purchase can stay pending. In that case the app says so and keeps the limit in place.

### 8. Round 2: the rating dialog

I have not compiled this code. Say your state rules out loud before you type.

**Plan for 25 minutes:** Spend 3 minutes on the state class and its rule, 5 on the ViewModel, 10 on the form, 3 on the confirmation view, and 4 on previews of the disabled, enabled and submitted states. Build the plain version first, because the interviewer may ask for more.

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
        get() = stars in 1..MAX_STARS && review.isNotBlank() && !reviewTooLong &&
            !isSubmitting && !isSubmitted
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
            isSubmitted = saved.get<Boolean>("submitted") ?: false,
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
            saved["submitted"] = ok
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
        title = {
            Text(stringResource(if (state.isSubmitted) R.string.rating_thanks else R.string.rating_title))
        },
        text = {
            if (state.isSubmitted) {
                Text(
                    stringResource(R.string.rating_submitted),   // "Your review was submitted."
                    modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
                )
            } else {
                RatingForm(state, onStars, onReview)
            }
        },
        confirmButton = {
            if (state.isSubmitted) {
                TextButton(onClick = onDismiss) { Text(stringResource(R.string.rating_done)) }
            } else {
                TextButton(onClick = onSubmit, enabled = state.canSubmit) {
                    Text(stringResource(R.string.rating_submit))
                }
            }
        },
        dismissButton = {
            if (!state.isSubmitted) {
                TextButton(onClick = onDismiss, enabled = !state.isSubmitting) {
                    Text(stringResource(R.string.rating_cancel))
                }
            }
        },
    )
}

@Composable
private fun RatingForm(state: RatingUiState, onStars: (Int) -> Unit, onReview: (String) -> Unit) {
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

- **One rule in one place:** `canSubmit` is computed, so it cannot disagree with the fields. It needs a rating and a review that is not blank. If the interviewer accepts spaces, change `isNotBlank()` to `isNotEmpty()` and change nothing else.
- **Confirmation view:** The dialog chooses its content from `isSubmitted`. It stays open after the submission and shows the confirmation until the user taps Done. The form leaves the composition, so nobody can submit twice. A failed request keeps the form and its text.
- **Stateless UI:** The dialog takes state and callbacks. It is easy to preview and test.
- **Text state:** The ViewModel uses Compose state for the text field. An asynchronous path between typing and display can make the cursor jump.
- **Saved input:** The ViewModel survives rotation, and `SavedStateHandle` also covers process death. The submitted flag is saved too, so a restored dialog shows the confirmation and not a filled form. The dialog needs its own ViewModel scope, so that a later dialog starts empty.
- **Length:** `length` counts UTF-16 units, so one emoji can count as two or more. The server must use the same rule. The field shows an error for long text and does not cut it silently.
- **Small version:** If the interviewer wants only UI, keep `stars`, `review` and `submitted` in `rememberSaveable`, and switch the content on `submitted`.
- **Store reviews:** Google Play has its own in-app review flow. This dialog should collect private feedback only, and it should not send only happy users to the store.

**When the interviewer makes the UI harder:** The report does not say what changes. These are my practice guesses, and each one starts with the state class.

| Change | Where it goes |
|---|---|
| Counter and length limit | `reviewTooLong` and `supportingText`, as above. |
| Progress and retry | `isSubmitting` and `showError`. Add a small progress indicator in the Submit button. |
| A reason for 1 or 2 stars | Add `reason: Reason?` and `needsReason`, and add `(!needsReason \|\| reason != null)` to `canSubmit`. Clear the reason when the rating rises. |
| Edit after submitting | Add an Edit button to the confirmation view. It sets `isSubmitted` to false in the state and in the saved state, and the `PUT` replaces the old rating. |
| Animated change to the confirmation | Wrap the content in `AnimatedContent` with `isSubmitted` as the target state. |

## **Trade-offs:**

| Choice | Benefit | Cost |
|---|---|---|
| SnackBar plus banner | The user notices the event, and the information stays. | The screen has two elements to keep in step. One state feeds both. |
| Message list in state | No message is lost on rotation. | It needs ids and a "handled" call. |
| 429 with a typed body | Standard tools understand it. | The app must read the code to separate it from burst limits. |
| `message_key` and client strings | Plurals and layout are correct. | A new text needs a release. The fallback message covers the gap. |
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
- **Compose tests:** Check that one SnackBar appears for two denials, that it returns after recreation, and that its action opens the plan screen. Check each row of the Submit table, and check that a successful submission replaces the form with the confirmation view.
- **Server tests:** Send 100 parallel reserves with 40 places left. Exactly 40 must pass.
- **Manual checks:** Use a screen reader, large text, a right-to-left language and a wrong phone clock.

## **Follow-ups:**

1. **Two messages in quick succession:** With two calls to `showSnackbar`, the second one waits for the first. With one effect keyed by state, a different second value cancels the first SnackBar, and an equal value does nothing. My list gives each event an id, removes duplicates, limits the length and drops old messages.
2. **Triggering from Compose state:** State changes, and `LaunchedEffect(message.id)` calls the suspend function. The screen then reports the message as handled.
3. **Fields to render or format:** The app shows the model name as it is. It formats the wait, the reset time and the numbers, and it translates the sentence from `message_key`. It only reads `code` and the upgrade fields.
4. **Limit, burst or overload:** The `code` field separates them. Only the plan limit offers an upgrade.
5. **Limit during a stream:** The check runs before the stream, and an allowed answer finishes. The next message is denied.
6. **Wrong phone clock:** The timer and the SnackBar use the server's duration and the phone's elapsed-time clock, so they stay correct. The banner changes from a clock time to a duration.
7. **After buying Plus:** The backend verifies the purchase, and the app reads the usage again. The draft is still there for the user to send.
8. **Second device:** The tablet learns the limit when it resumes or on its next send. A push message could update it sooner, but the server check already prevents extra use.
9. **Old app, new limit:** The app shows the server's localized message or a general text. It always respects `Retry-After`.
10. **SnackBar alone:** It is not enough, because it disappears. I keep it for the event and add the banner for the lasting state.
11. **Screen reader:** The row is a selectable group. Each star is a radio button with a label such as "4 stars", and the touch area is at least 48 dp high.
12. **Double tap:** `submit()` checks `canSubmit` and sets `isSubmitting` on the main thread before it starts the request. The server's `PUT` makes a repeat harmless.
13. **Send in progress:** Rotation keeps the ViewModel and the request. Leaving the screen does not stop a send that runs in an application scope. After process death, the app sends the stored message again with the same id.
14. **Testing:** The section above lists the main tests. Name the queue and recreation tests first, because they match the reported probes.

## **What a strong answer shows at each level:**

| Level | Signals |
|---|---|
| Mid-level | Defines a clear error response with a reset time. Keeps the draft. Uses `LaunchedEffect` or a coroutine scope correctly. Builds a working dialog with one Submit rule and a confirmation view. Uses string resources. |
| Senior | Says for each field whether the client shows it, formats it or only reads it. Separates plan limits from burst limits. Explains the SnackBar mutex and its gaps. Handles rotation, wrong clocks, plurals and accessibility without a prompt. Says that a SnackBar cannot be the only signal. |
| Staff | Treats the response as a contract for Android, iOS and web, with old versions in mind. Covers purchase to unlock, limit changes without a release, outage policy and product guardrails. States where the count can be wrong and by how much. |

**Common mistakes:**

- The candidate calls `showSnackbar` in the composable body.
- The app retries a plan limit automatically.
- The server sends an English sentence, and the app shows it.
- The app computes the reset from the phone clock.
- The denied message disappears from the text box.
- Submit is tracked in a separate variable that can disagree with the fields.
- Submit checks only the stars and ignores the review text.
- The dialog closes after the submission, and the user never sees the confirmation view.
