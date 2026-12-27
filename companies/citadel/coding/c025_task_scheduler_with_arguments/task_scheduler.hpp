// c025: thread-safe scheduler for functions with arguments (C++17).
#pragma once

#include <condition_variable>
#include <cstddef>
#include <functional>
#include <future>
#include <memory>
#include <mutex>
#include <queue>
#include <stdexcept>
#include <thread>
#include <tuple>
#include <type_traits>
#include <utility>
#include <vector>

class TaskScheduler {
public:
    explicit TaskScheduler(std::size_t worker_count) {
        if (worker_count == 0) throw std::invalid_argument("worker_count must be positive");
        workers_.reserve(worker_count);
        try {
            for (std::size_t i = 0; i < worker_count; ++i) {
                workers_.emplace_back([this] { work(); });
            }
        } catch (...) {
            // The destructor does not run for a half-built object. Destroying a joinable
            // std::thread calls std::terminate, so join the started workers here.
            shutdown();
            throw;
        }
    }

    // Like shutdown(), this waits for all accepted work. Destroying the scheduler inside one
    // of its own tasks is a bug: shutdown() throws there and the program terminates.
    ~TaskScheduler() { shutdown(); }

    TaskScheduler(const TaskScheduler&) = delete;
    TaskScheduler& operator=(const TaskScheduler&) = delete;

    // Copies or moves f and args into the task. Pass std::ref(x) to share x by reference.
    template <class F, class... Args>
    auto submit(F&& f, Args&&... args)
        -> std::future<std::invoke_result_t<std::decay_t<F>, std::decay_t<Args>...>> {
        using R = std::invoke_result_t<std::decay_t<F>, std::decay_t<Args>...>;

        // Allocation and copying happen before the lock. std::apply moves the stored values
        // into the call, so move-only arguments work. std::bind would pass them as lvalues.
        auto task = std::make_shared<std::packaged_task<R()>>(
            [fn = std::decay_t<F>(std::forward<F>(f)),
             stored = std::tuple<std::decay_t<Args>...>(std::forward<Args>(args)...)]() mutable -> R {
                return std::apply(std::move(fn), std::move(stored));
            });
        std::future<R> result = task->get_future();
        {
            std::lock_guard<std::mutex> lock(mu_);
            if (!accepting_) throw std::runtime_error("the scheduler is shut down");
            tasks_.emplace([task = std::move(task)] { (*task)(); });
        }
        cv_.notify_one();
        return result;
    }

    // Rejects new work, finishes accepted work, joins the workers. Safe to call many times
    // and from many threads. Every caller returns only after the workers have ended.
    void shutdown() {
        if (current_ == this) {
            throw std::logic_error("shutdown cannot be called from a task of this scheduler");
        }
        {
            std::lock_guard<std::mutex> lock(mu_);
            accepting_ = false;
        }
        cv_.notify_all();
        std::lock_guard<std::mutex> join_lock(join_mu_);  // a second caller waits here
        for (std::thread& worker : workers_) {
            if (worker.joinable()) worker.join();
        }
    }

private:
    void work() {
        current_ = this;
        while (true) {
            std::function<void()> task;
            {
                std::unique_lock<std::mutex> lock(mu_);
                cv_.wait(lock, [this] { return !accepting_ || !tasks_.empty(); });
                if (tasks_.empty()) return;  // not accepting, and nothing is left
                task = std::move(tasks_.front());
                tasks_.pop();
            }
            task();  // packaged_task stores any exception in the shared state
        }
    }

    static inline thread_local const TaskScheduler* current_ = nullptr;

    std::mutex mu_;  // guards tasks_ and accepting_
    std::condition_variable cv_;
    std::queue<std::function<void()>> tasks_;
    bool accepting_ = true;
    std::mutex join_mu_;  // guards joining
    std::vector<std::thread> workers_;
};
