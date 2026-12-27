# p084: React and frontend concepts

**Kind:** ml-fundamentals | **Topic:** ML system design | **Roles:** SWE (frontend) | **Level:** untagged | **Round:** phone screen, 45 minutes | **Difficulty:** medium | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). The source rates the frequency as low.

## Problem

You are in a frontend phone screen that mixes short coding with spoken questions about React and the browser. This entry covers the spoken part. Answer each prompt aloud in about one minute, and expect the interviewer to go one level deeper.

1. Explain what the Virtual DOM is.
2. Explain what React gains from having it.
3. Name the hooks you have used, and give the reason you picked each one.
4. Describe what the concurrent features of React 18 changed.
5. Compare server components with client components.
6. Describe how you handle errors in a React app.
7. Explain the core ideas of CSS.
8. Describe how you track down a UI problem, and how you divide a UI into components.

The same screen can include two coding tasks, and the interviewer also asks for their time and space complexity. They have their own entries in this bank.

- Merging intervals is p009.
- Writing a debounce function is p047.

## Examples

The source shows no examples. These two warm-up prompts are mine, and they show the depth to aim for.

**Example 1:** A list renders four rows with the keys A, B, C and D. The next render puts a new row X at the front. State which DOM operations React performs with these keys, and then with array indexes as keys.

**Example 2:** An element has `width: 200px`, `padding: 20px` and `border: 5px solid`. State its rendered width under `content-box` and under `border-box`.

## Constraints

- The whole screen lasts 45 minutes, and any coding task uses part of that time.
- The answers are spoken. A few lines of code or a small sketch are enough support.
- The React question names version 18, so you must know which features arrived in that version.

## Variants

**Variant A, coding plus concepts:** The screen opens with a coding warm-up and then moves to the React prompts. The source says that the warm-up appears only sometimes.

**Variant B, newer full-stack screen:** This version puts more weight on three areas.

- The candidate explains CSS fundamentals.
- The candidate explains how to isolate a UI bug.
- The candidate explains how to split a UI into parts that stay easy to maintain.

## Follow-ups

The source lists no interviewer follow-ups. Its preparation notes point at these deeper topics, so treat them as likely.

1. Explain React through how it runs. Cover rendering, reconciliation, scheduling, hydration, the server and client boundary, and error boundaries.
2. Give a short example each for `useEffect`, `useMemo`, `useCallback`, `useRef` and a custom hook.
3. List the errors that an error boundary does not catch.
4. For debounce, define leading and trailing calls, and add `cancel()`. The code belongs to p047.
5. Finish merge intervals quickly, so that time remains for the frontend questions. The code belongs to p009.

The file `answer.md` adds one more follow-up of my own to each concept.

## Assumptions

- **React version:** I answer for React 18, and I mark each point that belongs to React 19 or later.
- **Component style:** I assume function components with hooks. The one exception is the error boundary, which React itself still supports only as a class.
- **Framework:** The prompt names no framework. I describe server components in general terms and mention Next.js only as a common host.
- **CSS scope:** The source does not say which CSS topics count as core. I chose the box model, the cascade, specificity, layout, positioning, stacking and responsive units.
- **Coding tasks:** Their code and tests stay in p009 and p047, so this folder holds no code to test.
