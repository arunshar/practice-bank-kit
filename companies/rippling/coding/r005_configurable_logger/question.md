# r005: Configurable logger with handlers and message search

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level untagged, difficulty medium, rounds phone screen and onsite coding (60 minutes, mostly AI phone screens), last reported Nov 2026, mentions 7 from May to Nov 2026.

**Source:** a reported Rippling interview (Nov 2026). The full question page was available. Its approach section and its note on one follow-up were not available, so nothing here comes from them.

## Problem

Build a logger whose behavior is set by the handlers you give it. Each behavior lives in its own class, and one large function is not acceptable.

**Part 1, the handlers:** `handle(message)` returns the pair `(new_message, should_print)`.

- `RemoveStringHandler(target)` deletes every occurrence of `target` and allows printing.
- `TruncateHandler(max_chars)` keeps at most the first `max_chars` characters and allows printing.
- `CapitalizeHandler()` turns the whole message into upper case and allows printing.
- `StoreHandler()` keeps the message in an internal list and does not allow printing.

**Part 1, the logger:** `Logger(handlers)` runs its handlers in list order, and each handler receives the result of the one before it. `log(message)` prints the final message only when every handler allowed printing. It returns the printed message, or `None` when nothing was printed.

**Part 2, search:** Add a search over the stored messages. The input is a list of keywords such as `["x", "y", "z"]`. Return every stored log that contains at least one of the keywords. Keep the original order, and return each log once even when several keywords match it. Search is case sensitive. Stored messages have no punctuation, and spaces separate the words. Make search efficient in time and space.

**Part 3, discussion:** Name the design you chose. Explain how a new kind of handler is added and how the same design could serve later API uses. Then explain the read and write trade-offs of the way you store messages.

**Interface for this bank:** The source fixes the logger and the handlers. It does not fix the search interface, so this bank uses the one below.

- `StoreHandler(store)` accepts an optional store object and exposes it as `.store`.
- `WordStore(case_sensitive=True)` has `append(message)`, `messages()` and `search(keywords)`.
- Each logger takes an optional second argument `sink`, a function that receives printed text. The default is `print`.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are mine.

1. `Logger([RemoveStringHandler("debug "), TruncateHandler(12), CapitalizeHandler()])` logs `"debug hello world from rippling"`. It prints `"HELLO WORLD "` with a trailing space. The steps give `"hello world from rippling"`, then `"hello world "`, then `"HELLO WORLD "`.
2. `Logger([RemoveStringHandler("[internal] "), CapitalizeHandler(), StoreHandler()])` logs `"[internal] payroll sync failed"` and `"[internal] employee import completed"`. Nothing is printed. The store holds `['PAYROLL SYNC FAILED', 'EMPLOYEE IMPORT COMPLETED']`.
3. The store holds `["payroll sync failed", "employee import completed", "payroll import failed", "Payroll done"]`. Searching `["import", "failed"]` returns the first three logs in that order, and the third log appears once.
4. On the same store, searching `["Payroll"]` returns only `["Payroll done"]`, and searching `["pay"]` returns `[]`.
5. `Logger([TruncateHandler(3), RemoveStringHandler("ab")])` turns `"abcdef"` into `"c"`. The opposite handler order gives `"cde"`.

## Constraints

- The source gives no size limits. Assume many stored logs, short keyword lists, and a mix of `log` and `search` calls.
- `max_chars` is zero or more, and `target` is not empty.
- A new handler type must not require a change to the logger class.

## Variants

1. **Independent handlers:** Every handler works on the original message. One `log("hello world")` call prints a copy with the configured string removed, a truncated copy and an uppercase copy. It also stores the message without printing it. Search stays case sensitive over space-separated words. In this bank the class is `IndependentLogger(handlers)`, and `log` returns the list of printed copies.
2. **Case-insensitive search:** Letter case is ignored when matching, and the stored text is returned unchanged. In this bank it is `case_sensitive=False`.
3. **Repeated results are acceptable:** A log may be returned once for each keyword that it contains. In this bank it is `WordStore.search_with_repeats(keywords)`.
4. **Substring search:** A keyword may match any part of a message. The source lists this only as preparation advice. In this bank it is `SubstringStore`.
5. **Handlers from configuration:** Build the handler list from names and settings. This turns the last follow-up into code. In this bank it is `build_handlers(specs, extra_types)`.

## Follow-ups

1. Suppose that messages may have punctuation, or that a keyword may be misspelled (fuzzy matching). What changes? The source marks this as discussion only.
2. The logger runs in production under heavy traffic. How would you make it faster?
3. What happens when there is a very large number of messages, and how would you improve it?
4. How do the storage and the index change when repeated search results are acceptable?
5. How does the design take a database handler that opens a new connection on every call, or a handler that posts to a remote API?
6. Teams want to set up handlers from settings and pass in their resources. How would you support that, and how would you speed the handlers up?

## Assumptions

1. **Contract:** The base problem is the sequential chain. Independent handlers are a separate class. Both contracts are common, so ask first.
2. **After a refusal:** Every handler in the chain still runs after one refuses printing. A later handler cannot undo the refusal.
3. **What is stored:** `StoreHandler` stores exactly the text that reaches it, so its place in the chain decides which transformations are included. It passes the text on unchanged.
4. **Empty text:** An empty final message is still printed and `log` returns `""`. Only a refusal returns `None`.
5. **No handlers:** The chain logger prints the original message. The independent logger prints nothing.
6. **Removal:** Removal is one pass from left to right without overlaps. Removing `"ab"` from `"aabb"` leaves `"ab"`. An empty target raises `ValueError`, and a target that is not a string raises `TypeError`.
7. **Truncation:** Length counts Python characters. A limit of 0 gives `""`, a limit equal to the length changes nothing, and a negative limit raises `ValueError`. A limit that is not an integer raises `TypeError`, and `True` and `False` do not count as integers here.
8. **Matching:** `WordStore` matches whole words, because the source says that spaces separate words. Only the space character separates words, and extra spaces create no words.
9. **Duplicates:** "Without duplicates" refers to one stored entry. If the same text was logged twice, both entries are returned.
10. **Keyword rules:** An empty keyword list returns `[]`. An empty keyword raises `ValueError`, and so does a keyword with a space in `WordStore`. A single string in place of the list raises `TypeError`.
11. **Order with repeats:** Results follow the order of the distinct keywords, then stored order. Repeating a keyword in the query adds nothing. Read the results before you store another message.
12. **Case-insensitive mode:** Comparison uses `str.casefold`.
13. **Configuration names:** The names are `remove`, `truncate`, `capitalize` and `store`. An unknown name raises `ValueError`. Each item of `specs` is a pair of a name and a dictionary of constructor arguments, such as `("truncate", {"max_chars": 12})`. A type in `extra_types` replaces a built-in type of the same name for that call.
14. **Concurrency:** The code assumes one thread. The solution discusses more.
