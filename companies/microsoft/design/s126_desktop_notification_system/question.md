# s126: Windows-style desktop notification system, with AI assistance required

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** untagged | **Round:** onsite round 2 of 5, length untagged | **Difficulty:** untagged | **Reported frequency:** trend count 1 | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Sep 2026). The trend table lists the same question once, with the keywords AI-assisted, notification and OOD. Everything that this bank added is marked.

## Problem

Design the notification system of a desktop operating system such as Windows. Many applications share one screen, and any of them can create a notification that the system then shows to the user.

Your design must cover seven areas.

1. **Application operations:** Explain how an application registers, and how it publishes, updates and dismisses its notifications.
2. **Persistence:** Explain what survives when an application restarts or the whole machine restarts, and how the system recovers it.
3. **User-facing behavior:** Explain how banners appear, how the notification center keeps history, how a click on an action reaches the application, and how unread state is tracked.
4. **Policy:** Explain priority, Do Not Disturb, deduplication, grouping and expiry.
5. **Isolation:** Explain how each application's data and permissions stay separate from those of other applications.
6. **Failure:** Explain how the system stays reliable and consistent when one of its components fails.
7. **Design artifacts:** Present the core APIs, the data model, the components and the main request flows.

**Rule of the round:** AI assistance was allowed and also required. The interviewer looked at how the candidate wrote prompts, how the candidate refined them, and how the candidate judged the answers. Pasting code from the assistant was not enough.

## Examples

The source shows no examples. The three traces below were constructed for this bank to fix the expected behavior.

**Trace 1, a retry and a replacement:** A build tool uses group `builds` and tag `job-7`.

| Step | Event | Active entry in the center | Banner |
|---|---|---|---|
| 1 | Publish with key `k1` and text "10%" | One entry, revision 1, "10%" | Shown |
| 2 | The reply was lost, so the tool sends the same `k1` request again | One entry, revision 1, "10%" | None |
| 3 | Publish with key `k2`, the same tag and text "60%" | One entry, revision 2, "60%", unread | Shown |
| 4 | A very late copy of the `k1` request arrives | One entry, revision 2, "60%" | None |

**Trace 2, Do Not Disturb:** Do Not Disturb is on. A chat message with normal priority arrives, and then an alarm with urgent priority arrives. The user has allowed the alarm application to break through.

| Notification | Banner | Center | Unread count |
|---|---|---|---|
| Chat message | Suppressed | Present | 1 |
| Alarm | Shown | Present | 2 |

**Trace 3, a click after the application has closed:** The user clicks Reply on a message from an application that is not running. The system starts the application and hands it the action and the typed text. A double click still produces one invocation.

## Constraints

- The source gives no numbers for applications, traffic, latency or retention. Agree on them with the interviewer.
- Several applications publish at the same time, and none of them is trusted to behave well.
- Notifications must outlive the process that created them.
- One application must not read or act on the notifications of another.
- The candidate must use an AI assistant and explain each use of it.
- The source does not say how much code the round expected. The trend guide mentions an SDE II loop with a design and coding round that required an AI assistant. That note probably describes this report, so be ready to write some code.

## Variants

The source reports no variants. The trend table tags the question as object-oriented design (OOD), so prepare to present the same system as classes and interfaces. The answer includes that version.

## Follow-ups

The source reports no follow-up questions. The questions below were written for this bank as practice.

1. The banner process crashes while a banner is on the screen. What does the user see next?
2. An application publishes 5,000 notifications per second because of a bug. What happens?
3. The user clicks an action, and the application crashes before it finishes the work. Is the action lost or repeated?
4. The laptop sleeps for two days. Which notifications appear when it wakes?
5. The database file is corrupt at startup. What do you keep?
6. How would you mirror notifications to a second device of the same user?
7. How would a cloud push message enter this design?
8. Which part of the assistant's design did you reject, and why?

## Assumptions

- **Scope:** The system runs on one machine and keeps separate data for each signed-in user. Cloud push and mirroring between devices are follow-ups.
- **Scale:** One user has up to 200 installed applications, and 100 of them send notifications. A heavy user receives 2,000 notifications a day.
- **Meaning of success:** A publish call succeeds after the notification is on disk. It does not promise that a banner was shown.
- **Banner guarantee:** A normal banner is shown at most once per publish. The notification center is the reliable record.
- **Action guarantee:** An action is delivered at least once within 2 minutes. The application removes duplicates by invocation ID.
- **Deduplication:** An idempotency key identifies a retry of the same request. A tag within a group identifies the same subject with new content. These are two separate rules.
- **Update behavior:** A publish with an existing tag replaces the entry and shows a banner again. An update call changes the entry silently.
- **Dismissal:** A dismissed notification stays dismissed. A late update cannot bring it back.
- **Do Not Disturb:** Suppressed notifications go to the center as unread. They are not replayed as banners later, and the user sees one summary.
- **Limits:** A payload is at most 5 KB. The center keeps at most 100 active entries per application, and the default expiry is 3 days.
- **Trust:** Sandboxed applications are fully isolated. For classic applications that run with the user's full rights, the design protects the store but cannot stop one such process from tampering with another.
- **Level:** The report has no level, so the answer describes several.
- **AI use:** The assistant drafts and criticizes. The candidate owns the requirements, the invariants and every final decision.
