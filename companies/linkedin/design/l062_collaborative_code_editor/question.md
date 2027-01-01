# l062: Real-time collaborative code editor

**Metadata:** kind: system-design. Topic: ML system design. Roles: SWE. Level: not tagged. Round: onsite system design, listed at 60 minutes. Difficulty: medium. Reported month: Nov 2025 (last asked 13 Nov 2025). Mentions: 1 (a single report). Source: a reported LinkedIn interview (Nov 2025). The full page was available.

## Problem

Design the service behind a shared coding session of the kind that is used in remote interviews. One person, the admin, can change the code. Everyone else in the session is a viewer. A viewer sees each change as it happens but cannot type.

A person who opens the session late must see the current code at once, and must then keep receiving changes. The session may also offer a Run button that executes the code. This part is optional, and the interviewer signals that it is not the focus, so a long design for it costs you time.

The interviewer adds one unusual rule. You may not point to the operational transform family of algorithms as your answer. You must reason from the basic requirements to a way of propagating edits, and you must explain why it is correct. The interviewer checks whether you notice what the single editor changes about the problem.

## Examples

The source shows no examples. This practice trace states only the behavior that the problem asks for.

| Time | Event | What each viewer must see |
|---|---|---|
| 0 s | The admin opens a session and types `x = 1`. | Viewer A, already present, sees `x = 1`. |
| 5 s | The admin changes `1` to `2`. | Viewer A sees `x = 2`. |
| 6 s | Viewer B joins. | Viewer B sees `x = 2` at once, without a replay from an empty page. |
| 7 s | The admin adds the line `print(x)` while Viewer B is still loading. | Viewers A and B both end with `x = 2` and `print(x)`, with nothing lost or repeated. |
| 8 s | Viewer A tries to type. | The service refuses the change, and no document changes. |

## Constraints

These come from the source:

- Exactly one person, the admin, can edit. Everyone else views.
- A viewer sees an update within tens of milliseconds.
- One session has tens of viewers at the same time, and the whole service has 10,000 sessions at the same time.
- New joiners see the current state immediately.
- Viewers must tolerate brief interruptions of their network.
- Code execution is optional and is not the focus.
- Operational transform may not be used as the justification.

The source gives no edit rate, no document size and no percentile for the delay. The listed time for the round is 60 minutes.

## Variants

The source shows one version, with or without code execution. The versions below are practice variants from this bank and were not reported.

1. **Broadcast session:** One session has 10,000 viewers.
2. **Movable admin role:** The admin can hand the edit right to a viewer during the session.
3. **Several files:** The session holds a small project with many files.

## Follow-ups

The first three come from the source. The others were written for this bank.

1. Why does a single editor make this problem much simpler, and what would you need if several people could type at once?
2. What happens when the admin disconnects? Cover who may take over the edit right, and how you keep the changes that were already made.
3. How would you run the code safely, and how would you limit the use per session?
4. How do you avoid a gap or a repeated edit when a viewer joins while the admin is typing?
5. What happens when the server that handles the session crashes in the middle of an edit?
6. What happens when the admin opens the session in two browser tabs?
7. How do you treat a viewer on a slow network?
8. How would you add playback of the whole session?
9. How would you serve viewers on several continents?

## Assumptions

1. **Admin role:** One person holds the edit right at any moment. The source asks what happens when the admin disconnects, so the right can move to another person by an explicit step.
2. **Several admin tabs:** Only one tab holds the edit right. The newest tab that asks for it wins, and the older tab becomes read-only.
3. **Scale:** The source gives 10,000 sessions with tens of viewers each. I plan with 30 viewers on average and 100 at most. Variant 1 raises this to 10,000 viewers in one session. A day has 100,000 session hours in total.
4. **Edit rate:** The admin's browser groups changes into batches of 10 ms, so most batches hold one keystroke or one paste. A session averages 2 batches per second, and a fast typist reaches 10. One batch takes about 150 bytes with its header.
5. **Delay target:** The source says tens of milliseconds. I read this as less than 100 ms at p95 from the keystroke to the screen of a viewer in the same region. A join shows the current code within 1 second at p95.
6. **Document:** One plain text file averages 50 KB and may not exceed 1 MB. Rich text and version branches are out of scope.
7. **Durability:** An edit that the server has acknowledged is never lost. An edit that a viewer has seen never disappears because of a server crash.
8. **Retention:** The edit history stays for 30 days, so playback is possible.
9. **Access:** The admin signs in. Viewers use a session link that carries a signed token and can be revoked.
10. **Code execution:** It is a separate service that can fail without stopping the editor. A run is limited to 10 seconds, 256 MB of memory and no network access. A session may have one active run and at most 6 runs per minute.
