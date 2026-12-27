# a103: Filter JSON events and route them to queues, solution

The source shows no examples, so there is no source example to check. The interface and rules are the ones stated in `question.md`.

The reported round is an object design and implementation round in Java. It is not an algorithm round. A small skeleton that compiles, with clear interfaces, is worth more than a large design that is half finished. The source advises three parts: a filter that answers yes or no about an event, a router that binds filters to queues, and a loop that dispatches events. `solution.py` is the Python model with tests, and the Java skeleton is further down.

**Clarifying questions:** Ask these before coding, because the page leaves out most of the contract.

- What does a filter expression look like? Can I define it as JSON, so that the given helper parses it?
- Which operators do you need now, and do conditions nest?
- If several filters match, does the event go to every queue or only to the first one?
- What happens to an event that matches nothing, and to one that is malformed?
- What does a missing field mean, for example with "not equal"?
- How many filters and events per second should I plan for? Do filters change at run time?
- Does the helper return a Jackson `JsonNode`, and may I use Java records and lambdas?

**Brute force:** Keep the expression strings. For every event and every filter, parse the expression again and evaluate it. Let $F$ be the number of filters, $E$ the total length of their expressions and $L$ the length of the event. One event costs about $O(L + E)$ with short field paths, and most of that is repeated parsing.

**Optimal approach:** Parse once and evaluate many times.

1. `add_filter` decodes the expression with the JSON helper, checks every node and builds a tree of small condition objects. Each object has one method, `matches(event)`.
2. `route` parses the event once, asks each filter whether it matches, collects the queue names, and only then appends to the queues.

The key insight is that filters change rarely and events arrive constantly. All parsing and checking therefore belongs in `add_filter`. A bad filter fails when it is stored, where its author can see the error, and `matches` has no error cases left. Routing then has one failure point, the event parse, and it comes before any delivery.

**Java skeleton:** I have not compiled or run this code, because this machine has no Java runtime or Jackson library. It targets Java 17. It covers JSON expressions, the default queue and the dead-letter queue. It leaves out text expressions, first match and the index.

