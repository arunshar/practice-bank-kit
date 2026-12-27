# r023: Frontend of a social news feed

**Metadata:** kind system-design | topic ML system design | roles SWE (frontend) | level untagged | round onsite system design | reported Aug 2026 | mentions 1 (a single report) | difficulty medium

**Source:** a reported Rippling interview (Aug 2026).

## Problem

Design the browser side of a social feed that a person can keep scrolling, in the style of Facebook or X. The round is about the client. You define the API that the client needs, but you do not design the feed ranking or the storage behind it.

The design must cover these parts:

1. **Rich text:** Each post shows formatted text. The text can contain mentions of people and hashtags, and pointing at one opens a small hover card.
2. **Contract and model:** Define the API responses, and define how the client stores the same data locally.
3. **Pagination:** Explain the first load, how the next posts arrive, and how the feed takes in changes.
4. **Offline use:** Say what works without a connection. Then explain how the saved data is brought back in line with the server when the connection returns.
5. **Virtualization:** Keep only part of the list in the page, so that the DOM size, the memory and the rendering work do not grow with the length of the scroll.
6. **Component duties:** Decide what the application shell, the feed list and a single feed item each do, and which data each one owns.

The interviewer is reported to press on the last part. A drawing of the component tree is not enough, because you must justify who owns each piece of state. The prompt may also stay vague, so you are expected to ask the questions that narrow it.

## Examples

The source gives no example. The data below was made for this bank, and it fixes the expected behavior.

**One post:** The text is plain, and a list of ranges marks the special parts.

```json
{
  "id": "p9", "version": 2, "author_id": "u7",
  "text": "Hi @ana, see #maps",
  "entities": [
    {"type": "mention", "start": 3, "end": 7, "ref": "u42"},
    {"type": "hashtag", "start": 13, "end": 18, "ref": "maps"}
  ],
  "like_count": 10, "viewer_liked": false
}
```

**Behavior:**

| Step | Event | Expected result |
|---|---|---|
| 1 | The first page returns p9, p8 and p7. | The feed shows them in that order. |
| 2 | The next page returns p7, p6 and p5. | The feed holds p9, p8, p7, p6 and p5, and p7 appears once. |
| 3 | The user reads p6 while p8, above the screen, is deleted. | p6 stays at the same place on the screen. |
| 4 | The user points at `@ana` twice within a minute. | The card opens both times, and the client sends one request. |
| 5 | The connection drops and the user reloads the page. | The saved posts appear with a notice that they may be old. |
| 6 | The user likes p6 while offline. | The heart fills at once, and the like is sent after reconnection. |
| 7 | The server edited p5 and removed p7 while the user was offline. | After reconnection, p5 shows the new text and p7 is gone. |

## Constraints

- The number of DOM nodes, the memory use and the rendering work must stay bounded during a long scroll.
- Posts have different heights, because text length and media differ.
- The source gives no user count, latency target, browser list or page size. Ask for them, or state your own.
- The source does not say which performance measure matters most, so ask that too.
- The listing tags this question with React, caching and performance modeling.

## Variants

The source reports no variants. It shows a one-paragraph summary and a longer page, and both describe the same task.

These variants are this bank's own additions for practice:

1. **Chronological feed:** Posts are ordered by time only, so a long absence can leave a gap between new and saved posts.
2. **Read only feed:** The user cannot like anything, so the client needs no queue of offline writes.
3. **Mobile first feed:** There is no pointer that can hover, memory is small, and the network is slow.

Roblox entry q033 in the companion bank covers an endless image album on the client. It shares the paging and offline ideas, but it has no rich text, hover cards or row measurement.

## Follow-ups

**Reported:**

1. Where are the performance bottlenecks, and what specific fix does each one need?

**Themes that the source says the discussion explores:**

2. Which data belongs to the application, which to the list, and which to one item?
3. How do the main features (paging, offline use, the window, formatted text and cards) affect each other?
4. How do you keep the reading position when content above the screen changes?
5. What happens to a hover card when its row leaves the rendered window?
6. If the user can act while offline, how do you avoid applying an action twice?

**Added by this bank for practice:**

7. How would live updates arrive, and when would you avoid them?
8. How would you support several open tabs?
9. How would you make a virtualized feed usable with a keyboard and a screen reader?
10. How would you test this design?

## Assumptions

Each choice below is ours, because the source leaves the point open.

1. **Client:** The target is a React web application for desktop and mobile browsers. Desktop is designed first, because the prompt asks for hover.
2. **Feed order:** The server ranks the feed, and the client never sorts posts. One ordering is called a feed session, and a cursor belongs to one session.
3. **Main metric:** The first goal is smooth scrolling and fast response to input. The second goal is a fast first view.
4. **Page size:** A page holds 20 posts.
5. **Offline reads:** The last 200 loaded posts are saved. Their text always works offline, and their images work when they are cached.
6. **Offline writes:** Likes are in scope, because they show the whole write cycle in a small space. Comments and new posts are discussed as an extension.
7. **New posts:** The client never inserts new posts under a person who is reading. It shows a button that says how many new posts are ready.
8. **Edits and deletions:** These are applied in place, and the reading position is held.
9. **Rich text format:** The server sends plain text plus ranges. Offsets count UTF-16 code units, because JavaScript strings do.
10. **Touch screens:** There is no hover on touch, so a tap on a mention opens the profile page.
11. **Round length:** The source gives no length for this question. The answer plans for 60 minutes, which is the usual length in this loop.
12. **Out of scope:** Ranking, media upload, ads, video playback and notifications are left out.
