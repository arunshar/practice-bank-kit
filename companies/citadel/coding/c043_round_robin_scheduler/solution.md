# c043: Round-robin task scheduler

The report gave only a title and a short summary. The first minutes of this round should therefore go to the rules, because each open rule changes the output.

**Clarifying questions:**

- Is this a simulation that returns a timeline, or a live scheduler that runs callbacks? I start with the simulation and then show the live version.
- Do all tasks arrive at time 0, or does each task have an arrival time? I support arrival times.
- If a task arrives at the exact moment that a turn ends, does it go before or after the task that just ran? I put the new arrival first, and I say so aloud.
- Does a new arrival interrupt the current turn? I assume that it does not.
- What output do you want: the timeline, the finish times, or the average wait?
- Does changing tasks cost time? I start with zero and add it later.

**Brute force:** Move the clock one unit at a time. At each tick, add the tasks that arrive now, give one unit to the current task, and end the turn when the task finishes or uses up its quantum. With $n$ tasks and a last finish time $T$, a scan of all arrivals at each tick costs $O(nT)$. This is slow when bursts or idle gaps are long. The test file uses this method as its reference.

**Optimal approach:** Nothing changes between two events, so jump from the end of one turn to the end of the next. The state is a first-in, first-out queue of pairs (name, time still needed), plus a pointer into the tasks sorted by arrival time.

1. If the queue is empty, move the clock to the next arrival time and add every task that has arrived.
2. Take the front task and run it for $\min(\text{quantum}, \text{time still needed})$.
3. Record the turn and move the clock to its end.
4. Add every task whose arrival time is at most the new clock value.
5. If the front task is not finished, put it at the back.

The key insight is that the order of steps 4 and 5 is the tie rule. Swapping them gives a valid scheduler with a different timeline. In Example 1, C arrives at time 2 when A's first turn ends. Step 4 adds C first, so the line becomes B, C, A.

**Why it is optimal:** Let $S$ be the number of turns. The result has $S$ entries, so any method that returns it needs $\Omega(S)$ time. Every task has at least one turn, so $S \ge n$. The sort costs $O(n \log n)$. A method that only compares arrival times cannot avoid that cost in the worst case. To see this, take distinct arrival times and give every task a burst of 1. The timeline then lists the tasks in sorted order, so the scheduler has sorted them. If the input is already sorted, the cost is $O(n + S)$, because Python's sort is linear on sorted input.

**Complexity:** Let task $i$ have burst $b_i$ and let the quantum be $q$. Then $S = \sum_i \lceil b_i / q \rceil$. The time is $O(n \log n + S)$. The queue and the sorted copy take $O(n)$ memory, and the result takes $O(S)$. `task_metrics` makes one pass over the turns and one pass over the tasks, so it has the same time bound.

**Variants:**

- **Switch cost:** Remember the last name that ran. When the next name is different, add the cost to the clock before the turn starts. Tasks that arrive during the switch are added at the end of the turn. They still join in arrival order and ahead of the task that just ran, so the timeline is the same as if they had joined at once.
- **Weights:** The only change is the turn limit, which becomes $w \cdot q$ for a task of weight $w$. While all tasks stay busy, each one gets processor time in proportion to its weight. The drawback is a longer wait for the others behind a heavy task. A smoother version spreads the $w$ turns across the round.
- **Live scheduler:** A plain queue makes `cancel` scan the whole line. An `OrderedDict` keeps the waiting order and also finds a name directly, so `submit`, `cancel` and `run_slice` each take $O(1)$ time on average. In C++, a `std::list` plus a hash map of iterators does the same work. The other option is to mark a task as cancelled and skip it later, but dead entries then use memory until they reach the front.
- **Very long tasks:** The number of turns can be huge, so compute the finish times without the turns. Task $i$ needs $r_i = \lceil b_i / q \rceil$ rounds. Its finish time has three parts.
  1. The first part is all work done before round $r_i$ starts, which is $\sum_j \min(b_j, (r_i - 1)q)$.
  2. The second part is the turns in round $r_i$ of the tasks ahead of it. A task ahead that needs more rounds uses a full $q$. A task ahead that also ends in this round uses $b_j - (r_i - 1)q$.
  3. The third part is its own last turn, which is $b_i - (r_i - 1)q$.

  Process the tasks in order of $r_i$. A running total of finished bursts gives the first part. A Fenwick tree counts the longer tasks ahead of position $i$, which gives the full turns in the second part. The time is $O(n \log n)$ and the memory is $O(n)$, whatever the burst sizes are.

  Here is the check for bursts `[5, 3, 1]` and quantum 2. The third task ends in round 1 after two full turns, at $4 + 1 = 5$. Round 2 starts at 5, and the second task ends after one full turn, at $5 + 2 + 1 = 8$. Round 3 starts at 8, and the first task ends at 9.

