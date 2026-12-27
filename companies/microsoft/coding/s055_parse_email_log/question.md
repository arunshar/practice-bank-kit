# s055: Parse email addresses from a log string in one scan

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** SWE
- **Level:** not tagged
- **Round:** coding, 45 minutes
- **Reported month:** not tagged
- **Mentions:** 1 (a single report)
- **Difficulty:** hard
- **Source:** a reported Microsoft interview (month not shown). Only a two-sentence listing summary was available. It shows no examples, no signature and no size limits.

## Problem

You receive one long log string that holds many email records. A semicolon `;` separates one record from the next. A record contains an email address, and it may also contain a display name. Comments may appear anywhere in a record.

Read the string once, one character at a time. Return the list of email addresses without duplicates.

Write `extract_emails(log)`, which returns a list of strings.

The summary does not define the syntax of names and comments. This entry uses the usual mail header forms:

- **Bare record:** The record is only an address, such as `ann@x.com`.
- **Named record:** The address sits in angle brackets after a name, such as `Ann Lee <ann@x.com>`.
- **Quoted text:** Double quotes make the characters inside them ordinary text, so `"Lee; Ann" <ann@x.com>` is one record.
- **Comment:** Parentheses hold a comment, such as `ann@x.com (work)`. Comments can nest, and they are not part of the name or the address.
- **Backslash:** Inside quotes or a comment, a backslash makes the next character ordinary text.

## Examples

The source shows no examples. All of these are mine.

| `log` | Result | Reason |
|---|---|---|
| `ann@x.com;bob@y.org` | `["ann@x.com", "bob@y.org"]` | There are two bare records. |
| `Ann Lee <ann@x.com>; ann@x.com` | `["ann@x.com"]` | The second record repeats the first address. |
| `"Lee; Ann" <ann@x.com>; bob@y.org` | `["ann@x.com", "bob@y.org"]` | The quoted semicolon does not end the record. |
| `ann(home; (old))@x.com (main)` | `["ann@x.com"]` | The comments disappear, including the nested one and its semicolon. |
| `Bob (fake@z.com) <bob@y.org>` | `["bob@y.org"]` | An address inside a comment does not count. |
| `Ann@X.com; ann@x.COM` | `["Ann@X.com"]` | The two differ only in letter case, so the first spelling stays. |
| `; no address here ;; a@b@c ;` | `[]` | No record holds a valid address. |

## Constraints

The source says only that the log is long and that one scan is expected. These are my working limits.

- The log has up to about 10 million characters.
- A single record or a single comment may be as long as the whole log.
- Comments may be nested to any depth.

## Variants

Both variants are mine, because the source shows none.

1. **The log arrives in pieces:** Write `extract_emails_from_chunks(chunks)`, where `chunks` is an iterable of strings. The result must equal `extract_emails` on the joined text, wherever the cuts fall. For `["Ann <an", "n@x.com>; b", "ob@y.org"]` the result is `["ann@x.com", "bob@y.org"]`.
2. **Keep the names:** Write `extract_contacts(log)`, which returns a `(name, address)` pair for every valid record, in log order and with duplicates kept. For `"Lee; Ann" (work) <ann@x.com>; bob@y.org` the result is `[("Lee; Ann", "ann@x.com"), ("", "bob@y.org")]`.

## Follow-ups

The source shows none. These are mine.

1. Why not split the string on `;` and apply a regular expression to each piece?
2. One quote is never closed, and it hides the rest of the log. How would you recover?
3. The distinct addresses do not fit in memory. What do you change?
4. How would you scan one huge file with several workers?
5. How strict should the address check be?

## Assumptions

1. **Separator:** A semicolon ends a record unless it is inside quotes or a comment. A semicolon inside angle brackets still ends the record. A newline is ordinary whitespace.
2. **Angle brackets:** When a record has angle brackets, only the text between them can be the address. Text after `>` is ignored. A second `<`, a `>` with no open `<`, or a missing `>` makes the record invalid.
3. **Comments:** A comment is removed and nothing takes its place, so `jo(x)e@x.com` gives `joe@x.com`. Parentheses inside quotes are ordinary text, and quotes inside a comment are ordinary text.
4. **Whitespace:** Whitespace around the address and around the `@` is dropped, so `ann (work) @ x.com` gives `ann@x.com`. Any other unquoted whitespace inside the address makes the record invalid.
5. **Valid address:** It has exactly one unquoted `@` with at least one character on each side. It has no unquoted comma, colon, backslash, square bracket or stray `)`. A domain without a dot, such as `root@localhost`, is accepted.
6. **Quoted local part:** The part before `@` may contain quoted text, as in `"a;b"@x.com`. The result keeps its quotes and backslashes. Quotes after the `@` make the address invalid.
7. **Invalid records:** An invalid or empty record is skipped, and the scan continues with the next record.
8. **Unclosed quote or comment:** It runs to the end of the log. The record that contains it is dropped, and earlier records stay.
9. **Duplicates:** Two addresses are equal when their lowercase forms are equal. The first spelling stays, and the result follows the order of first appearance.
10. **Names in variant 2:** The name is the text before `<`, without comments, without quote marks and without escaping backslashes. Each run of whitespace becomes one space, and the ends are trimmed. A bare record has the name `""`.
