// C++17 version of the sample-to-event conversion, with the signatures that the source shows.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <stdexcept>
#include <string>
#include <vector>

struct Sample {
    double ts;
    std::vector<std::string> stack;  // outermost to innermost
};

struct Event {
    std::string kind;  // "start" or "end"
    double ts;
    std::string name;
};

inline bool operator==(const Event& a, const Event& b) {
    return a.kind == b.kind && a.ts == b.ts && a.name == b.name;
}

// Reports a frame only after it held its position in N samples in a row.
// The start event carries the time of the first of those samples.
inline std::vector<Event> convertSamplesToDebouncedEvents(const std::vector<Sample>& samples, int N) {
    if (N < 1) throw std::invalid_argument("N must be at least 1");
    struct Frame {
        std::string name;
        std::size_t bornIndex;
        double bornTs;
    };
    std::vector<Event> events;
    std::vector<Frame> frames;
    std::size_t reported = 0;  // frames[0..reported) already have a start event
    const std::size_t needed = static_cast<std::size_t>(N);

    for (std::size_t i = 0; i < samples.size(); ++i) {
        const Sample& now = samples[i];
        if (!std::isfinite(now.ts) || (i > 0 && now.ts <= samples[i - 1].ts))
            throw std::invalid_argument("timestamps must be finite and strictly increase");

        std::size_t kept = 0;
        const std::size_t limit = std::min(frames.size(), now.stack.size());
        while (kept < limit && frames[kept].name == now.stack[kept]) ++kept;

        while (reported > kept) {
            --reported;
            events.push_back({"end", now.ts, frames[reported].name});
        }
        frames.erase(frames.begin() + static_cast<std::ptrdiff_t>(kept), frames.end());
        for (std::size_t d = kept; d < now.stack.size(); ++d) {
            if (now.stack[d].empty()) throw std::invalid_argument("empty frame name");
            frames.push_back({now.stack[d], i, now.ts});
        }
        while (reported < frames.size() && i - frames[reported].bornIndex + 1 >= needed) {
            events.push_back({"start", frames[reported].bornTs, frames[reported].name});
            ++reported;
        }
    }
    return events;
}

// With N = 1 every frame is reported at once, so this is the plain conversion.
inline std::vector<Event> convertSamplesToEvents(const std::vector<Sample>& samples) {
    return convertSamplesToDebouncedEvents(samples, 1);
}
