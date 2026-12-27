# f027 solution: Kanban board in React and TypeScript

**Clarifying questions:**

1. Which statuses are there, and is their order fixed? I assume todo, in progress and done in a fixed order.
2. In which order do tasks appear inside a column? I assume the order of the input list until follow-up 1 changes it.
3. Does hidden mean that the control is absent or disabled? I assume absent.
4. Can users add, edit or delete tasks? I assume that they cannot, because the prompt asks only for moves.
5. Does the board load from a server or save to one? I start with local state.

**Brute force:** Keep one array of tasks, each with a status. Each column filters the whole array, and a move maps over the array to replace one task. With $n$ tasks and $s$ statuses, one move costs $O(n)$ and one render of the lists costs $O(ns)$. This is a fair answer for the small base board, and the Python class `Board` works this way. It fails follow-up 1, because a moved task lands wherever it sits in the one array.

**Optimal approach:** Store the order of each column directly. The state has two parts.

- `tasksById` maps an id to its task.
- `idsByStatus` holds one ordered list of ids for each status.

The status order lives in one constant, and one function `neighbor(status, direction)` answers which status comes next. The buttons use it to decide whether to appear, and the reducer uses it to decide whether to move. The screen and the state therefore follow the same rule.

Every click sends one action, `MOVE_TASK`, with an id and a direction. The reducer does four steps.

1. It looks up the task in the current state and finds the adjacent status.
2. It returns the same state object when there is no adjacent status.
3. It removes the id from the old list and appends it to the new list.
4. It writes one new task record with the new status.

The key insight is that follow-up 1 needs no sorting and no timestamps. Appending to the new list already puts the task at the bottom. The rule to protect is that each id appears in exactly one list, and that this list matches the status in the task record.

**Why it is optimal:** The lists are plain immutable arrays, which is the normal choice in React. Taking one id out of an array with $k$ entries must produce a new array with $k - 1$ entries, so that design needs $\Omega(k)$ work for the source column. The same argument covers the destination column. The reducer does this work once and never reads the third column. The list update is therefore optimal among designs that store each column as a flat immutable array. The copy of `tasksById` is not covered by this argument. It costs $O(n)$, and follow-up 2 shows how to make it cheaper. Persistent balanced trees for both the lists and the task map can do a move in $O(\log n)$, but they add code that a small board does not need.

**Complexity:** Let $a$ and $b$ be the sizes of the two columns that change.

| Part | Time for one move | Notes |
|---|---|---|
| Two id lists | $O(a + b)$ | Both arrays are copied. |
| Copy of `tasksById` | $O(n)$ | The spread copies all $n$ references. The task objects are shared. |
| Controls of one task | $O(s)$ | It is a lookup in the short status list. |
| Memory for the state | $O(n + s)$ | Each id is in one list. |

**React and TypeScript code:** The state logic is in `board.ts`. I ran its seven tests in `board.test.ts` with Node 25, and they pass. Node removes the types without checking them, and no TypeScript compiler was available, so no file here has been type-checked. The component below was not run.

