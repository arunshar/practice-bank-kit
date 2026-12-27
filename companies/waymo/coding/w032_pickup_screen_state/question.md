# w032: Pickup screen with live state and currency text

**Metadata:** kind coding | topic nearest fit, because no topic covers Android | roles Android SWE | level not stated | round phone screen, 45 min, live build | reported month Jun 2026 | mentions 1 | difficulty medium

**Source:** a reported Waymo interview (Jun 2026). Only a short summary was available. It names the screen, the scrolling list, `LiveData` and currency text. It gives no item fields, no examples and no starter code. The Python exercise below was written for this bank. The source labels the task as an Android mini project of medium difficulty, with a front-end focus.

## Problem

**The reported task:** You share your screen and open Android Studio. During the call you build a Waymo-style pickup screen in Jetpack Compose. The screen must do three things.

- It shows a scrolling list of items, for example with `LazyColumn`.
- It takes its state from `LiveData`, and it updates when that data changes.
- It shows money values with correct currency formatting and translation.

**The practice task:** Build the same screen logic in Python, without a user interface. A row shows a title, an arrival text and a fare text. Write these parts.

1. `ObservableValue(initial)` holds one value.
   - `value` is the current value.
   - `set(new_value)` stores the value and returns `True` if it differs from the current one. It returns `False` and calls nobody if the two are equal.
   - `observe(callback, active=True)` returns a `Subscription`. An active observer receives the current value at once.
   - `Subscription.set_active(flag)` pauses or resumes delivery. A resumed observer receives only the newest value, and only if that value differs from the last one it received.
   - `Subscription.cancel()` ends delivery for good.
2. `format_money(minor_units, currency, locale)` returns the display text of an amount. The amount is an integer in the smallest unit of the currency, such as cents.
3. `localized_text(key, locale)` returns a label in the language of the locale. It returns the English label if that language has none.
4. `render_rows(state)` turns a `PickupState` into a list of `PickupRow` values.
5. `rows_to_redraw(old_rows, new_rows)` returns the ids of the rows that are new or whose content changed, in the order of `new_rows`. A row that only moved is not reported.
6. `PickupViewModel(locale, items)` owns the state. It offers `replace_items`, `update_item`, `select`, `change_locale`, `state` and `observe`.
7. `PickupScreen(view_model)` follows the view model. `rows` holds what is on screen, and `draw_counts` says how often each row id was drawn. Only the rows from step 5 are drawn after a change.

The data types are frozen, and their fields come in this order.

- `PickupItem` has `item_id`, `title`, `eta_minutes`, `fare_minor` and `currency`.
- `PickupState` has `locale`, `items` (a tuple) and `selected_id` (an id or `None`).
- `PickupRow` has `item_id`, `title`, `eta_text`, `fare_text` and `selected`.

`PickupScreen` also has `set_visible(flag)`, which pauses or resumes its updates, and `close()`, which ends them.

**Money rules for the practice task:**

| Locale | Group mark | Decimal mark | Symbol place | Group sizes from the right |
|---|---|---|---|---|
| en-US, en-GB, ja-JP | `,` | `.` | before | 3, 3, 3 |
| en-IN, hi-IN | `,` | `.` | before | 3, 2, 2 |
| de-DE | `.` | `,` | after, with U+00A0 between | 3, 3, 3 |
| fr-FR | U+202F | `,` | after, with U+00A0 between | 3, 3, 3 |

| Currency | Symbol | Digits after the decimal mark |
|---|---|---|
| USD | `$` | 2 |
| EUR | `€` | 2 |
| GBP | `£` | 2 |
| INR | `₹` | 2 |
| JPY | `¥` | 0 |
| KWD | `KWD` | 3 |

A symbol made of letters also has U+00A0 between it and the number when it comes first. A minus sign comes before everything else. This table is a small teaching model, so a real platform can print slightly different symbols or spaces.

**Labels:** The key `eta` is a pattern with `{minutes}`. The key `arriving` is used when `eta_minutes` is 0.

| Language | `eta` | `arriving` |
|---|---|---|
| en | `{minutes} min` | `Arriving now` |
| de | `{minutes} Min.` | `Kommt jetzt an` |
| fr | `{minutes} min` | `Arrive maintenant` |
| ja | `{minutes}分` | `まもなく到着` |

