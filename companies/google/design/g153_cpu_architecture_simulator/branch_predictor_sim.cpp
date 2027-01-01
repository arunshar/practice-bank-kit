// g153: a small trace-driven branch-predictor simulator with fixed traces.
// Build and run from this folder:
//   clang++ -std=c++17 -O2 -Wall -Wextra branch_predictor_sim.cpp -o /tmp/bp && /tmp/bp
// The program checks its own results with CHECK and returns 1 when a check fails.

#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

struct BranchRecord {
  uint64_t pc;
  bool taken;
  uint32_t instructions;  // instructions since the previous branch, this branch included
};

// Everything that the later steps need is copied at prediction time. The module
// never reads the table index again from history that has moved on since then.
struct Prediction {
  bool taken;
  uint32_t index;
  uint64_t history_before;
};

class BranchPredictor {
 public:
  virtual ~BranchPredictor() = default;
  virtual Prediction predict(uint64_t pc) const = 0;        // reads state, changes nothing
  virtual void push_history(bool) {}                        // one more outcome in the history
  virtual void restore_history(uint64_t) {}                 // after a wrong prediction
  virtual void train(const Prediction&, bool /*taken*/) {}  // when the branch resolves
  virtual uint64_t storage_bits() const = 0;
};

class AlwaysTaken final : public BranchPredictor {
 public:
  Prediction predict(uint64_t) const override { return {true, 0, 0}; }
  uint64_t storage_bits() const override { return 0; }
};

// Two-bit counters indexed by pc XOR global history. With zero history bits this
// is the plain bimodal predictor.
class Gshare final : public BranchPredictor {
 public:
  Gshare(unsigned index_bits, unsigned history_bits)
      : index_bits_(index_bits), history_bits_(history_bits) {
    if (index_bits < 1 || index_bits > 24 || history_bits > index_bits)
      throw std::invalid_argument("need 1 <= index_bits <= 24 and history_bits <= index_bits");
    counters_.assign(size_t{1} << index_bits, 2);  // 2 means weakly taken
  }
  Prediction predict(uint64_t pc) const override {
    const uint64_t mask = counters_.size() - 1;
    const auto index = static_cast<uint32_t>(((pc >> 2) ^ history_) & mask);
    return {counters_[index] >= 2, index, history_};
  }
  void push_history(bool taken) override {
    history_ = ((history_ << 1) | (taken ? 1 : 0)) & ((uint64_t{1} << history_bits_) - 1);
  }
  void restore_history(uint64_t before) override { history_ = before; }
  void train(const Prediction& p, bool taken) override {
    uint8_t& c = counters_[p.index];
    if (taken && c < 3) ++c;
    if (!taken && c > 0) --c;
  }
  uint64_t storage_bits() const override { return (uint64_t{2} << index_bits_) + history_bits_; }

 private:
  unsigned index_bits_, history_bits_;
  uint64_t history_ = 0;
  std::vector<uint8_t> counters_;
};

enum class HistoryUpdate { kAtFetch, kAtResolve };

struct Config {
  size_t unresolved_limit;  // branches that may wait for their outcome; 0 resolves at once
  HistoryUpdate history;
};

struct Result {
  uint64_t branches = 0, mispredicts = 0, instructions = 0;
  double accuracy() const {
    return branches ? 1.0 - static_cast<double>(mispredicts) / static_cast<double>(branches) : 0.0;
  }
  double mpki() const {
    return instructions ? 1000.0 * static_cast<double>(mispredicts) / static_cast<double>(instructions) : 0.0;
  }
};

// A trace holds only the correct path. After a wrong prediction the model therefore
// fetches nothing until that branch resolves, and the real cost is added later as a
// penalty. Wrong-path effects on the predictor are not modeled.
Result simulate(const std::vector<BranchRecord>& trace, BranchPredictor& bp, const Config& cfg) {
  struct Waiting { Prediction p; bool taken; };
  std::deque<Waiting> waiting;
  Result r;
  auto resolve_oldest = [&] {
    const Waiting w = waiting.front();
    waiting.pop_front();
    bp.train(w.p, w.taken);
    if (cfg.history == HistoryUpdate::kAtResolve) bp.push_history(w.taken);
  };
  for (const BranchRecord& b : trace) {
    const Prediction p = bp.predict(b.pc);
    if (cfg.history == HistoryUpdate::kAtFetch) bp.push_history(p.taken);
    waiting.push_back({p, b.taken});
    ++r.branches;
    r.instructions += b.instructions;
    if (p.taken != b.taken) {
      ++r.mispredicts;
      while (!waiting.empty()) resolve_oldest();
      if (cfg.history == HistoryUpdate::kAtFetch) {
        bp.restore_history(p.history_before);
        bp.push_history(b.taken);
      }
    }
    while (waiting.size() > cfg.unresolved_limit) resolve_oldest();
  }
  while (!waiting.empty()) resolve_oldest();
  return r;
}

