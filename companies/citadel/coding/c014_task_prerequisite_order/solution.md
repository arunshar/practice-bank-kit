# c014: Solution

**Clarifying questions:**

1. Can a name appear in a prerequisite list without being a key? I assume yes, and I include it in the output. The source example does this with `Task0`.
2. What should I return when tasks depend on each other in a circle? The signature does not say. I raise an exception, because an empty list would look the same as the correct answer for an empty map.
3. Can a list contain repeats, `null`, or the task itself? I accept repeats, reject `null`, and treat self-dependency as a circle.
4. Does any valid order pass, or does the checker expect one exact list? I assume any valid order passes.
5. How will the map be typed in, and what is the exact call? The report says that input handling is graded, so I settle this first.

**Brute force:** Try every permutation of the names and check each one. With $V$ names and $E$ list entries, this costs $O(V! \cdot (V + E))$. A better simple method scans all tasks again and again, and it outputs each task whose prerequisites are done. A chain in the worst key order needs $V$ scans, so that method costs $O(V(V + E))$.

**Optimal approach:** Treat each distinct name as a vertex, and draw an edge from each prerequisite to the task that needs it. The key insight is that a task becomes ready at one exact moment, which is when its last unmet prerequisite is output. A counter per task finds that moment without any rescan. This is Kahn's algorithm.

1. Collect every distinct name from the keys and from the lists.
2. For each task, store its number of unmet prerequisite entries. For each prerequisite, store the tasks that wait for it.
3. Put every task with a count of 0 into a queue.
4. Take a task from the queue and output it. Lower the count of each task that waits for it, and add that task to the queue when its count reaches 0.
5. If the output has fewer than $V$ tasks, no valid order exists.

The order is correct because a task enters the queue only after all of its prerequisites are in the output.

Step 5 also needs an argument. Suppose some tasks are never output. Each of them still has a count above 0, so each has a prerequisite that was also never output. Walk from a stuck task to a stuck prerequisite, and repeat. The number of stuck tasks is finite, so the walk must revisit one, and that closes a circle. No order can satisfy a circle, because each task in it would have to come before itself. In the other direction, a task on a circle never reaches a count of 0. So the output is short exactly when a circle exists.

On the source example, `Task0` starts in the queue. Its output makes `Task1` and `Task2` ready, and `Task3` becomes ready after both. The code returns `["Task0", "Task1", "Task2", "Task3"]`. This differs from the listed answer, and it is also valid.

**Why it is optimal:** The output alone has $V$ names, so writing it takes $\Omega(V)$ time. Every list entry must also be read. Suppose an algorithm returns an order for a solvable map and never reads one entry in the list of task $A$. Change that entry to $A$ itself. The algorithm sees the same data and returns the same order, but now no order is valid. So a correct algorithm reads all $E$ entries, and $\Omega(V + E)$ is a lower bound. The solution matches it, with expected-time hash operations.

**Complexity:** Time is $O(V + E)$ and extra space is $O(V + E)$. $V$ counts distinct names, and $E$ counts list entries with repeats. This treats hashing one name as constant time. If names are long, add the total length of all names in the input.

**Variants:**

1. **Second method:** `solution_second_method` uses depth-first search with three states. A task is unvisited, on the current path, or done. The search visits all prerequisites of a task and then appends the task to the output. If it meets a task that is still on the current path, it has found a circle. The result needs no reversal, because the edges we follow point from a task to its prerequisites. The cost is also $O(V + E)$. The code keeps its own stack, because a recursive version fails near Python's default recursion limit of 1000.
2. **Explain the failure:** `find_blocking_loop` turns the proof above into code. It runs the main method, starts at any stuck task and keeps moving to a stuck prerequisite. The first repeated task closes the loop, and the code drops the part of the walk before it. The cost stays $O(V + E)$.

The two methods compare as follows. Kahn's algorithm has no depth problem, and it shows which tasks can run at the same time. Depth-first search does not need the reversed lists, and it meets the circle directly. I would write Kahn's algorithm first in an interview.

**Follow-ups:**

1. **Can every task be completed?** Yes, exactly when the graph has no directed circle. Run the same method and compare the output length with the number of distinct names. The comparison must use all names. The number of map keys is wrong, because some names appear only inside lists. `can_complete_all` returns this result as a boolean.
2. **What is the running time?** Building the counts and the reversed lists reads each task once and each entry once. Each task enters the queue at most once, because its count reaches 0 at most once. When a task leaves the queue, the code walks its list of waiting tasks. Those lists have a total length of $E$, so the count updates cost $O(E)$ in total. The sum is $O(V + E)$. The nested loops do not multiply to $V \cdot E$, because the inner loop is bounded by $E$ across the whole run.

**Java version:** The screen used a Java-style signature, so practice this form too. I did not run this code, because no Java runtime was available.

```java
import java.util.*;

public class Main {
    public static List solution(Map<String, List<String>> tasks) {
        Map<String, Integer> remaining = new LinkedHashMap<>();
        Map<String, List<String>> dependents = new HashMap<>();
        for (Map.Entry<String, List<String>> entry : tasks.entrySet()) {
            remaining.merge(entry.getKey(), entry.getValue().size(), Integer::sum);
            for (String prerequisite : entry.getValue()) {
                remaining.putIfAbsent(prerequisite, 0);
                dependents.computeIfAbsent(prerequisite, k -> new ArrayList<>())
                          .add(entry.getKey());
            }
        }
        Deque<String> ready = new ArrayDeque<>();
        remaining.forEach((name, count) -> { if (count == 0) ready.add(name); });

        List<String> order = new ArrayList<>();
        while (!ready.isEmpty()) {
            String task = ready.remove();
            order.add(task);
            for (String dependent : dependents.getOrDefault(task, List.of())) {
                if (remaining.merge(dependent, -1, Integer::sum) == 0) {
                    ready.add(dependent);
                }
            }
        }
        if (order.size() < remaining.size()) {
            throw new IllegalArgumentException("tasks wait for each other in a loop");
        }
        return order;
    }
}
```

**Pitfalls:**

- Some names appear only inside lists. Code that loops over the keys alone loses `Task0` in the source example.
- The edge direction is easy to reverse. The map goes from a task to its prerequisites, but the queue needs the tasks that wait for a prerequisite.
- The input must not change. Removing finished names from the caller's lists breaks this rule. Reading a missing key from a `defaultdict` also adds that key, so the code uses `get`.
- Repeats must be counted the same way on both sides. If the count uses a set but the reversed list keeps repeats, a task can be output too early.
- A two-state visited flag in depth-first search cannot separate a finished task from one on the current path. It either misses circles or reports false ones.
- In Python, a plain string passes as a list of characters. The code rejects it.
- A test should check validity. A test that expects one fixed list rejects other correct orders.

**How to say it in the interview:**

1. "Before I code, I want to confirm the input. A name can appear only as a prerequisite, and any valid order is fine. I will throw an exception if there is a circle. Is that acceptable?"
2. "I see this as a directed graph, with an edge from each prerequisite to the task that needs it. I need a topological order."
3. "I keep a count of unmet prerequisites per task. Tasks with a count of zero go into a queue, and each output lowers the counts of the tasks that wait for it."
4. "I build my own counts and reversed lists, so your map stays unchanged."
5. "If I output fewer tasks than there are distinct names, the rest contain a circle. That answers whether all tasks can be completed."
6. "Each task enters the queue at most once and each entry is handled a constant number of times, so time and space are $O(V + E)$. I will now test your example, an empty map and a two-task circle."
