// c042: a binary search tree of distinct values in C++17.
#pragma once

#include <cstddef>
#include <functional>
#include <memory>
#include <utility>
#include <vector>

template <typename T, typename Less = std::less<T>>
class BinarySearchTree {
public:
    BinarySearchTree() = default;
    ~BinarySearchTree() { clear(); }

    // The tree owns its nodes. A copy would need a deep clone, so it is switched off.
    BinarySearchTree(const BinarySearchTree&) = delete;
    BinarySearchTree& operator=(const BinarySearchTree&) = delete;

    BinarySearchTree(BinarySearchTree&& other) noexcept
        : root_(std::move(other.root_)), size_(std::exchange(other.size_, 0)) {}
    BinarySearchTree& operator=(BinarySearchTree&& other) noexcept {
        if (this != &other) {
            clear();
            root_ = std::move(other.root_);
            size_ = std::exchange(other.size_, 0);
        }
        return *this;
    }

    // Returns true when the value was added, false when it was already present.
    bool insert(T value) {
        Link* link = find_link(value);
        if (*link) return false;
        *link = std::make_unique<Node>(std::move(value));
        ++size_;
        return true;
    }

    bool search(const T& value) const {
        const Node* node = root_.get();
        while (node) {
            if (less_(value, node->value)) node = node->left.get();
            else if (less_(node->value, value)) node = node->right.get();
            else return true;
        }
        return false;
    }

    // Returns true when the value was removed, false when it was not present.
    bool erase(const T& value) {
        Link* link = find_link(value);
        if (!*link) return false;
        if ((*link)->left && (*link)->right) {
            // Two children: move the next larger value up, then remove its old node.
            Node* target = link->get();
            link = &target->right;
            while ((*link)->left) link = &(*link)->left;
            target->value = std::move((*link)->value);
        }
        // Take the only child (or null) out first, so the old node dies without it.
        Link child = std::move((*link)->left ? (*link)->left : (*link)->right);
        *link = std::move(child);
        --size_;
        return true;
    }

    std::size_t size() const { return size_; }

    std::vector<T> to_vector() const {
        std::vector<T> result;
        std::vector<const Node*> waiting;
        const Node* node = root_.get();
        while (node || !waiting.empty()) {
            for (; node; node = node->left.get()) waiting.push_back(node);
            node = waiting.back();
            waiting.pop_back();
            result.push_back(node->value);
            node = node->right.get();
        }
        return result;
    }

    // Default destruction of nested unique_ptr is recursive and can overflow the call
    // stack on a deep tree. This loop rotates left children up until the root has none,
    // then drops the root. It needs no extra memory.
    void clear() noexcept {
        while (root_) {
            if (root_->left) {
                Link left = std::move(root_->left);
                root_->left = std::move(left->right);
                left->right = std::move(root_);
                root_ = std::move(left);
            } else {
                Link right = std::move(root_->right);
                root_ = std::move(right);
            }
        }
        size_ = 0;
    }

private:
    struct Node;
    using Link = std::unique_ptr<Node>;
    struct Node {
        explicit Node(T v) : value(std::move(v)) {}
        T value;
        Link left;
        Link right;
    };

    // Returns the link that holds the value, or the empty link where it belongs.
    Link* find_link(const T& value) {
        Link* link = &root_;
        while (*link) {
            if (less_(value, (*link)->value)) link = &(*link)->left;
            else if (less_((*link)->value, value)) link = &(*link)->right;
            else break;
        }
        return link;
    }

    Link root_;
    std::size_t size_ = 0;
    Less less_;
};