// ------------------------------------------------------------------ fixed traces

// One loop branch that is taken `trips - 1` times and then falls through.
std::vector<BranchRecord> loop_trace(int rounds, int trips) {
  std::vector<BranchRecord> t;
  for (int r = 0; r < rounds; ++r)
    for (int i = 0; i < trips; ++i) t.push_back({0x1000, i + 1 < trips, 5});
  return t;
}

// Branch A is pseudo-random with a fixed seed. Branch B always goes the same way as A.
std::vector<BranchRecord> copy_trace(int pairs) {
  std::vector<BranchRecord> t;
  uint32_t x = 2463534242u;  // xorshift32, so every machine gets the same trace
  for (int i = 0; i < pairs; ++i) {
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    const bool a = (x >> 16) & 1;
    t.push_back({0x2000, a, 5});
    t.push_back({0x2040, a, 5});
  }
  return t;
}

// ------------------------------------------------------------------------ checks

int failures = 0;
#define CHECK(cond) \
  do { if (!(cond)) { std::printf("FAILED line %d: %s\n", __LINE__, #cond); ++failures; } } while (0)

Result run(const std::vector<BranchRecord>& t, const std::string& kind, size_t limit, HistoryUpdate h) {
  std::unique_ptr<BranchPredictor> bp;
  if (kind == "always") bp = std::make_unique<AlwaysTaken>();
  if (kind == "bimodal") bp = std::make_unique<Gshare>(12, 0);
  if (kind == "gshare") bp = std::make_unique<Gshare>(12, 12);
  return simulate(t, *bp, {limit, h});
}

int main() {
  const auto fetch = HistoryUpdate::kAtFetch, late = HistoryUpdate::kAtResolve;
  const auto loop = loop_trace(10000, 10);
  const auto copy = copy_trace(50000);

  struct Row { const char* trace; const std::vector<BranchRecord>* t; const char* kind; size_t limit; HistoryUpdate h; };
  const Row rows[] = {
      {"loop", &loop, "always", 0, fetch},  {"loop", &loop, "bimodal", 0, fetch},
      {"loop", &loop, "gshare", 0, fetch},  {"loop", &loop, "gshare", 16, fetch},
      {"loop", &loop, "gshare", 16, late},  {"copy", &copy, "always", 0, fetch},
      {"copy", &copy, "bimodal", 0, fetch}, {"copy", &copy, "gshare", 0, fetch},
      {"copy", &copy, "gshare", 16, fetch}, {"copy", &copy, "gshare", 16, late},
  };
  std::printf("%-6s %-8s %-11s %-8s %9s %9s %8s\n", "trace", "kind", "unresolved", "history", "branches", "accuracy", "MPKI");
  for (const Row& w : rows) {
    const Result r = run(*w.t, w.kind, w.limit, w.h);
    std::printf("%-6s %-8s %-11zu %-8s %9llu %8.2f%% %8.2f\n", w.trace, w.kind, w.limit,
                w.h == fetch ? "fetch" : "resolve", static_cast<unsigned long long>(r.branches),
                100 * r.accuracy(), r.mpki());
    const Result again = run(*w.t, w.kind, w.limit, w.h);
    CHECK(again.mispredicts == r.mispredicts);  // the same input gives the same result
  }

  // Values that can be worked out by hand.
  CHECK(run(loop, "always", 0, fetch).mispredicts == 10000);   // one exit per round
  CHECK(run(loop, "bimodal", 0, fetch).mispredicts == 10000);  // the counter never drops below 2
  CHECK(run({}, "gshare", 4, fetch).branches == 0);
  CHECK(run({}, "gshare", 4, fetch).accuracy() == 0.0);
  CHECK(run({{0x10, false, 1}}, "gshare", 4, fetch).mispredicts == 1);  // counters start at taken
  CHECK(Gshare(14, 14).storage_bits() == 2 * 16384 + 14);
  // B is a copy of A, so history that holds A makes B nearly perfect.
  CHECK(run(copy, "gshare", 0, fetch).accuracy() > 0.70);
  // With late updates B cannot see A, unless A was mispredicted and forced a resolve.
  CHECK(run(copy, "gshare", 16, fetch).mispredicts < run(copy, "gshare", 16, late).mispredicts);
  bool threw = false;
  try { Gshare bad(4, 5); } catch (const std::invalid_argument&) { threw = true; }
  CHECK(threw);

  const auto big = copy_trace(10000000);
  Gshare bp(14, 14);
  const auto t0 = std::chrono::steady_clock::now();
  const Result r = simulate(big, bp, {16, fetch});
  const double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
  std::printf("speed: %.0f million branches per second on this machine\n", static_cast<double>(r.branches) / s / 1e6);
  std::printf(failures ? "%d check(s) failed\n" : "all checks passed\n", failures);
  return failures ? 1 : 0;
}
