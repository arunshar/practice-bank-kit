// C++17 version of z001, with the same ordering rules as solution.py.
#pragma once

#include <cstdint>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>

struct Detection {
    std::string unique_id;
    std::uint64_t risk_score;  // unsigned long is only 32 bits on Windows
    std::string data;
};

class DetectionStore {
public:
    void Put(Detection detection) {
        if (detection.unique_id.empty()) throw std::invalid_argument("empty unique_id");
        const Key key{detection.risk_score, ++version_};
        const std::string id = detection.unique_id;
        auto position = order_.emplace(key, std::make_unique<Detection>(std::move(detection))).first;
        auto found = by_id_.find(id);
        if (found == by_id_.end()) {
            by_id_.emplace(id, position);
        } else {
            order_.erase(found->second);
            found->second = position;
        }
    }

    // Returns a null pointer when the store is empty. The caller owns the result.
    std::unique_ptr<Detection> GetNext() {
        if (order_.empty()) return nullptr;
        auto first = order_.begin();
        std::unique_ptr<Detection> record = std::move(first->second);
        by_id_.erase(record->unique_id);
        order_.erase(first);
        return record;
    }

private:
    struct Key {
        std::uint64_t score;
        std::uint64_t version;
    };
    struct Urgent {
        // True when a must come out before b: higher score, then older version.
        bool operator()(const Key& a, const Key& b) const {
            if (a.score != b.score) return a.score > b.score;
            return a.version < b.version;
        }
    };
    using Order = std::map<Key, std::unique_ptr<Detection>, Urgent>;

    Order order_;
    std::unordered_map<std::string, Order::iterator> by_id_;
    std::uint64_t version_ = 0;
};
