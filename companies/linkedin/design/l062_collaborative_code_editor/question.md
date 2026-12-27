# l062: Real-time collaborative code editor

**Metadata:** kind: system-design. Topic: ML system design. Roles: SWE. Level: not tagged. Round: not tagged, listed at 60 minutes. Reported month: not shown. Mentions: 1 (a single report). Source: a reported LinkedIn interview (month not shown).

## Problem

Design the service behind a shared coding session of the kind that is used in remote interviews. One person, the admin, can change the code. Everyone else in the session is a viewer. A viewer sees each change as it happens but cannot type.

A person who opens the session late must see the current code at once, and must then keep receiving changes. The session may also offer a Run button that executes the code, but this part is optional.

The interviewer adds one unusual rule. You may not point to the operational transform family of algorithms as your answer. You must reason from the basic requirements to a way of propagating edits, and you must explain why it is correct.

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

- Exactly one admin can edit.
- All viewers receive updates in real time. The source gives no delay target.
- New joiners catch up immediately.
- Code execution is optional.
- Operational transform may not be used as the justification.
- The source gives no number of sessions, viewers or edits, and no document size.
- The listed time for the round is 60 minutes.

## Variants

The source shows one version only. It contains one built-in option, which is the session with or without code execution. The versions below are practice variants for this bank and were not reported.

1. **Broadcast session:** One session has 10,000 viewers.
2. **Movable admin role:** The admin can hand the edit right to a viewer during the session.
3. **Several files:** The session holds a small project with many files.

## Follow-ups

The source shows none. These practice follow-ups were written for this bank.

1. How do you avoid a gap or a repeated edit when a viewer joins while the admin is typing?
2. What happens when the server that handles the session crashes in the middle of an edit?
3. What happens when the admin opens the session in two browser tabs?
4. How do you treat a viewer on a slow network?
5. How do you run untrusted code safely, and which version of the code does a run use?
6. How would the design change if several people could type at once?
7. How would you add playback of the whole session?
8. How would you serve viewers on several continents?

## Assumptions

1. **Admin role:** The source does not say whether the role can move. The base design has one admin for the session, and an explicit handover is a small extension.
2. **Several admin tabs:** Only one tab holds the edit right. The newest tab that asks for it wins, and the older tab becomes read-only.
3. **Scale:** The peak is 20,000 live sessions with 10 viewers each on average. One session can have up to 10,000 viewers. A day has 200,000 session hours in total.
4. **Edit rate:** The admin's browser groups keystrokes into batches of 50 ms. A session averages 2 batches per second, and a fast typist reaches 10 to 20. One batch takes about 150 bytes with its header.
5. **Delay target:** A viewer in the same region sees an edit within 300 ms at p95. A join shows the current code within 1 second at p95.
6. **Document:** One plain text file averages 50 KB and may not exceed 1 MB. Rich text and version branches are out of scope.
7. **Durability:** An edit that the server has acknowledged is never lost. An edit that a viewer has seen never disappears because of a server crash.
8. **Retention:** The edit history stays for 30 days, so playback is possible.
9. **Access:** The admin signs in. Viewers use a session link that carries a signed token and can be revoked.
10. **Code execution:** It is a separate service that can fail without stopping the editor. A run is limited to 10 seconds, 256 MB of memory and no network access.
