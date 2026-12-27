// c++ -std=c++17 -Wall -Wextra order_book_test.cpp -o "$TMPDIR/order_book_test" && "$TMPDIR/order_book_test"
#include "order_book.hpp"

#include <iostream>
#include <random>

static int failures = 0;
#define CHECK(x) do { if (!(x)) { ++failures; std::cerr << "line " << __LINE__ << ": " #x "\n"; } } while (0)

struct Row { Side side; Price price; Qty qty; OrderId id; };

// Reference model: one flat vector in arrival order.
struct Flat {
    std::vector<Row> rows;
    std::optional<Price> best(Side s) const {
        std::optional<Price> b;
        for (const Row& r : rows)
            if (r.side == s && (!b || (s == Side::Buy ? r.price > *b : r.price < *b))) b = r.price;
        return b;
    }
    Qty volume(Side s) const {
        const auto b = best(s);
        Qty v = 0;
        for (const Row& r : rows) if (r.side == s && b && r.price == *b) v += r.qty;
        return v;
    }
    bool cancel(OrderId id) {
        for (auto it = rows.begin(); it != rows.end(); ++it)
            if (it->id == id) { rows.erase(it); return true; }
        return false;
    }
    std::vector<Trade> submit(Side s, Price p, Qty q, OrderId id) {
        std::vector<Trade> out;
        const Side o = s == Side::Buy ? Side::Sell : Side::Buy;
        while (q > 0) {
            const auto b = best(o);
            if (!b || (s == Side::Buy ? *b > p : *b < p)) break;
            for (auto it = rows.begin(); it != rows.end(); ++it) {
                if (it->side != o || it->price != *b) continue;
                const Qty t = std::min(q, it->qty);
                out.push_back({it->id, id, *b, t});
                q -= t;
                it->qty -= t;
                if (it->qty == 0) rows.erase(it);
                break;
            }
        }
        if (q > 0) rows.push_back({s, p, q, id});
        return out;
    }
};

template <class F> bool throws(F f) {
    try { f(); } catch (const std::invalid_argument&) { return true; }
    return false;
}

int main() {
    {   // Example 1, the resting book
        OrderBook b;
        CHECK(!b.best_bid() && !b.best_ask() && !b.cancel(1));
        b.add(Side::Buy, 100, 10, 1);
        b.add(Side::Buy, 101, 5, 2);
        b.add(Side::Buy, 101, 7, 3);
        b.add(Side::Sell, 103, 4, 4);
        b.add(Side::Sell, 105, 9, 5);
        CHECK(b.best_bid() == 101 && b.best_ask() == 103);
        CHECK(b.top_of_book_volume() == std::make_pair(Qty{12}, Qty{4}));
        CHECK(b.cancel(2) && b.cancel(3) && !b.cancel(3));
        CHECK(b.best_bid() == 100);
        CHECK(throws([&] { b.add(Side::Buy, 100, 1, 1); }));
        CHECK(throws([&] { b.add(Side::Buy, 0, 1, 9); }));
        CHECK(throws([&] { b.submit(Side::Buy, 100, 0, 9); }));
        b.add(Side::Buy, 104, 1, 6);  // add() never trades, so the book is crossed
        CHECK(b.best_bid() == 104 && b.best_ask() == 103);
    }
    {   // Example 2, matching
        OrderBook b;
        b.submit(Side::Sell, 101, 5, 1);
        b.submit(Side::Sell, 100, 4, 2);
        b.submit(Side::Sell, 100, 6, 3);
        CHECK((b.submit(Side::Buy, 100, 7, 4) == std::vector<Trade>{{2, 4, 100, 4}, {3, 4, 100, 3}}));
        CHECK((b.submit(Side::Buy, 102, 10, 5) == std::vector<Trade>{{3, 5, 100, 3}, {1, 5, 101, 5}}));
        CHECK(b.best_bid() == 102 && !b.best_ask());
        CHECK(b.top_of_book_volume() == std::make_pair(Qty{2}, Qty{0}));
    }
    std::mt19937 rng(4);
    for (int trial = 0; trial < 200; ++trial) {
        OrderBook b;
        Flat m;
        const int width = trial % 3 == 0 ? 1 : 10;
        for (OrderId id = 0; id < 150; ++id) {
            const Side s = rng() % 2 ? Side::Buy : Side::Sell;
            const Price p = 1 + static_cast<Price>(rng() % width);
            const Qty q = 1 + static_cast<Qty>(rng() % 20);
            CHECK(b.submit(s, p, q, id) == m.submit(s, p, q, id));
            const OrderId gone = rng() % (id + 1);
            if (rng() % 3 == 0) CHECK(b.cancel(gone) == m.cancel(gone));
            CHECK(b.best_bid() == m.best(Side::Buy) && b.best_ask() == m.best(Side::Sell));
            CHECK(b.top_of_book_volume() == std::make_pair(m.volume(Side::Buy), m.volume(Side::Sell)));
        }
    }
    std::cout << (failures ? "FAILED\n" : "all C++ checks passed\n");
    return failures != 0;
}