```tsx
// KanbanBoard.tsx (not run, not type-checked)
import { memo, useReducer, type Dispatch } from "react";
import {
  STATUSES, boardReducer, createBoard, neighbor,
  type Action, type BoardState, type Status, type Task,
} from "./board";

const LABELS: Record<Status, string> = {
  todo: "To do",
  in_progress: "In progress",
  done: "Done",
};

type CardProps = { task: Task; dispatch: Dispatch<Action> };

// memo skips a card whose task object did not change. dispatch is stable.
const TaskCard = memo(function TaskCard({ task, dispatch }: CardProps) {
  const left = neighbor(task.status, "left");
  const right = neighbor(task.status, "right");
  return (
    <li>
      <span>{task.title}</span>
      {left && (
        <button
          type="button"
          aria-label={`Move ${task.title} to ${LABELS[left]}`}
          onClick={() => dispatch({ type: "MOVE_TASK", id: task.id, direction: "left" })}
        >
          ←
        </button>
      )}
      {right && (
        <button
          type="button"
          aria-label={`Move ${task.title} to ${LABELS[right]}`}
          onClick={() => dispatch({ type: "MOVE_TASK", id: task.id, direction: "right" })}
        >
          →
        </button>
      )}
    </li>
  );
});

type ColumnProps = {
  status: Status;
  ids: readonly string[];
  tasksById: BoardState["tasksById"];
  dispatch: Dispatch<Action>;
};

function Column({ status, ids, tasksById, dispatch }: ColumnProps) {
  return (
    <section aria-label={LABELS[status]}>
      <h2>{LABELS[status]} ({ids.length})</h2>
      <ul>
        {ids.map((id) => (
          <TaskCard key={id} task={tasksById[id]} dispatch={dispatch} />
        ))}
      </ul>
    </section>
  );
}

export function KanbanBoard({ initialTasks }: { initialTasks: readonly Task[] }) {
  const [state, dispatch] = useReducer(boardReducer, initialTasks, createBoard);
  return (
    <main style={{ display: "flex", gap: 16 }}>
      {STATUSES.map((status) => (
        <Column
          key={status}
          status={status}
          ids={state.idsByStatus[status]}
          tasksById={state.tasksById}
          dispatch={dispatch}
        />
      ))}
    </main>
  );
}
```

**Variants:** The source has no variants. The Python classes accept any list of distinct statuses, so a board with four or five columns needs no new logic. With one status, a task shows no control at all.

**Follow-ups:**

1. **Moved tasks go to the bottom:** The reducer appends the id to the destination list, as described above. `BottomBoard` is the Python model. An ignored click must not reorder anything, so the edge check comes before any list change.

2. **The board has 100,000 tasks:** There are two separate costs, and each one needs its own fix.

   **Rendering cost:** Without a change, the page holds 100,000 cards, and the first render, layout and memory all suffer. Virtualization draws only the rows near the viewport. Each column scrolls by itself and has a spacer of height `total * rowHeight`. The function `visibleRows` picks the rows, and a small overscan hides blank areas during fast scrolling. A 600 pixel view with 60 pixel rows needs at most 11 cards for each column, plus the overscan. The sketch below was not run.

   ```tsx
   // Extra imports: useState from "react" and visibleRows from "./board". TaskCard then renders a div.
   const ROW = 60;
   const VIEW = 600;

   function VirtualColumn({ ids, tasksById, dispatch }: Omit<ColumnProps, "status">) {
     const [scrollTop, setScrollTop] = useState(0);
     const [first, stop] = visibleRows(scrollTop, VIEW, ROW, ids.length, 5);
     return (
       <div
         role="list"
         style={{ height: VIEW, overflowY: "auto" }}
         onScroll={(e) => setScrollTop(e.currentTarget.scrollTop)}
       >
         <div role="presentation" style={{ height: ids.length * ROW, position: "relative" }}>
           {ids.slice(first, stop).map((id, i) => (
             <div
               key={id}
               role="listitem"
               aria-setsize={ids.length}
               aria-posinset={first + i + 1}
               style={{ position: "absolute", top: (first + i) * ROW, height: ROW, width: "100%" }}
             >
               <TaskCard task={tasksById[id]} dispatch={dispatch} />
             </div>
           ))}
         </div>
       </div>
     );
   }
   ```

   In an interview I would name a library such as TanStack Virtual for real use, because it also handles rows of different heights.

   Memoized cards then skip work when their task did not change. After a removal, the cards below it shift up. Their wrappers get a new `top` value, but the cards themselves do not render again.

   **State update cost:** Normalized state removes the filter over all tasks for each column. It does not make every update cheap, because the spread of `tasksById` still copies 100,000 references. I measured single steps in Node 25 on an Apple M4 Pro with 100,000 string ids. The numbers are medians from a small script, so treat them as a rough guide for one engine. A later run gave about half of each time and the same order of steps.

   | Step | Time |
   |---|---|
   | Object spread of `tasksById` | about 50 to 63 ms |
   | Copy of a `Map` | about 12 ms |
   | Three filters over one task array | about 4 to 5 ms |
   | Remove one id from a list of 100,000 | about 1.5 to 2.2 ms |
   | Append one id by copying the list | about 0.3 ms |
   | Copy a task array with `slice` and replace one entry | about 0.1 ms |

   The object spread was the slowest step in both runs, and it alone took longer than a 16 ms frame. A good fix keeps tasks in an array and keeps a fixed `Map` from id to array position. A move then copies the array and replaces one entry, and the `Map` never changes. Another fix is an external store where each card subscribes to its own task with `useSyncExternalStore`.

   I would profile the reducer and the rendering separately. The React Profiler shows whether untouched cards render again, and a timer around the reducer shows the update cost. The server should also send tasks in pages, because loading 100,000 tasks at the start is slow as well.

