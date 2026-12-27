// Limit order book for one symbol, C++17. Price-time priority.
// submit() matches first and rests the remainder. add() only rests (the no-matching version).
#pragma once

#include <algorithm>
#include <cstdint>
#include <iterator>
#include <list>
#include <map>
#include <optional>
#include <stdexcept>
#include <unordered_map>
#include <utility>
#include <vector>

enum class Side : std::uint8_t { Buy, Sell };
using Price = std::int64_t;  // integer ticks
using Qty = std::int64_t;
using OrderId = std::uint64_t;

struct Trade {
    OrderId maker, taker;
    Price price;
    Qty qty;
    bool operator==(const Trade& o) const {
        return maker == o.maker && taker == o.taker && price == o.price && qty == o.qty;
    }
};

class OrderBook {
    struct Order { OrderId id; Qty qty; };
    struct Level { std::list<Order> fifo; Qty volume = 0; };
    // Both sides sort ascending, so one iterator type serves both. The best ask is the
    // first level and the best bid is the last one. Each end is reached in O(1).
    using Levels = std::map<Price, Level>;
    struct Location { Side side; Levels::iterator level; std::list<Order>::iterator order; };

    Levels bids_, asks_;
    std::unordered_map<OrderId, Location> where_;

    Levels& levels(Side s) { return s == Side::Buy ? bids_ : asks_; }

    void check(Price price, Qty qty, OrderId id) const {
        if (price <= 0 || qty <= 0) throw std::invalid_argument("price and quantity must be positive");
        if (where_.count(id)) throw std::invalid_argument("order id is already resting");
    }
    void rest(Side side, Price price, Qty qty, OrderId id) {
        auto level = levels(side).try_emplace(price).first;
        level->second.fifo.push_back({id, qty});
        level->second.volume += qty;
        where_.emplace(id, Location{side, level, std::prev(level->second.fifo.end())});
    }

public:
    OrderBook() = default;
    OrderBook(const OrderBook&) = delete;  // a copy would keep iterators into the original
    OrderBook& operator=(const OrderBook&) = delete;

    void add(Side side, Price price, Qty qty, OrderId id) {
        check(price, qty, id);
        rest(side, price, qty, id);
    }

    std::vector<Trade> submit(Side side, Price price, Qty qty, OrderId id) {
        check(price, qty, id);
        std::vector<Trade> trades;
        Levels& other = levels(side == Side::Buy ? Side::Sell : Side::Buy);
        while (qty > 0 && !other.empty()) {
            auto best = side == Side::Buy ? other.begin() : std::prev(other.end());
            if (side == Side::Buy ? best->first > price : best->first < price) break;
            Level& level = best->second;
            while (qty > 0 && !level.fifo.empty()) {
                Order& maker = level.fifo.front();
                const Qty traded = std::min(qty, maker.qty);
                trades.push_back({maker.id, id, best->first, traded});
                qty -= traded;
                maker.qty -= traded;
                level.volume -= traded;
                if (maker.qty == 0) {
                    where_.erase(maker.id);
                    level.fifo.pop_front();
                }
            }
            if (level.fifo.empty()) other.erase(best);
        }
        if (qty > 0) rest(side, price, qty, id);
        return trades;
    }

    bool cancel(OrderId id) {
        auto it = where_.find(id);
        if (it == where_.end()) return false;
        const Location loc = it->second;
        Level& level = loc.level->second;
        level.volume -= loc.order->qty;
        level.fifo.erase(loc.order);
        if (level.fifo.empty()) levels(loc.side).erase(loc.level);
        where_.erase(it);
        return true;
    }

    std::optional<Price> best_bid() const {
        if (bids_.empty()) return std::nullopt;
        return bids_.rbegin()->first;
    }
    std::optional<Price> best_ask() const {
        if (asks_.empty()) return std::nullopt;
        return asks_.begin()->first;
    }
    std::pair<Qty, Qty> top_of_book_volume() const {
        return {bids_.empty() ? 0 : bids_.rbegin()->second.volume,
                asks_.empty() ? 0 : asks_.begin()->second.volume};
    }
};
