# v003: Host log key-value parser

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Reported:** Sep 2026 | **Mentions:** 1

**Source:** a reported Verkada interview (Sep 2026).

## Problem

A host or IoT device writes a log file with one event per line. Write a Python generator that streams the file and yields one dict for every line that is not blank.

A line has this shape:

```
<timestamp> <key1>=<val1> <key2>="<value with spaces>" <key3>=<val3> ...
```

- **Timestamp:** The line starts with it, and the dict stores it under `'timestamp'`. It is either one ISO-8601 token (`2026-09-29T22:15:30Z`) or a date and a time with one space between them (`2026-09-29 22:15:31.450`).
- **Keys:** A key matches `[\w.-]+` and the `=` sign follows it directly.
- **Unquoted values:** They contain no spaces and stop at whitespace or at the end of the line. The assumptions below say which characters count as whitespace here.
- **Quoted values:** They sit inside double quotes. They may contain spaces (also several in a row), `=` signs and escaped quotes (`\"`). The result drops the outer quotes and undoes the escapes. `""` means an empty string.
- **Separators:** One or more spaces or tabs separate the pairs.
- **Types:** Every value stays a string.

**Interface (chosen by this bank, the report gives no signature):**

- `parse_line(line)` returns the dict for one line, or `None` for a blank line. It raises `ValueError` for a malformed line.
- `parse_lines(lines, on_error="raise")` is a generator over an iterable of lines. With `on_error="skip"` it drops malformed lines.
- `parse_log(path, on_error="raise")` is the same generator over a file.

## Examples

All three examples come from the source.

**Mixed value types:**

```
input:  2026-09-29T22:15:30Z host=cam-01 event="camera offline" status=failed retries=3
output: {'timestamp': '2026-09-29T22:15:30Z', 'host': 'cam-01', 'event': 'camera offline', 'status': 'failed', 'retries': '3'}
```

**Timestamp with a space:**

```
input:  2026-09-29 22:15:31.450 host=gw-99 ip=192.168.1.1 msg="handshake failed: connection reset" code=500
output: {'timestamp': '2026-09-29 22:15:31.450', 'host': 'gw-99', 'ip': '192.168.1.1', 'msg': 'handshake failed: connection reset', 'code': '500'}
```

**Escapes and symbols inside quotes** (the backslashes are real characters in the file):

```
input:  2026-09-29T22:15:33Z event="firmware update" details="version=\"2.4.1\" reboot=true" note=""
output: {'timestamp': '2026-09-29T22:15:33Z', 'event': 'firmware update', 'details': 'version="2.4.1" reboot=true', 'note': ''}
```

## Constraints

- The file can be several gigabytes. Do not load it whole and do not call `readlines()`.
- Memory must not grow with the number of lines.

**Rules this bank fixes for the tests (ask about each one in an interview):**

- A missing `=`, an empty key, an open quote, text stuck to a closing quote, or a bad timestamp makes the line malformed. A `parse_lines` error message contains `line N`, counted from 1.
- `\"` becomes `"` and `\\` becomes `\`. Any other backslash stays as written.
- `key=` with nothing after it gives an empty string.
- A repeated key keeps its last value.

## Variants

No variants are reported. The source suggests writing the line parser a second time in a different style as practice. The bank calls that version `parse_line_alternative`, and it must behave exactly like `parse_line`.

## Follow-ups

**From the source:**

1. Why does the generator keep memory bounded on a multi-gigabyte file?

**Added by this bank for practice (not reported):**

2. What should happen to malformed lines in production?
3. What if one line is itself gigabytes long, for example because a device wrote no newline?
4. How would you parse a very large file faster?
5. How would you handle a log file that is still being written?

## Assumptions

- **Signature:** The report gives none. The bank uses the three functions above, so tests can pass lines without a file.
- **Line endings:** Only LF ends a line in a file. One trailing CRLF or LF is removed, and a lone CR inside a value is kept.
- **Encoding:** The file is UTF-8. A leading byte order mark is dropped, and a bad byte becomes U+FFFD.
- **Blank line:** A line that holds only whitespace yields nothing.
- **Start of line:** The timestamp starts at the first character. Leading spaces make the line malformed.
- **Timestamp shape:** The date is `YYYY-MM-DD` and the time is `HH:MM:SS`. The time may have a fraction and then `Z` or an offset such as `+05:30` or `-0600`. Digits are the ten ASCII digits. Ranges such as month 13 are not checked.
- **Timestamp spacing:** The spaced form uses exactly one space. A space, a tab or the end of the line must follow a timestamp.
- **Line with no pairs:** It yields a dict with only `'timestamp'`.
- **Key characters:** `\w` follows Python's Unicode rule, so non-ASCII letters and digits are allowed in keys.
- **Unquoted values:** The source says that whitespace ends them, and it names only spaces and tabs as separators. This bank reads whitespace as those two characters, so a form feed or a non-breaking space stays in the value. Only a space or a tab ends them. A quote, a backslash or an `=` after the first character is ordinary text.
- **Empty unquoted value:** `key=` gives `''`.
- **Escapes:** Only `\"` and `\\` are escapes, and only inside quotes. The source names only `\"`. Its suggested approach drops the backslash before any character, which would damage a value such as `C:\temp`.
- **Closing quote:** A space, a tab or the end of the line must follow it.
- **Malformed lines:** The source leaves this open. The default is to raise `ValueError`, and `on_error="skip"` drops the line. No partial record is returned.
- **Repeated key:** The last value wins. A pair named `timestamp` also replaces the leading timestamp. This is a practice assumption.
- **Memory requirement:** The source asks for O(1) extra memory per line. One line and its dict take memory in proportion to the line length, so the bank reads it as "memory does not grow with the number of lines".
