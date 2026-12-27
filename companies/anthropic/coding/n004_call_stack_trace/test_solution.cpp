// Build and run in a temporary folder:
//   c++ -std=c++17 -Wall -Wextra test_solution.cpp -o "$TMPDIR/n004" && "$TMPDIR/n004"
#include "solution.hpp"

#include <iostream>

static int failures = 0;

static void check(bool ok, const char* label) {
    if (!ok) ++failures;
    std::cout << (ok ? "ok    " : "FAIL  ") << label << "\n";
}

template <class F>
static bool throws(F f) {
    try {
        f();
    } catch (const std::invalid_argument&) {
        return true;
    }
    return false;
}

int main() {
    using Events = std::vector<Event>;
    check(convertSamplesToEvents({}).empty(), "no samples");
    check(convertSamplesToEvents({{1, {"main"}}, {2, {"main", "a", "b"}}, {3, {"main", "a", "c"}}, {4, {"main"}}}) ==
              Events{{"start", 1, "main"}, {"start", 2, "a"}, {"start", 2, "b"}, {"end", 3, "b"},
                     {"start", 3, "c"}, {"end", 4, "c"}, {"end", 4, "a"}},
          "example 4");
    check(convertSamplesToEvents({{1, {"f"}}, {2, {"f", "f", "f"}}, {3, {"f", "f"}}}) ==
              Events{{"start", 1, "f"}, {"start", 2, "f"}, {"start", 2, "f"}, {"end", 3, "f"}},
          "example 5, recursion");
    check(convertSamplesToDebouncedEvents({{1, {"a", "b"}}, {2, {"a", "b", "c"}}}, 2) ==
              Events{{"start", 1, "a"}, {"start", 1, "b"}},
          "example 6, kept parents");
    check(convertSamplesToDebouncedEvents({{1, {"a", "b"}}, {2, {"c", "b", "a"}}}, 2).empty(),
          "example 7, reset");
    const std::vector<Sample> gap{{1, {"m", "x"}}, {2, {"m", "x"}}, {3, {"m"}}, {4, {"m", "x"}}, {5, {"m", "x"}}};
    check(convertSamplesToDebouncedEvents(gap, 3) == Events{{"start", 1, "m"}}, "example 8, N = 3");
    check(convertSamplesToDebouncedEvents(gap, 2) ==
              Events{{"start", 1, "m"}, {"start", 1, "x"}, {"end", 3, "x"}, {"start", 4, "x"}},
          "example 8, N = 2");
    check(throws([] { convertSamplesToDebouncedEvents({}, 0); }), "N = 0 is refused");
    check(throws([] { convertSamplesToEvents({{1, {"a"}}, {1, {"a"}}}); }), "equal timestamps are refused");
    std::cout << (failures ? "FAILED\n" : "all passed\n");
    return failures ? 1 : 0;
}
