# q034: Notification center with unread counts and action items

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng, frontend and full stack | level untagged | round phone screen design and onsite system design | reported Jun and Oct 2026 | mentions 2 | difficulty untagged (this bank rates it medium)

**Source:** a reported Roblox interview (Oct 2026). A trend guide counts two mentions from May to October 2026, one in June and one in October.

## Problem

A large web and app product needs one place where each user sees what happened and what they still have to do. Design that notification center. A user sees an unread count on every screen, opens a list, marks items as read, and moves from an item to the page where they can act on it.

The interviewer may ask for either of two versions. Ask which one they want before you design.

**Version A, the client:** Some notifications stand for a task, such as changing an expired password or correcting an address. Others only inform, such as friend activity. A task notification leaves the list only when the task is done. It stays if the user has merely looked at it. Backend services already create the records, and they know when a task is finished. Describe the user experience, the contract between client and server, the state model and the component split. A frontend team should be able to build from your answer.

**Version B, end to end:** Business events produce notifications in three categories: system announcements, social events (likes, comments and follows), and content or event updates. Your design must cover these areas:

- **Creation and delivery:** Say how an event becomes a notification, how delivery runs in the background, and how both scale.
- **User features:** The user can list items newest first in pages, get the unread count, mark one item or all items as read, click through to the linked resource, and delete or archive items.
- **Online and offline:** A connected user gets a new item with low delay. A user who was away sees it on return.
- **Preferences:** For each category, the user can turn the in-app, email and push channels on or off.
- **Internals:** Give the data model, the main APIs, the service boundaries, and the choices of queue and storage. Explain deduplication, idempotency and scaling.

The discussion for version B centers on the read and write paths, upkeep of the unread count, repeated deliveries, failed deliveries and sudden floods of notifications.

## Examples

These two records come from the source. The text of their titles and bodies is reworded here.

| Field | First record | Second record |
|---|---|---|
| notification_id | notif_123 | notif_456 |
| type | password_expired | address_update |
| severity | critical | warning |
| created_at | 2025-08-12T15:45:00Z | 2025-08-12T15:30:00Z |
| action item | action_password_123 | action_address_456 |
| action | "Update password", /settings/security/password | "Update address", /settings/address |

The source follows one user through this sequence.

| Step | Event | Unread | Active | Critical |
|---|---|---|---|---|
| 1 | The app loads at 16:02. Both records are unread. | 7 | 12 | 1 |
| 2 | The user reads notif_123 and notif_456. | 5 | 12 (implied) | 1 (implied) |
| 3 | The user changes the password at 16:05, which finishes action_password_123. | 5 | 11 | 0 (implied) |

This sample business event comes from version B.

```json
{
  "event_id": "evt_123",
  "event_type": "comment.created",
  "actor_id": "u_10",
  "target_id": "post_88",
  "recipient_ids": ["u_42"],
  "occurred_at": "2025-01-01T12:00:00Z"
}
```

The source also gives three grouping cases:

- Twelve friend events appear as one row.
- Several address reminders appear as one lasting row.
- Repeated password warnings update one row and show the latest time.

## Constraints

The source gives these targets for version A.

| Quality | Target |
|---|---|
| Unread count | It loads in under 300 ms after sign-in. |
| First list page | P95 is under 500 ms. |
| Freshness | A new action item appears within seconds, and within a minute at worst. |
| Correctness | A finished item disappears on every device. |
| Reliability | Repeating a read request changes nothing. |
| Accessibility | The badge, rows and buttons work with a keyboard and a screen reader. Urgency never depends on color alone. |

- A user has 0 to 200 active notifications. One page request returns 20 to 50 rows.
- New notifications are rare compared with normal app traffic.
- Version A leaves out email, SMS and push delivery, the event pipeline, machine-learned ranking and admin moderation tools, unless the interviewer asks for them.
- The source gives no traffic numbers for version B, so agree on them with the interviewer.
- The source gives no length for this question. Reports about the process list 60 minutes for a system design round and 45 to 60 minutes for a phone screen.

## Variants

1. **Client design:** This is version A. The backend exists, and you own the experience and the contract.
2. **End-to-end design:** This is version B. One report places it in the first-round phone screen for a full-stack frontend role.
3. **Real-time design at staff or principal frontend level:** The interviewer starts from the client and then presses on the backend. Expect fan-out on write against fan-out on read, WebSocket against server-sent events (SSE), delivery and deduplication guarantees, and one consistent unread count on all devices.
4. **Delivery platform:** The short listing card asks for preferences, fan-out, delivery channels, retries and observability.

## Follow-ups

The source lists these extensions for version A:

1. Push updates to the user while the app is open.
2. Group notifications by type or by source.
3. Add preferences for each notification type.
4. Let the user archive informational notifications.
5. Keep read and resolved state the same on all of the user's devices.

The source stresses these points for version B and for staff candidates:

6. Fan-out on write or on read: which do you choose, and when?
7. How do you keep the unread count correct?
8. What happens when an event is delivered twice, or when a delivery fails?
9. What happens during a notification storm?

The next questions were written for this bank as extra practice. They were not reported.

10. The user taps "mark all as read" while a new item is arriving. What happens to the new item?
11. The "task finished" event arrives before the "task created" event. What does the user see?
12. An unread item expires, or its task is finished on another device. What happens to the badge?
13. You must announce something to every user. How does the badge include it?

## Assumptions

- **Scope:** The answer covers the client first and then the backend, because staff interviews move from one to the other.
- **Meaning of read:** The user has seen the item. Opening the item or using its action button marks it as read. Merely loading the page does not.
- **Meaning of resolved:** The task behind the item is done. Only the server decides this.
- **Meaning of active:** The item is not resolved, archived or expired. An item with the policy `until_read` also stops being active once it is read.
- **Unread count:** It counts active items that have no read time. Finishing, archiving or expiring an unread item therefore lowers it.
- **Critical count:** It counts active critical items, whether or not they were read. The source does not define it.
- **Dismissal:** The user cannot dismiss or archive a required task. The user can archive an informational item.
- **Delete:** Version B says delete or archive. This bank treats both as a soft archive, and a cleanup job removes the row later.
- **Freshness in the base design:** The client fetches on load, on focus and every 60 seconds. SSE is the follow-up.
- **Scale for version B:** This bank assumes 100 million daily users, 400 million accounts and 10 inbox rows per daily user per day after grouping.
- **Retention:** Informational items stay active for 30 days, with at most the newest 200 kept. Every row is deleted 90 days after it stops being active. Open tasks never age out unless they carry an expiry time.
- **Preferences:** Required security tasks always appear in the app. Other categories follow the user's settings.
- **A time in the source looks wrong:** The sample read reply gives notif_456 a read time of 15:35. The same row was still unread in the 16:02 data, and the count fell by two. This bank treats 15:35 as a typing error for a time near 16:03.
