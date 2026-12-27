# c007: Best bid and ask per exchange and across all exchanges

The source gives only the shape of the input, so there is no source example to check. The examples in `question.md` were written for this bank, and the code matches all of them.

**Clarifying questions:**

- Does each tuple add a resting order, replace the total at that price, or cancel something? I assume that it adds, and that a negative quantity takes shares away.
- What should I return when one side is empty, or when the exchange is unknown? I return `None` for each missing price.
- Are prices integers in cents or floats? I use integers, because a price is a lookup key and must compare exactly.
- How many exchanges and price levels are there, and how do the update and query rates compare? The answer decides how much work I move from the query to the update.
- Can the overall bid be at or above the overall ask? I report the prices as they are and do not match orders.
- Is this one stock and one thread? I assume that it is.

**Brute force:** Keep one dictionary from (exchange, side, price) to quantity. Each query scans every entry and takes the maximum bid and the minimum ask. An update costs $O(1)$ on average. A query costs $O(N)$, where $N$ is the number of live levels on all exchanges. This is too slow when queries are as frequent as updates.

**Optimal approach:** Each side of each exchange needs two things. It needs the exact quantity at a price, and it needs the best price. A dictionary gives the first, and a heap gives the second.

The key insight is that the whole market is just one more book. I keep an extra pair of ladders whose quantity at a price is the sum over all exchanges. Every update goes to the ladder of its exchange and to the market ladder. A shared price then stays in the market ladder until the last exchange leaves it, and no special tie logic is needed.

A standard heap cannot delete from the middle. When a level reaches zero, I delete it from the dictionary and leave its entry in the heap. Then I pop entries from the top of the heap while their price is missing from the dictionary. This is called lazy deletion. After every update the top of the heap is a live price, so a query only reads it.

A level far from the best can appear and vanish many times and leave many dead entries. When the heap has more than twice as many entries as live levels, plus 16, I rebuild it from the dictionary. That check runs after each removal.

In C++ I would use `std::map` for each side and erase the level at zero. The source suggests this baseline together with a cached top for each exchange, so that the overall query scans $E$ exchanges. Python has no sorted map in its standard library, so the heap plus dictionary takes that place.

**Why it is optimal:**

- **Queries:** Both take $O(1)$ expected time, and no query can take less than constant time.
- **Updates:** Suppose that prices can only be compared. Add $n$ distinct prices in any order. Then repeat $n$ times: read the best price and remove its level. The reads list the prices in sorted order, and sorting by comparisons needs $\Omega(n \log n)$ comparisons in the worst case. The sequence has $3n$ operations, so some operation costs $\Omega(\log n)$ amortized. Queries here cost $O(1)$, so updates must pay it, and $O(\log L)$ matches that bound.
- **Limit of the argument:** The bound does not cover designs that use a price as an array index. If all prices lie in a small known range, an array of ticks can do better in practice.

**Complexity:** Let $L$ be the number of live levels on one side of the whole market, and let $E$ be the number of exchanges.

| Operation | Time |
|---|---|
| `add`, `set_level` | $O(\log L)$ amortized |
| `get_exchange_bbo`, `get_nbbo`, `get_quantity` | $O(1)$ expected |
| Space | $O(N + E)$ for $N$ live levels |

Each heap entry is pushed once and popped at most once, which gives the amortized update cost. A rebuild costs time linear in the number of dead entries it removes, up to a constant, so the pushes that created those entries pay for it. One single update can still be slow when it clears many dead entries. The rebuild check runs after each removal, so a heap never holds more than $2L + 16$ entries for $L$ live levels.

**Variants:**

1. **Intern `add`:** The constructor calls `add` for each tuple, so the list version and the streaming version share one path. Every change reaches the market ladder in the same call. The overall answer therefore cannot keep an old best price of an exchange.
2. **Replacement feed:** `set_level` reads the old total and applies the difference. The market ladder needs the difference, because it holds a sum over exchanges.

The C++ baseline with a scan over exchanges is below. It was compiled with `c++ -std=c++17 -Wall -Wextra` and run on Examples 1 and 2. It assumes valid arguments, apart from the check for removing too much.