```java
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import java.util.function.Predicate;

public class EventRouter {
    /** A yes or no question about one event. This is the main extension point. */
    public interface Filter extends Predicate<JsonNode> {}

    private record Binding(Filter filter, String queue) {}

    private static final int MAX_DEPTH = 100;
    private static final ObjectMapper MAPPER = new ObjectMapper()
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
            .enable(DeserializationFeature.USE_BIG_DECIMAL_FOR_FLOATS);

    private final Map<String, Binding> bindings = new LinkedHashMap<>();  // keeps the order added
    private final Map<String, Deque<String>> queues = new HashMap<>();
    private final String defaultQueue;     // may be null
    private final String deadLetterQueue;  // may be null

    public EventRouter(String defaultQueue, String deadLetterQueue) {
        this.defaultQueue = defaultQueue;
        this.deadLetterQueue = deadLetterQueue;
        if (defaultQueue != null) createQueue(defaultQueue);
        if (deadLetterQueue != null) createQueue(deadLetterQueue);
    }

    public void addFilter(String id, String expression, String queue) {
        require(id != null && !id.isEmpty() && !bindings.containsKey(id), "bad or repeated id");
        require(queue != null && !queue.isEmpty(), "bad queue name");
        Filter filter = parse(read(expression), 1);  // may throw, so nothing has changed yet
        bindings.put(id, new Binding(filter, queue));
        createQueue(queue);
    }

    public void removeFilter(String id) {
        require(bindings.remove(id) != null, "unknown filter");
    }

    public List<String> route(String eventText) {
        JsonNode event;
        try {
            event = read(eventText);
            require(event.isObject(), "an event must be a JSON object");
        } catch (IllegalArgumentException bad) {
            if (deadLetterQueue == null || eventText == null) throw bad;
            return deliver(List.of(deadLetterQueue), eventText);
        }
        Set<String> targets = new LinkedHashSet<>();
        for (Binding b : bindings.values()) {
            if (!targets.contains(b.queue()) && b.filter().test(event)) targets.add(b.queue());
        }
        if (targets.isEmpty() && defaultQueue != null) targets.add(defaultQueue);
        return deliver(targets, eventText);
    }

    /** Returns the oldest waiting event, or null when the queue is empty. */
    public String receive(String queue) {
        require(queues.containsKey(queue), "unknown queue");
        return queues.get(queue).poll();
    }

    private void createQueue(String name) {
        require(!name.isEmpty(), "bad queue name");
        queues.computeIfAbsent(name, k -> new ArrayDeque<>());
    }

    private List<String> deliver(Collection<String> targets, String text) {
        for (String name : targets) queues.get(name).add(text);
        return List.copyOf(targets);
    }

    private static JsonNode read(String text) {
        require(text != null, "no input");
        try {
            return MAPPER.readTree(text);
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException("not JSON", e);
        }
    }

    private static void require(boolean ok, String message) {
        if (!ok) throw new IllegalArgumentException(message);
    }

    private static Filter parse(JsonNode node, int depth) {
        require(depth <= MAX_DEPTH, "expression is nested too deeply");
        if (node.size() == 1 && (node.has("and") || node.has("or"))) {
            boolean every = node.has("and");
            JsonNode children = node.get(every ? "and" : "or");
            require(children.isArray() && !children.isEmpty(), "needs a non-empty list");
            List<Filter> parts = new ArrayList<>();
            for (JsonNode child : children) parts.add(parse(child, depth + 1));
            return every ? e -> parts.stream().allMatch(p -> p.test(e))
                         : e -> parts.stream().anyMatch(p -> p.test(e));
        }
        if (node.size() == 1 && node.has("not")) {
            Filter inner = parse(node.get("not"), depth + 1);
            return e -> !inner.test(e);
        }
        require(node.size() == 3 && node.has("field") && node.has("op") && node.has("value"),
                "unknown filter node");
        return comparison(node.get("field"), node.get("op"), node.get("value"));
    }

    private static Filter comparison(JsonNode field, JsonNode operator, JsonNode want) {
        require(field.isTextual() && operator.isTextual(), "field and op must be strings");
        String[] path = field.asText().split("\\.", -1);
        require(!Arrays.asList(path).contains(""), "bad field path");
        String op = operator.asText();
        switch (op) {
            case "exists":
                require(want.isBoolean(), "exists needs true or false");
                return e -> !lookup(e, path).isMissingNode() == want.booleanValue();
            case "in":
                require(want.isArray() && !want.isEmpty(), "in needs a non-empty list");
                for (JsonNode item : want) require(scalar(item), "in needs scalar items");
                return e -> {
                    JsonNode got = lookup(e, path);
                    for (JsonNode item : want) if (same(got, item)) return true;
                    return false;
                };
            case "eq":
                require(scalar(want), "eq needs a scalar");
                return e -> same(lookup(e, path), want);
            case "ne":
                require(scalar(want), "ne needs a scalar");
                return e -> {
                    JsonNode got = lookup(e, path);
                    return !got.isMissingNode() && !same(got, want);
                };
            case "lt", "le", "gt", "ge":
                require(want.isNumber() || want.isTextual(), "ordering needs a number or a string");
                return e -> {
                    JsonNode got = lookup(e, path);
                    int sign;
                    if (got.isNumber() && want.isNumber()) {
                        sign = got.decimalValue().compareTo(want.decimalValue());
                    } else if (got.isTextual() && want.isTextual()) {
                        sign = got.asText().compareTo(want.asText());
                    } else {
                        return false;
                    }
                    return switch (op) {
                        case "lt" -> sign < 0;
                        case "le" -> sign <= 0;
                        case "gt" -> sign > 0;
                        default -> sign >= 0;
                    };
                };
            default:
                throw new IllegalArgumentException("unknown operator: " + op);
        }
    }

    private static JsonNode lookup(JsonNode node, String[] path) {
        for (String part : path) node = node.path(part);  // gives a missing node when absent
        return node;
    }

    private static boolean scalar(JsonNode v) {
        return v.isNumber() || v.isTextual() || v.isBoolean() || v.isNull();
    }

    private static boolean same(JsonNode a, JsonNode b) {
        if (a.isNumber() && b.isNumber()) return a.decimalValue().compareTo(b.decimalValue()) == 0;
        return scalar(a) && a.equals(b);
    }
}
```

