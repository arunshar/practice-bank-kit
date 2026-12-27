// State logic for the React board. It has no React import, so Node can test it directly.
export const STATUSES = ["todo", "in_progress", "done"] as const;
export type Status = (typeof STATUSES)[number];
export type Direction = "left" | "right";
export type Task = { readonly id: string; readonly title: string; readonly status: Status };

export type BoardState = {
  readonly tasksById: Readonly<Record<string, Task>>;
  readonly idsByStatus: Readonly<Record<Status, readonly string[]>>;
};
export type Action = { type: "MOVE_TASK"; id: string; direction: Direction };

export function createBoard(tasks: readonly Task[]): BoardState {
  // A null prototype keeps ids such as "constructor" from matching inherited names.
  const tasksById: Record<string, Task> = Object.create(null);
  const idsByStatus: Record<Status, string[]> = { todo: [], in_progress: [], done: [] };
  for (const task of tasks) {
    if (tasksById[task.id]) throw new Error(`duplicate task id: ${task.id}`);
    tasksById[task.id] = task;
    idsByStatus[task.status].push(task.id);
  }
  return { tasksById, idsByStatus };
}

// This returns undefined at both edges. The buttons and the reducer share this one rule.
export function neighbor(status: Status, direction: Direction): Status | undefined {
  return STATUSES[STATUSES.indexOf(status) + (direction === "right" ? 1 : -1)];
}

export function boardReducer(state: BoardState, action: Action): BoardState {
  switch (action.type) {
    case "MOVE_TASK": {
      const { id, direction } = action;
      const task = Object.hasOwn(state.tasksById, id) ? state.tasksById[id] : undefined;
      const target = task && neighbor(task.status, direction);
      if (!task || !target) return state; // The same reference tells React that nothing changed.
      return {
        tasksById: { ...state.tasksById, [id]: { ...task, status: target } },
        idsByStatus: {
          ...state.idsByStatus,
          [task.status]: state.idsByStatus[task.status].filter((other) => other !== id),
          [target]: [...state.idsByStatus[target], id],
        },
      };
    }
  }
}

// Rows to draw, as [first, stop). The browser may report a fractional or out-of-range scrollTop.
export function visibleRows(
  scrollTop: number, viewportHeight: number, rowHeight: number, total: number, overscan = 0,
): [number, number] {
  if (total === 0 || viewportHeight <= 0) return [0, 0];
  const top = Math.min(Math.max(scrollTop, 0), Math.max(total * rowHeight - viewportHeight, 0));
  const first = Math.floor(top / rowHeight);
  const stop = Math.ceil((top + viewportHeight) / rowHeight);
  return [Math.max(first - overscan, 0), Math.min(stop + overscan, total)];
}
