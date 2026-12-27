# b123: React hooks questions and a code review

**Kind:** ml-fundamentals | **Topic:** nearest topic, because the bank has no front-end topic | **Roles:** SWE (full-stack) | **Level:** experienced hire | **Round:** phone screen | **Reported month:** Aug 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (Aug 2026). The record joins one experience report and one trend row, which gives a title and keywords only. The code snippet from the interview is missing, so the snippets below are practice material written for this bank.

## Problem

This is a spoken part of a full-stack phone screen. It has two steps.

**Step 1, the hook:** The interviewer asks you to explain the React `useEffect` hook. Say what it is for, when it runs, what the dependency array does and what the returned function does.

**Step 2, the review:** The interviewer shows a short React component that uses hooks such as `useEffect`, `useRef` and `useMemo`. Say whether the code has a problem, what a user would see because of it, and how you would change it.

In the report, the candidate had to answer from memory, and the recruiter had not said that React would come up.

## Examples

The source gives no example. The three snippets below are mine. For each one, find every problem, name the symptom, and write the fix.

**Mine, snippet A (a timer):** The author wants the number to rise by 1 every second.

```jsx
function WatchTimer() {
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    setInterval(() => setSeconds(seconds + 1), 1000);
  }, []);

  return <p>{seconds} s</p>;
}
```

**Mine, snippet B (a search list):** The author wants the list and the total to match the text in the search box.

```jsx
function SearchResults({ query }) {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    fetch(`/api/search?q=${query}`)
      .then((res) => res.json())
      .then((data) => setRows(data));
  }, [query]);

  useEffect(() => {
    setTotal(rows.length);
  }, [rows]);

  return (
    <section>
      <h2>{total} results</h2>
      <ul>{rows.map((r) => <li key={r.id}>{r.title}</li>)}</ul>
    </section>
  );
}
```

**Mine, snippet C (live comments):** The component loads old comments, listens for new ones, and filters by a keyword. The function `subscribe(roomId, callback)` returns an unsubscribe function. Every comment has a unique `id` and a `text`.

```jsx
function LiveComments({ roomId, pageSize }) {
  const [comments, setComments] = useState([]);
  const [keyword, setKeyword] = useState("");
  const countRef = useRef(0);
  const options = { roomId, pageSize };

  useEffect(async () => {
    const res = await fetch(
      `/api/rooms/${options.roomId}/comments?size=${options.pageSize}`
    );
    setComments(await res.json());
  }, [options]);

  useEffect(() => {
    subscribe(roomId, (comment) => {
      setComments([...comments, comment]);
      countRef.current = comments.length + 1;
    });
  }, []);

  const visible = useMemo(
    () => comments.filter((c) => c.text.includes(keyword)),
    [comments]
  );

  return (
    <section>
      <input value={keyword} onChange={(e) => setKeyword(e.target.value)} />
      <p>{countRef.current} comments</p>
      <ul>{visible.map((c, i) => <li key={i}>{c.text}</li>)}</ul>
    </section>
  );
}
```

## Constraints

- The source describes a spoken discussion of a short snippet, and it gives no rules or limits.
- For practice, use function components only, and do not look at the documentation.
- For practice, take about 2 minutes for step 1 and about 5 minutes for each snippet.

## Variants

The source shows no variant. These practice variants are mine:

1. **Pure knowledge:** The interviewer shows no code and asks only for definitions and comparisons.
2. **Performance review:** The code gives correct results but renders slowly, and you must say which hook helps and how you would measure it.
3. **Custom hook:** You move the corrected effect into a reusable hook such as `useSearch(query)`.

## Follow-ups

**From the source:** Compare hooks such as `useRef` and `useMemo`.

These follow-ups are mine:

1. When should a component not use `useEffect` at all?
2. What is a stale closure, and what are three ways to fix it?
3. How do you stop an old response from replacing a newer one?
4. How do `useEffect` and `useLayoutEffect` differ?
5. How do `useMemo`, `useCallback` and `React.memo` work together?
6. Why does development Strict Mode run an effect twice?
7. Why must hooks be called in the same order on every render?

## Assumptions

- **Missing snippet:** The bug from the interview is not known. Snippets A to C cover the usual `useEffect` problems, which are missing dependencies, stale closures, missing cleanup and render loops. The record lists those problems as a preparation note, and the report does not name them.
- **One interview or two:** The trend row and the report have the same month and topic, so this entry treats them as one question with 1 mention.
- **Hooks in the snippet:** The trend row names `useEffect`, `useRef` and `useMemo`. The entry assumes that the real snippet used at least one of them.
- **React version:** The entry assumes React 18 or 19 with function components. The answers say where a version matters.
- **React Compiler:** The entry assumes that the compiler is off, so memoization is written by hand.
- **Language:** The snippets use plain JavaScript with JSX. TypeScript types would not change the answers.
- **Grading:** The source gives no rubric. The entry assumes that a good answer names the bug, the symptom and the fix, in that order.
- **Code execution:** The report does not mention running code, so the entry assumes that the review is done by reading.