The Java differs from the Python model in three known places. Java orders strings by UTF-16 code unit, so characters outside the Basic Multilingual Plane can sort differently. Java compares decimals exactly, while Python rounds them to floating point first. The Java also accepts a huge number such as `1e999` as an exact decimal, while the Python helper rejects it. The two libraries may also set different limits on number length and nesting depth.

In a 25 minute round, write `Filter`, `Binding`, `addFilter` and `route` first. Then add `eq`, one ordering operator and `and`. Say the other operators aloud and fill them in if time remains.

A field lookup returns a special marker when the field is absent. The marker must differ from Python's `None`, because a JSON null decodes to `None` and counts as present.

**Why it is optimal:** The event must be read to the end, because its last character can make it malformed. The service must also append to each of the $K$ target queues. So any solution needs $\Omega(L + K)$ time per event. The simple router adds one test per filter on top of that. Variant 3 removes most of those tests when filters demand exact values. I do not claim that it is optimal for every set of filters.

**Complexity:** Let $C$ be the total number of conditions in all filters and $p$ the longest field path.

| Operation | Time | Note |
|---|---|---|
| `add_filter` | $O(\text{expression length})$ | Parsing, checks and tree building. Variant 3 also collects the index keys, which can multiply this by the nesting depth |
| `route`, base | $O(L + C \cdot p)$ expected | It stops early inside `and` and `or` |
| `receive` | $O(1)$ | A deque pops from the left |
| Space | $O(E + \text{waiting events})$ | Queues share one string object per event |

These bounds treat a comparison of two scalars as constant time. Long string values add their length.

**Variants:**

1. **Text expressions:** A tokenizer splits the text into strings, symbols and words. A recursive descent parser has one method per precedence level: `either` for OR, `both` for AND and `unary` for NOT. It produces the same JSON tree as the base syntax, so the checks and the evaluation are shared. The JSON helper also reads the literals, and this handles string escapes for free. The depth limit keeps the recursion far below Python's default limit of 1000.
2. **One destination or a fallback:** `first_match_only` stops at the first match in insertion order. The default queue is used only when no filter matched.
3. **Very many filters:** Index each filter by a value that it demands.
   - A filter `customer == 7 AND amount >= 0` can match only when `customer` is 7. It is stored in a dictionary under (path, type, value).
   - An `in` test gives one key per item. An `and` needs the keys of only one part, so the code takes the part whose keys hold the fewest filters so far. An `or` needs the keys of all its parts.
   - If no such key set exists, as for a lone range test or a `not`, the filter goes to a list that is tested on every event.
   - `route` looks up each indexed path once, joins the ids that it finds, sorts them by insertion number and runs the full test on them. The index only skips filters that cannot match, so the results stay the same.
   - With $I$ indexed paths, $M$ candidate filters and $N$ ids read from the index, the routing cost is $O(L + I \cdot p + N + M \log M)$ plus the tests of the candidates. $N$ exceeds $M$ when an `or` filter is found under several keys. Suppose that all filters contain `type == "order"` and each one also names its own customer. Counting the filters already stored under each key moves nearly all of them to the customer key, so $M$ stays small. If a shared value is the only exact demand, then $M = F$ and the index does not help. A stronger choice for an `and` is the value that is rarest in real traffic.
   - The choice depends on what is stored at that moment. The router therefore remembers the keys of each filter, and `remove_filter` uses them.

4. **Dead-letter queue:** Catch the parse error in `route` and append the raw text to the chosen queue. No filter runs, so nothing else can have received the event. A value that is not a string still raises, because it is a mistake of the caller.

