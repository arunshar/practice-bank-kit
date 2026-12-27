// c003, class design version: a completed copy of the scaffold in question.md.
#pragma once

#include <cstddef>
#include <functional>
#include <memory>
#include <queue>
#include <stdexcept>
#include <unordered_set>
#include <utility>
#include <vector>

using Value = long long;
using Array = std::vector<Value>;
using ArrayPtr = std::shared_ptr<const Array>;

class Stream {
public:
    virtual ~Stream() = default;  // objects are deleted through a base pointer
    virtual bool hasNext() const = 0;
    virtual Value peek() const = 0;
    virtual Value next() = 0;
};
using StreamPtr = std::shared_ptr<Stream>;

class ArrayStream : public Stream {
public:
    // The pointer is taken by value and moved, so construction costs one count update.
    explicit ArrayStream(ArrayPtr data) : data_(std::move(data)) {
        if (!data_) throw std::invalid_argument("null array");
    }
    bool hasNext() const override { return position_ < data_->size(); }
    Value peek() const override {
        if (!hasNext()) throw std::out_of_range("the stream is exhausted");
        return (*data_)[position_];
    }
    Value next() override {
        const Value value = peek();
        ++position_;
        return value;
    }

private:
    ArrayPtr data_;
    std::size_t position_ = 0;
};

class MergedStream : public Stream {
public:
    explicit MergedStream(std::vector<StreamPtr> streams) : streams_(std::move(streams)) {
        std::unordered_set<const Stream*> seen;
        for (std::size_t i = 0; i < streams_.size(); ++i) {
            if (!streams_[i]) throw std::invalid_argument("null stream");
            if (!seen.insert(streams_[i].get()).second)
                throw std::invalid_argument("the same stream was passed twice");
            pushHead(i);
        }
    }
    bool hasNext() const override { return !heads_.empty(); }
    Value peek() const override {
        if (heads_.empty()) throw std::out_of_range("every stream is exhausted");
        return heads_.top().first;
    }
    Value next() override {
        const Value value = peek();
        const std::size_t i = heads_.top().second;
        heads_.pop();
        takeFrom(i);  // advances the source, so nothing else here may call next()
        if (streams_[i]->hasNext() && streams_[i]->peek() < value)
            throw std::invalid_argument("a stream is not in ascending order");
        pushHead(i);
        return value;
    }

private:
    using Head = std::pair<Value, std::size_t>;  // (value, stream index)

    // Supplied by the scaffold: it returns the head of stream i AND advances that stream.
    Value takeFrom(std::size_t i) { return streams_[i]->next(); }

    void pushHead(std::size_t i) {
        if (streams_[i]->hasNext()) heads_.emplace(streams_[i]->peek(), i);
    }

    std::vector<StreamPtr> streams_;
    // std::greater turns the default max-heap into a min-heap.
    std::priority_queue<Head, std::vector<Head>, std::greater<Head>> heads_;
};