3. **Two very fast clicks:** Both actions carry only an id and a direction. React passes the latest state to the reducer for each action, so the second action sees the result of the first. The task moves two steps when both clicks reach the button. After the first render, the old button is gone, so a second click at the same spot can hit another card. If that is a problem, I would ask the product team about a short pause or an undo action. An action that carried the target status from an old render could be stale, so I avoid that shape.

4. **Focus and screen readers:** A React key only matches siblings under the same parent. The card is therefore removed from one column and created again in the other, and its button loses focus. I would remember the id of the last moved task and focus its card in an effect. A live region can announce "Write spec moved to In progress". The buttons have labels that name the task and the target status. With virtualization, the board must first scroll the destination column to the bottom, because the moved card may not be drawn.

5. **Saving on a server:** I would update the screen at once and send the move in the background. The request carries the task id, the expected old status, the new status and a version number. The server rejects a request with an old version. The client then restores that task from the server's answer and shows a message. It should not restore a snapshot of the whole board, because that would also undo later moves of other tasks. The server also decides the final order, for example with an increasing position number for each column.

6. **Testing:** I test the reducer first, because it is a pure function. The cases are both directions, both edges, two moves in a row, and a check that each id is in exactly one list. Then I would test the screen with React Testing Library: hidden buttons at the edges, and a click that moves a card to the end of the next list. For scale, I would seed 100,000 tasks and count the cards in the page. I would profile the same move with the plain array and with the normalized state, and check that untouched cards do not render again.

**Pitfalls:**

- In Python, index $-1$ silently means the last item, so a left move from the first status could jump to the last one. The code compares the index with both ends. In JavaScript, index $-1$ gives `undefined`, which the reducer checks.
- Changing the arrays in place breaks memoization. React Strict Mode also calls reducers twice in development, so a reducer that uses `push` on the old state adds the id twice.
- An array index as the React key ties the state of a card to its position. Use the task id.
- A new callback for each card on every render defeats `memo`. Passing the stable `dispatch` avoids this.
- Appending the id without removing it from the old list shows the task twice.
- Virtualization and normalized state solve different problems, so a large board needs both.
- A column can get shorter while it is scrolled to the end. The row function limits the scroll position first, so it does not return an empty range.

**How to say it in the interview:**

1. "I will confirm the statuses, the order inside a column and what hidden means. Then I will build the smallest working board."
2. "One constant holds the order of the statuses. One neighbor function drives both the buttons and the reducer."
3. "The state is a map of tasks plus one ordered id list for each status. Every click sends one `MOVE_TASK` action."
4. "I will move one task twice on paper, and then a click at each edge, before I connect the buttons."
5. "For the follow-up, a move appends to the destination list, so the task is at the bottom without any sorting."
6. "At 100,000 tasks I treat rendering and updates separately. I virtualize each column, I memoize cards, and I measure the copy of the task map before I replace it."