**Follow-ups:**

1. **Extension points:** New conditions plug in behind the one `matches` method. A composite filter (`and`, `or`, `not`) is itself a condition that holds other conditions, so the router never learns about it. A default queue takes valid events that match nothing, and it shows gaps in the filter set. A dead-letter queue takes events that cannot be parsed, so that someone can inspect and replay them. New destinations could replace the in-memory queue behind a small `send` interface.
2. **New operator:** Add one branch in `_build_test` that checks the operand, and one condition class or comparison. The router and the other operators do not change. "Starts with" would check that the operand is a string and that the field is a string. If operators arrive often, I would replace the branches with a registry from name to a pair of functions, one that checks and one that compares.
3. **Malformed input:** Reject a bad filter in `add_filter` with a message that names the bad node. A bad event will fail again on every retry, so I would move the raw text to a dead-letter queue (Variant 4), count it in a metric and continue. One bad event must not stop the pipeline.
4. **Concurrent changes:** Keep the filter set as an immutable snapshot. A writer takes a lock, builds a new snapshot and swaps one reference. Each `route` call reads the reference once and uses that version for the whole event, so readers need no lock on the filters. The output queues need to be thread-safe, for example `queue.Queue`. Strict event order also needs one routing thread, or one thread per ordering key.
5. **Slow queue:** Give each output its own bounded buffer and its own sender, so that a slow one does not block the others. When a buffer fills, the policy must be explicit: spill to durable storage, drop with a metric, or slow the producer. For at-least-once delivery, acknowledge the input event only after every target has stored it durably. A crash between two targets then causes a repeat, so consumers remove duplicates by event id.
6. **Arrays:** Choose the meaning first. I would use "any element matches", so `items.sku == "x"` is true when some item has that SKU. The lookup then returns a list of values. Two tests in an `and` may match different elements under this rule. A separate "same element" operator is needed when both must hold for one element.
7. **Testing:** I test each operator just below, at and just above its boundary. I test missing, null, wrong-type and nested fields. I compare random filters and random events with a direct interpreter, and I run both routers against the same expected results. I also check that a failed call leaves the queues unchanged.

**Pitfalls:**

- In Python `True == 1`, and `bool` is a subclass of `int`. Compare the type names first, or `1` matches `true`.
- Comparing a string with a number using `<` raises `TypeError`. One odd event would then stop the router.
- `ne` on a missing field needs a decision. Here it is false, and `not eq` is true.
- Appending to queues while still testing filters can leave a partial delivery if something fails midway.
- Two filters can share a queue. If you append once per matching filter, that queue gets the event twice. Collect the queue names without repeats first.
- Python's JSON parser accepts `NaN` and turns `1e999` into infinity. The helper here rejects both. Ask what the given helper does.
- `list.pop(0)` takes linear time, so use a deque for the queues.
- In Java, `readTree` accepts trailing text unless `FAIL_ON_TRAILING_TOKENS` is on, so check the helper.
- In Java, `JsonNode.equals` can treat `1` and `1.0` as different. Compare numbers by value.
- A half-finished class hierarchy does not compile. Keep the skeleton valid after each step.
- A text parser takes time to write. In a 25 minute round, propose JSON expressions and leave the text syntax as a follow-up.

**How to say it in the interview:**

1. "The only helper is a JSON parser, so I suggest that filters are JSON too. A filter is a field, an operator and a value, joined by and, or and not. Is that fine?"
2. "I will send an event to every matching queue, once per queue, and drop events with no match. Tell me if you want first match or a fallback queue."
3. "I parse and check each filter once, when it is added. Events are parsed once and tested against the prepared conditions."
4. "I write the Filter interface first, then the router. The router collects its targets before it delivers anything, so a bad event changes nothing."
5. "Now I trace an order of 250 from the US. It matches the first and second filters, so it goes to two queues. Then I check a missing field and an amount of exactly 100."
6. "The cost per event grows with the number of filters. If there are very many, I would index filters by an exact value that they demand and test only those candidates."
