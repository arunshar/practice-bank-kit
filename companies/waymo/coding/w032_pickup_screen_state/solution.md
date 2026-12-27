# w032 solution: Pickup screen with live state and currency text

The source shows a short summary and no examples, so every example here was made for this bank. The Python model covers the logic that can be tested without a device. The Kotlin code below is the answer to the live round. It was not compiled or run, because no Kotlin compiler was available.

**What the round checks:** The source describes a small mobile project and not an algorithm round. Speed in setting up the screen counts, and so does knowledge of Compose and `LiveData`. Some candidates finished the screen and were still turned down, so clean and idiomatic code is part of the bar.

**Practice drill:** Do these three steps before the round, and time the last one.

1. Build a small Compose app whose `LazyColumn` shows a list from a `ViewModel` through `LiveData`. Change the data and confirm that the screen updates.
2. Format money with `NumberFormat.getCurrencyInstance(locale)` and a currency code, and show the result in a composable.
3. Start from an empty Android Studio project. Write the Activity, the `setContent` block and a screen whose state is hoisted.

**Clarifying questions:**

- Which fields does a list item have, and may I use fake data?
- Does "translation" mean labels in another language, or conversion to another currency?
- Does each fare arrive with its own currency code and as an integer amount?
- Is the screen read-only, or can the user select a pickup spot?
- Do you require `LiveData`, or may I mention `StateFlow` as an alternative?

**Brute force:** The screen formats and draws every row after every notification, even if the new state equals the old one. With $n$ rows, each notification costs $O(n)$ draws. A burst of $m$ updates costs $O(mn)$ draws.

**Optimal approach:** One owner holds one immutable state, and the screen is a function of that state. The key insight is that a new state can be compared with the old one. Equal states cause no notification. For unequal states, each row is matched by its stable id, and only rows with different content are drawn.

1. `ObservableValue` compares before it notifies. It also remembers the last value that each observer received, so a resumed observer gets one catch-up call at most.
2. The view model never edits a list in place. It builds a new tuple, so the comparison can see the change.
3. `rows_to_redraw` puts the old rows in a dictionary by id. It then checks each new row against its old version.
4. Money stays an integer until the last step. The formatter takes the marks and symbol place from the locale, and the digit count from the currency.

**Why it is optimal:** Each row whose content changed must be drawn at least once, because its old picture is wrong. The method draws exactly the new and changed rows, so no correct method draws fewer. A comparison of two arbitrary lists of equal length must also read every row when the lists are equal. If it skipped a row, that row could differ and the answer would be wrong. The $O(n)$ comparison is therefore needed when nothing else is known about the change.

**Complexity:** These bounds treat one row's text as constant size. Let $n$ be the number of rows, $k$ the number of new or changed rows, and $d$ the digits of an amount.

| Part | Time | Extra space |
|---|---|---|
| `render_rows` | $O(n)$ | $O(n)$ |
| `rows_to_redraw` | $O(n)$ expected, with hashing | $O(n)$ |
| Drawing | $O(k)$ | $O(1)$ |
| `format_money` | $O(d)$ grouping steps after the number is turned into text | $O(d)$ |
| `set` with $s$ observers | $O(s)$ callbacks, plus the comparisons | $O(s)$ |

The Python model formats all $n$ rows. In Compose, `LazyColumn` composes only the rows on screen and a small number near them, so the formatting work there follows the visible rows.

**Variants:**

- **Label translation:** `localized_text` looks up the language and uses English if it finds nothing. On Android, `stringResource` and `pluralStringResource` do this job with resource folders for each language.
- **Currency conversion:** `convert_money` multiplies by the rate and corrects for the digit counts. For example, 10.00 USD at 150 is 1000 cents, and it becomes 1500 yen, because yen has no decimal digits. The code uses exact fractions and rounds once at the end. A real app should get the converted price from the server, because the rate and the rounding are business rules.
- **Real Android build:** The Kotlin code follows.

```kotlin
// NOT RUN. Needs the Compose dependency androidx.compose.runtime:runtime-livedata.
// Imports are left out. Android Studio adds them.

data class PickupItem(
    val id: String,
    val title: String,
    val etaMinutes: Int,
    val fareMinor: Long,      // smallest unit, such as cents
    val currencyCode: String, // ISO 4217, such as "USD"
)

data class PickupUiState(
    val items: List<PickupItem> = emptyList(),
    val selectedId: String? = null,
)

class PickupViewModel : ViewModel() {
    private val _uiState = MutableLiveData(PickupUiState(items = sampleItems()))
    val uiState: LiveData<PickupUiState> = _uiState

    fun select(id: String) = update { it.copy(selectedId = id) }

    fun updateFare(id: String, fareMinor: Long) = update { state ->
        state.copy(items = state.items.map {
            if (it.id == id) it.copy(fareMinor = fareMinor) else it
        })
    }

    // Call this on the main thread, because it uses setValue.
    private fun update(change: (PickupUiState) -> PickupUiState) {
        _uiState.value = change(_uiState.value ?: PickupUiState())
    }

    private fun sampleItems() = listOf(
        PickupItem("a", "Main St door", 4, 1250, "USD"),
        PickupItem("b", "North garage", 0, 990, "USD"),
    )
}

class PickupActivity : ComponentActivity() {
    private val viewModel: PickupViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { PickupRoute(viewModel) } }
    }
}

// The route knows the ViewModel. The screen below knows only data and callbacks.
@Composable
fun PickupRoute(viewModel: PickupViewModel) {
    val state by viewModel.uiState.observeAsState(PickupUiState())
    PickupScreen(state = state, onSelect = viewModel::select)
}

@Composable
fun PickupScreen(
    state: PickupUiState,
    onSelect: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    LazyColumn(modifier.fillMaxSize()) {
        items(items = state.items, key = { it.id }) { item ->
            PickupRow(
                item = item,
                selected = item.id == state.selectedId,
                onClick = { onSelect(item.id) },
            )
        }
    }
}

@Composable
fun PickupRow(item: PickupItem, selected: Boolean, onClick: () -> Unit) {
    val locale = LocalConfiguration.current.locales[0]
    val fare = remember(item.fareMinor, item.currencyCode, locale) {
        formatMoney(item.fareMinor, item.currencyCode, locale)
    }
    val eta = if (item.etaMinutes == 0) {
        stringResource(R.string.pickup_arriving)
    } else {
        pluralStringResource(R.plurals.pickup_eta, item.etaMinutes, item.etaMinutes)
    }
    Row(
        Modifier
            .fillMaxWidth()
            .selectable(selected = selected, onClick = onClick)
            .padding(16.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Column(Modifier.weight(1f)) {
            Text(item.title, fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal)
            Text(eta)
        }
        Text(fare)
    }
}

fun formatMoney(minorUnits: Long, currencyCode: String, locale: Locale): String {
    val money = Currency.getInstance(currencyCode)
    val digits = money.defaultFractionDigits
    return NumberFormat.getCurrencyInstance(locale).apply {
        currency = money
        // Setting the currency does not change the digit count, so set it here.
        minimumFractionDigits = digits
        maximumFractionDigits = digits
    }.format(BigDecimal.valueOf(minorUnits, digits))
}
```

