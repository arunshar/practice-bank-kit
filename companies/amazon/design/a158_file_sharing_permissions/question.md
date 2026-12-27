# a158: File-sharing permission control system

- **Kind:** system-design
- **Topic:** ML system design
- **Roles:** Software Engineer
- **Level:** untagged
- **Round:** 60 minutes, and the stage of the loop is not stated
- **Reported month:** untagged
- **Mentions:** 1 (a single report with one related discussion)
- **Difficulty:** medium
- **Tags:** system design, storage, scaling
- **Source:** a reported Amazon interview (month not shown). Only a short summary was available, so the scope beyond the first three requirements is an assumption.

## Problem

Design the part of a file-sharing product that decides who may use each file.

The report gives three requirements:

1. A user can share a file with other users.
2. The home page shows a user all the files that the user has access to.
3. The system can answer a direct question: does this user have access to this file?

Requirement 2 starts from a user and asks for files. Requirement 3 starts from a user and a file and asks for yes or no. Your design must serve both well.

A full answer should cover these areas:

- the APIs for sharing, revoking, listing and checking
- the data model, and how each main query uses it
- how the system scales in storage and in traffic
- what happens to a check and to the home page right after access is removed

The last area is a practice addition, because the report names only storage and scaling.

## Examples

The source shows no examples. The case below was made up for practice.

```text
Ana creates    plan.pdf
Ana shares     plan.pdf with Ben as viewer

home(Ana)                      -> [plan.pdf (owner)]
home(Ben)                      -> [plan.pdf (viewer)]
check(Ben, plan.pdf, read)     -> allowed
check(Ben, plan.pdf, write)    -> denied
check(Cy,  plan.pdf, read)     -> denied

Ana revokes    Ben's access to plan.pdf

check(Ben, plan.pdf, read)     -> denied
home(Ben)                      -> []
```

## Constraints

- Explicit access checks are required. Hiding a file from the home page is not enough.
- The home page covers every accessible file, both owned and shared.
- The source gives no traffic, storage, latency or consistency targets. State your own numbers before you size anything.
- The source does not mention groups, folders, public links or permission levels. Ask about them.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups. The questions below are likely ones, written for practice, and `answer.md` answers each of them.

1. How would you share a file with a group of 10,000 people?
2. How would folders and inherited access work?
3. How would you support a link that anyone can open?
4. How fast does a revoke take effect, and what can still leak?
5. What if one file becomes extremely popular, or one user can access a million files?
6. How would you sort the home page by last modified time?
7. How would search respect permissions?
8. How would you run this in several regions?
9. What would you build first with a small team?

## Assumptions

These choices resolve the points that the report leaves open. They are practice values and did not come from the interviewer.

1. **Users:** There are 100 million users, and 20 million are active each day.
2. **Files:** Each user owns 100 files on average, so there are 10 billion files.
3. **Shares:** One file in five is shared, with four other users on average.
4. **Traffic:** Each active user loads the home page 10 times, causes 100 access checks, changes 2 shares and creates 1 file per day. Peak traffic is five times the average.
5. **Principals:** The first version shares with individual users only. Groups, folders and public links are extensions.
6. **Roles:** The roles are viewer, editor and owner, and each role includes the rights of the one before it. A file has exactly one owner.
7. **Who may share:** Only the owner may share, change a role or revoke. An editor may change the content.
8. **Revocation:** Once the revoke call returns, every new check denies access and the home page no longer lists the file.
9. **Deletion:** A deleted file stops opening within about one second. It stays in the trash for 30 days, and the owner can restore it.
10. **Home page order:** Files appear by the time when the user gained access, newest first, in pages of 50.
11. **Targets:** A check has a p99 of 20 ms, and a home page call has a p99 of 200 ms. Checks are 99.95% available.
12. **Failure rule:** If the system cannot decide, it denies access.
13. **Limits:** One user can hold at most 1 million grants. One share request names at most 50 people.
14. **Out of scope:** Sign-in, file upload and file sync belong to other services. This service trusts the user identity that the sign-in service provides.
15. **Region:** The first version runs in one region across three availability zones.