```cpp
#include <algorithm>
#include <cstdint>
#include <functional>
#include <map>
#include <optional>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>

enum class Side { Bid, Ask };
using Price = std::int64_t;
using Quantity = std::int64_t;
using Quote = std::pair<std::optional<Price>, std::optional<Price>>;

class MultiExchangeBook {
    struct Book {
        std::map<Price, Quantity, std::greater<Price>> bids;  // highest first
        std::map<Price, Quantity> asks;                       // lowest first
    };
    std::unordered_map<std::string, Book> books_;

    template <class Levels>
    static void change(Levels& levels, Price price, Quantity delta) {
        auto it = levels.find(price);
        const Quantity total = (it == levels.end() ? 0 : it->second) + delta;
        if (total < 0) throw std::invalid_argument("removes too much");
        if (total > 0) levels[price] = total;
        else if (it != levels.end()) levels.erase(it);  // no empty levels
    }
    template <class Levels>
    static std::optional<Price> best(const Levels& levels) {
        if (levels.empty()) return std::nullopt;
        return levels.begin()->first;
    }

public:
    void add(const std::string& exchange, Price price, Quantity quantity, Side side) {
        Book& book = books_[exchange];
        if (side == Side::Bid) change(book.bids, price, quantity);
        else change(book.asks, price, quantity);
    }
    Quote exchange_bbo(const std::string& exchange) const {
        auto it = books_.find(exchange);
        if (it == books_.end()) return {};
        return {best(it->second.bids), best(it->second.asks)};
    }
    Quote nbbo() const {  // one step per exchange
        Quote result;
        for (const auto& entry : books_) {
            const auto bid = best(entry.second.bids);
            const auto ask = best(entry.second.asks);
            if (bid) result.first = std::max(result.first.value_or(*bid), *bid);
            if (ask) result.second = std::min(result.second.value_or(*ask), *ask);
        }
        return result;
    }
};
```

**Follow-ups:**

1. **Quantity reaches zero:** The level must be erased from the exchange and from the market total in the same update. If it stays, the best price can point at a level where nobody will trade, and both queries report a false quote. Erasing also limits memory. In the heap design the dictionary entry goes at once, and the heap entry goes when it reaches the top or at the next rebuild. In C++ I erase the map node, and `begin()` then gives the next level.
2. **Meaning of NBBO:** NBBO stands for national best bid and offer. It is the highest displayed bid and the lowest displayed offer for a US stock across the national exchanges and other reporting venues. The rules behind it are in Regulation NMS. Each exchange sends its best quotes to a consolidated feed run by a securities information processor, and that feed publishes the NBBO. The order protection rule generally stops a venue from trading at a price worse than a protected quote elsewhere. Trading firms often compute their own version from direct exchange feeds, because the consolidated feed arrives later. This class is a simplified model, because the official NBBO also has rules about quote size and eligibility. I would check the current rules before I build a real one.
3. **Frequent updates and queries:** I first ask for the ratio and the number of exchanges. The market ladder makes the overall query $O(1)$, but every update pays for a second ladder. The other choice is to cache the top of each exchange and scan the $E$ tops. With a few dozen exchanges that scan is short and sits in contiguous memory, and an update that leaves the top unchanged does not touch the cache. I would measure both on recorded data. For very low latency I would use an array indexed by tick near the best price, avoid memory allocation, and give each stock to one thread.
4. **New, replace and cancel:** I would add an order id and a dictionary from id to (exchange, side, price, remaining quantity). A new order adds its quantity. A cancel looks up the id and subtracts what remains. A replacement is a cancel followed by a new order, and both happen before any query sees the book. The ladders do not change, because they only see quantity differences.
5. **Bid at or above ask:** When the two are equal the market is called locked, and when the bid is higher it is called crossed. Across exchanges this can happen for a short time because feeds arrive with different delays. This class only reports quotes, so it returns both prices. A caller can test `bid >= ask` and treat the quote as unreliable. Inside one exchange a lasting cross usually points to a missed message, because the exchange would have matched those orders.
6. **Lost exchange:** I would walk through the levels of that exchange, subtract each quantity from the market ladder, and drop its book. For $K$ levels this costs $O(K \log L)$ amortized. With the scan design I only mark the exchange as inactive and skip it, which costs $O(1)$. After it reconnects I load a fresh snapshot before I count its quotes again.

**Pitfalls:**

- Some solutions store only the best price and update it with `max`. They cannot find the next price when the best level empties.
- The overall answer goes stale if it is cached and not refreshed after a removal.
- If two exchanges share the best price, removing one of them must not remove the price from the overall answer.
- Python's `heapq` returns the minimum, so bids must be negated on the way in and on the way out.
- A best price of `None` needs an explicit check. Comparing `None` with a number raises an error in Python.
- A check for "too much removed" must run before any change. Otherwise a failed call leaves the exchange and the market out of step.
- Float prices make bad keys, because `0.1 + 0.2` is not equal to `0.3`.

**How to say it in the interview:**

1. "Let me confirm the model first. Each tuple adds quantity at a price, a negative quantity removes it, and I return None for an empty side."
2. "The simple version scans every level on each query. That is correct, but it is slow when queries are frequent."
3. "For each exchange and side I keep a dictionary from price to quantity and a heap for the best price. In C++ this would be a std::map."
4. "I treat the whole market as one more book that sums quantity over exchanges. Then the overall quote is also a single read, and ties need no special case."
5. "When a level reaches zero I delete it from the dictionary, and I pop dead prices from the top of the heap. Let me trace one removal of the best bid."
6. "Updates are logarithmic amortized and queries are constant. With only a few exchanges, scanning cached tops is also reasonable, and I would measure both."