The labels live in resource files, with one folder for each language. These are the English and German versions.

```xml
<!-- NOT RUN. res/values/strings.xml -->
<resources>
    <string name="pickup_arriving">Arriving now</string>
    <plurals name="pickup_eta">
        <item quantity="one">%d min</item>
        <item quantity="other">%d min</item>
    </plurals>
</resources>

<!-- NOT RUN. res/values-de/strings.xml -->
<resources>
    <string name="pickup_arriving">Kommt jetzt an</string>
    <plurals name="pickup_eta">
        <item quantity="one">%d Min.</item>
        <item quantity="other">%d Min.</item>
    </plurals>
</resources>
```

**How the model differs from Android:** Plain `LiveData` notifies its observers on every `setValue`, even if the value is equal. `distinctUntilChanged()` adds the comparison. With `observeAsState`, Compose compares the old and new state by `equals`, so an equal data class causes no recomposition. `LiveData` treats an observer as active while its lifecycle is at least `STARTED`, and the model copies this with `set_active`.

**Follow-ups:**

1. **One row changes:** I give each row a stable key and pass it only the data it needs. Compose can then skip a row whose inputs are equal. I check this with the recomposition counts in Layout Inspector.
2. **Rotation and process death:** The `ViewModel` survives a rotation, so the state stays. It does not survive process death. I keep small values such as the selected id in `SavedStateHandle` and load the list again from the repository.
3. **`setValue` and `postValue`:** `setValue` runs on the main thread and delivers at once. `postValue` works from any thread and schedules the delivery. If several posts happen before the main thread runs, only the last value is delivered. That is fine for state, but it loses events.
4. **`LiveData` or `StateFlow`:** In a new Kotlin project I would choose `StateFlow` with `collectAsStateWithLifecycle`. It has flow operators, and the lower layers do not need an Android class. `StateFlow` also skips equal values. I would use `LiveData` here because the task asks for it.
5. **List changed in place:** The old and new state then point to the same list, so they compare as equal. The screen sees no change. I build a new list with `map` and store it with `copy`.
6. **Testing:** I test the `ViewModel` with `InstantTaskExecutorRule` and check the state after each call. I test the screen with a Compose test rule and a fixed state. I test money text with several fixed locales, and I avoid the device locale.
7. **Loading, empty and error:** I would use a sealed interface with `Loading`, `Content` and `Error`. The compiler then checks that the screen handles each case. An empty list is a `Content` value with its own message.

**Pitfalls:**

- A fixed `"$"` joined to a number is wrong for most locales. The symbol place, the marks and the group sizes all vary.
- The device locale must not choose the currency. A fare of 10 USD stays in USD on a German phone.
- Two decimal digits are wrong for JPY and KWD.
- Python refuses to turn an integer of more than 4,300 digits into text by default. The limit in the question stays below that.
- A `Double` cannot hold every large cent amount. The tests use 9,007,199,254,740,993 to show this.
- Formatted text can contain special spaces, and they can differ between platform versions. A test that compares with a normal space can fail.
- Duplicate keys crash a `LazyColumn`. A list index as a key ties the row state to the position, and it moves to the wrong item after an insert.
- A public `MutableLiveData` lets any caller change the state.
- A formatter created again on every recomposition wastes work. `remember` with the right keys avoids that.

**How to say it in the interview:**

1. "I will first confirm the item fields and what translation means. I will start with fake data so that we see a running screen early."
2. "I use one immutable state class. The `ViewModel` owns it, and it exposes a read-only `LiveData`."
3. "The route observes the state. I hoist the state, so the screen takes plain data and callbacks, and I can preview it and test it."
4. "The list uses a stable key for each item. A fare update then recomposes only the row that changed."
5. "Fares are integers in the smallest unit, plus a currency code. `NumberFormat` handles the locale, and I never join the symbol by hand."
6. "I will now change one fare to show the live update, and then switch the device language to check the text. With more time I would add loading and error states and tests."