**Follow-ups:**

1. **Choosing the quantum:** A small quantum gives short response times and more switches. A large quantum wastes less time, and the schedule becomes first come, first served once every burst fits in one turn. If each full turn of length $q$ follows a switch of cost $c$, the lost share of time is $c / (q + c)$. I would measure $c$ and the burst distribution, set a limit on the lost share, and then pick the smallest $q$ that meets it. For example, $c$ at one percent of $q$ loses about one percent.
2. **Longest wait:** Suppose that $k$ tasks are ahead when a task joins the line. New arrivals go behind it, so exactly those $k$ tasks can run first, and each gets at most one turn. The wait from that point is at most $kq$ without a switch cost. A task that arrives in the middle of a turn also waits for the rest of that turn, which is less than $q$. With a switch cost $c$, every turn in the bound costs $q + c$, and the task's own switch adds one more $c$. No task starves, because $k$ is finite.
3. **Several processors:** The simple form keeps one shared queue, and every free processor takes the front task. In a simulation, a heap holds the time when each processor becomes free, and turns that end at the same time need one more tie rule. In a real system the shared queue becomes a point of contention, and tasks lose their warm caches when they move. One queue per processor fixes both problems, and idle processors then steal work from busy ones. The cost is that fairness across processors is only approximate.
4. **Blocking tasks:** The task gives up the rest of its turn and moves to a separate blocked set, so the processor can run the next task. When the disk or network event completes, the task joins the back of the ready line. This treats tasks with many short waits badly, because they rarely use a full turn. One fix gives a returning task priority until it has used the unused part of its last turn.
5. **Priorities:** Keep one round-robin queue per priority level and serve the highest level that is not empty. This alone can starve the low levels. Two fixes are common. The first raises a task's level after it has waited for a set time. The second gives each level a guaranteed share, which is the weighted variant applied to levels.
6. **Real threads:** Put the queue behind one mutex and a condition variable. A worker holds the lock only to take a task or to put it back, and it runs the turn without the lock. A running task is not in the queue, so `cancel` must also set a flag on it. The worker checks this flag before it puts the task back. Workers wait in a loop on the condition "the queue has a task or shutdown was requested", because a wakeup can be spurious. A plain Python or C++ function cannot be stopped from outside at a safe point, so tasks must return control themselves, for example as generators or coroutines.
7. **Many users and many machines:** Run round robin over users and keep a separate queue for each user, so one user with a million tasks does not block the others. If task sizes differ, use deficit round robin, which gives each user a budget of work in each round and carries the unused part forward. Store the tasks durably, and give a worker a lease that expires if the worker dies. An expired lease can run a task twice, so tasks should be safe to repeat. Split the users into partitions by hash, and track queue delay per user as the main health number.

**Pitfalls:**

- Putting the unfinished task back before adding the new arrivals changes the tie rule without any error.
- Checking arrivals only when the queue is empty makes tasks join too late.
- Comparing with "arrival < now" misses a task that arrives exactly at the end of a turn.
- Forgetting the idle jump causes an endless loop or a crash on an empty queue.
- Using `list.pop(0)` for the queue costs $O(n)$ for each turn. Use `collections.deque`.
- Response time and waiting time are different. Response stops at the first turn, and waiting counts every gap until the end.
- A quantum of 0 never makes progress, so reject it at the start.
- Do not say that round robin gives the best average finish time. When all tasks arrive together and switches are free, running the shortest task first gives an average that is at least as good. Round robin is chosen for fairness and response time.

**How to say it in the interview:**

1. "I will first fix the rules. Tasks have arrival times, a turn is not interrupted, and a task that arrives exactly at the end of a turn goes ahead of the one that just ran."
2. "The state is a FIFO queue of tasks with their remaining time, plus the arrivals sorted by time."
3. "I jump from turn to turn. I take the front, run it for the smaller of the quantum and its remaining time, add new arrivals, and then put it back if it is not done."
4. "Let me trace a small example with a tie at time 2, because that is where bugs hide."
5. "The time is $n \log n$ for the sort plus one step per turn, and the output has one entry per turn, so this matches the output size."
6. "Next I can add a switch cost, weights or a fast cancel. If you only need finish times, I can avoid the turns completely."
