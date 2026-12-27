// c026: sort more integers than memory can hold. C++17, header only.
#pragma once

#include <algorithm>
#include <cstddef>
#include <filesystem>
#include <fstream>
#include <functional>
#include <queue>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace extsort {

using Value = long long;

// Simulation: the runs stay in vectors that stand in for files.
inline std::vector<Value> sortWithLimit(const std::vector<Value>& values, std::size_t m) {
    if (m < 1) throw std::invalid_argument("m must be at least 1");
    std::vector<std::vector<Value>> runs;
    for (std::size_t start = 0; start < values.size();) {
        const std::size_t length = std::min(m, values.size() - start);  // no overflow for huge m
        const auto first = values.begin() + static_cast<std::ptrdiff_t>(start);
        runs.emplace_back(first, first + static_cast<std::ptrdiff_t>(length));
        std::sort(runs.back().begin(), runs.back().end());
        start += length;
    }
    using Entry = std::tuple<Value, std::size_t, std::size_t>;  // value, run, position
    // std::priority_queue is a max-heap by default, so std::greater turns it around.
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> heap;
    for (std::size_t r = 0; r < runs.size(); ++r) heap.emplace(runs[r][0], r, 0);
    std::vector<Value> result;
    result.reserve(values.size());
    while (!heap.empty()) {
        const auto [value, r, position] = heap.top();
        heap.pop();
        result.push_back(value);
        if (position + 1 < runs[r].size()) heap.emplace(runs[r][position + 1], r, position + 1);
    }
    return result;
}

namespace fs = std::filesystem;

namespace detail {

// Deletes the work folder on every exit path, including exceptions.
struct WorkFolder {
    fs::path path;
    explicit WorkFolder(fs::path p) : path(std::move(p)) {
        if (!fs::create_directory(path)) throw std::runtime_error("work folder already exists");
    }
    ~WorkFolder() {
        std::error_code ignored;
        fs::remove_all(path, ignored);
    }
    WorkFolder(const WorkFolder&) = delete;
    WorkFolder& operator=(const WorkFolder&) = delete;
};

inline fs::path runPath(const fs::path& work, int level, std::size_t index) {
    return work / (std::to_string(level) + "." + std::to_string(index));
}

// Reads the next integer. Returns false at a clean end and throws on bad text.
inline bool readValue(std::ifstream& in, Value& value) {
    in >> std::ws;  // skip spaces first, so that a clean end differs from bad text
    if (in.eof()) return false;
    if (in >> value) return true;
    throw std::invalid_argument("not an integer");
}

inline void closeOutput(std::ofstream& out) {
    out.close();
    if (!out) throw std::runtime_error("write failed");  // a full disk shows up here
}

inline void writeRun(const fs::path& path, std::vector<Value>& chunk) {
    std::sort(chunk.begin(), chunk.end());
    std::ofstream out(path);
    for (Value value : chunk) out << value << '\n';
    closeOutput(out);
}

inline void mergeFiles(const std::vector<fs::path>& paths, const fs::path& target) {
    std::vector<std::ifstream> files;
    files.reserve(paths.size());
    using Entry = std::pair<Value, std::size_t>;  // value, file index
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> heap;
    for (const auto& path : paths) {
        files.emplace_back(path);
        if (!files.back()) throw std::runtime_error("cannot open a run");
        Value value;
        if (readValue(files.back(), value)) heap.emplace(value, files.size() - 1);
    }
    std::ofstream out(target);
    while (!heap.empty()) {
        const auto [value, index] = heap.top();
        heap.pop();
        out << value << '\n';
        Value following;
        if (readValue(files[index], following)) heap.emplace(following, index);
    }
    closeOutput(out);
}

}  // namespace detail

// Sorts whitespace-separated integers from inPath into outPath, one per line.
inline void sortFile(const fs::path& inPath, const fs::path& outPath, std::size_t m,
                     std::size_t maxOpen = 16) {
    if (m < 2) throw std::invalid_argument("m must be at least 2");
    if (maxOpen < 3) throw std::invalid_argument("maxOpen must be at least 3");
    const std::size_t fanIn = std::min(m, maxOpen - 1);  // one open file is the output
    fs::path folder = outPath;
    folder += ".work";
    const detail::WorkFolder work(folder);

    std::size_t count = 0;
    {
        std::ifstream in(inPath);
        if (!in) throw std::runtime_error("cannot open the input");
        std::vector<Value> chunk;
        Value value;
        while (detail::readValue(in, value)) {
            chunk.push_back(value);
            if (chunk.size() == m) {
                detail::writeRun(detail::runPath(work.path, 0, count++), chunk);
                chunk.clear();
            }
        }
        if (!chunk.empty() || count == 0) {
            detail::writeRun(detail::runPath(work.path, 0, count++), chunk);
        }
    }

    int level = 0;
    for (; count > 1; ++level) {
        std::size_t merged = 0;
        for (std::size_t start = 0; start < count; start += fanIn, ++merged) {
            std::vector<fs::path> group;
            for (std::size_t i = start; i < std::min(start + fanIn, count); ++i) {
                group.push_back(detail::runPath(work.path, level, i));
            }
            const fs::path target = detail::runPath(work.path, level + 1, merged);
            if (group.size() == 1) {
                fs::rename(group[0], target);
            } else {
                detail::mergeFiles(group, target);
                for (const auto& path : group) fs::remove(path);
            }
        }
        count = merged;
    }
    fs::rename(detail::runPath(work.path, level, 0), outPath);
}

}  // namespace extsort