## Examples

The source shows no examples. All of these were made for this bank. The mark `~` stands for U+00A0, and `_` stands for U+202F.

| Call | Result |
|---|---|
| `format_money(123450, "USD", "en-US")` | `$1,234.50` |
| `format_money(123450, "EUR", "de-DE")` | `1.234,50~€` |
| `format_money(123450, "EUR", "fr-FR")` | `1_234,50~€` |
| `format_money(1235, "JPY", "ja-JP")` | `¥1,235` |
| `format_money(12345678, "INR", "en-IN")` | `₹1,23,456.78` |
| `format_money(1500, "KWD", "en-US")` | `KWD~1.500` |
| `format_money(-5, "USD", "en-US")` | `-$0.05` |

**Screen example:** The locale is en-US, and the list holds these items.

```text
a  "Main St door"  eta 4  fare 1250 USD
b  "North garage"  eta 0  fare 990 USD
```

The rows are:

```text
a  Main St door  "4 min"         "$12.50"  not selected
b  North garage  "Arriving now"  "$9.90"   not selected
```

Both rows are drawn once. Then `b` gets a fare of 1090, and only `b` is drawn again. Then `a` is selected, and only `a` is drawn again. The counts are now `a: 2` and `b: 2`. A second `select("a")` draws nothing.

## Constraints

The source gives none. The practice task uses these.

- The list has at most a few thousand items.
- Amounts are integers of up to 4,000 digits, and they can be negative.
- Item ids are non-empty strings, and they are unique in one list.
- All calls come from one thread.

## Variants

The source reports no variants. The first two are this bank's readings of the unclear word "translation".

1. **Label translation:** The labels change with the locale. This is part of the base practice task through `localized_text`.
2. **Currency conversion:** `convert_money(minor_units, source, target, rate)` returns the amount in the smallest unit of the target currency. `rate` is a `Decimal` that says how many target units one source unit buys.
3. **Real Android build:** Write the screen in Kotlin from an empty Android Studio project in 45 minutes.

## Follow-ups

The source reports no follow-up questions. A coach would expect these.

1. How do you keep an update of one row from redrawing the whole list?
2. What happens on rotation, and what happens if the system kills the process?
3. When do you call `setValue`, and when do you call `postValue`?
4. Would you choose `LiveData` or `StateFlow` in a new project?
5. Why does the screen not update when you change a list in place?
6. How do you test this screen?
7. How would you show loading, empty and error states?

## Assumptions

- **Item fields:** The source does not name them. An item has an id, a title, an arrival time in minutes, and a fare with its currency.
- **Meaning of translation:** It means translated labels in the base task. Conversion between currencies is a separate variant, because it needs a rate.
- **Locale and currency:** A locale change alters only the text. It never changes the amount or the currency.
- **Equality:** Two values are the same when `==` says so. An observer never receives two equal values in a row, even if the value changed and changed back while it was paused.
- **Set inside a callback:** The call is allowed. No observer receives an older value after a newer one, and an observer can miss a value that was replaced before its turn. Callbacks that keep setting new values never finish, so the caller must avoid that.
- **Order:** Observers are called in the order in which they subscribed.
- **Observe inside a callback:** The new observer is registered at once. It gets its first value after the current round of calls.
- **Failing callback:** The exception reaches the caller of `set`. The new value stays stored, and observers that were not reached get the newest value on the next delivery. If `observe` itself raises, the new callback is not registered, because the caller has no `Subscription` to cancel.
- **Zero minutes:** An arrival time of 0 shows the `arriving` label. A value of 1 shows the `eta` label.
- **Zero money:** The amount 0 has no minus sign.
- **Selection:** `select(None)` clears the selection. If `replace_items` drops the selected item, the selection is cleared. Selection is part of the row content.
- **Removed rows:** They are not drawn, and their old draw counts stay. A row that comes back is drawn again.
- **Replacing one item:** `update_item` keeps the position in the list.
- **Conversion ties:** An exact half goes to the even neighbor. The rate must be a finite `Decimal` above zero, and it must equal 1 if both currencies are the same.
- **Bad input:** Unknown locales in `format_money`, unknown currencies, unknown label keys, unknown item ids, duplicate ids, negative minutes and non-integer amounts raise `ValueError`. `localized_text` accepts any non-empty locale because it can use English.
