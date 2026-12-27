# j013: Business account verification (KYC) from CSV

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged, with one 2027 new grad team screen | **Round:** online assessment, technical screen or phone screen, up to 60 minutes | **Reported month:** Oct 2026 (last asked 4 Oct 2026) | **Mentions:** 5 related discussions (the trend reports count about 3 in Q1 2026 and 3 in Q4 2026)

**Source:** a reported Stripe interview (Oct 2026). The full question page was available, with an input and an output for each of the five parts. The page describes the phone-screen version only in short notes.

## Problem

You are building a "Know Your Customer" check for new business accounts. The accounts arrive as one CSV string. The first line is a header, and each later line describes one business in six columns.

| Column | What it holds |
|---|---|
| col1 | the ID of the account |
| col2 | the registered (legal) name, printed in the output |
| col3 | the web address |
| col4 | a brief description |
| col5 | the longer, full description |
| col6 | what the business sells |

Write `validate_businesses(csv_data)`. It returns one output line per business, in input order, joined with newlines. A business that passes gives `VERIFIED: <business_name>`. In Parts 1 to 4, a business that fails gives `NOT VERIFIED: <business_name>`.

The interviewer reveals the parts one at a time, and each part keeps the rules of the earlier ones.

- **Part 1, missing information:** Every one of the six fields must hold text after you trim whitespace. A field that holds only spaces is empty. A row with no name still gets an output line, and the name in that line is blank.
- **Part 2, description length:** The trimmed col5 must have 5 to 31 characters, and both ends are allowed. This check comes after Part 1.
- **Part 3, blocked words:** col5 must not contain `ONLINE STORE`, `ECOMMERCE`, `RETAIL`, `SHOP` or `GENERAL MERCHANDISE`, in any mix of upper and lower case. The other columns are not checked, so "shop" in col6 is fine.
- **Part 4, name match:** At least 50% of the words in col2 must appear in col4 or in col5. Words are split on whitespace and compared without regard to case. The words "LLC" and "Inc" are ignored.
- **Part 5, error codes:** `NOT VERIFIED` is replaced by the code of the first rule that fails, and the line reads `<CODE>: <business_name>`. The rules are checked in the order of this table.

| Order | Failure | Code |
|---|---|---|
| 1 | an empty field | `ERROR_MISSING_FIELDS` |
| 2 | a bad length | `ERROR_INVALID_LENGTH` |
| 3 | a blocked word | `ERROR_GENERIC_NAME` |
| 4 | a name mismatch | `ERROR_NAME_MISMATCH` |

In this bank the signature is `validate_businesses(csv_data, part=5)`. The extra argument picks how many parts are in force, so that one function can be tested against all five examples.

## Examples

Examples 1 to 5 are the source's data. Examples 6 and 7 are mine, although the name in Example 6 comes from a source hint.

**Example 1 (Part 1):**

```
col1,col2,col3,col4,col5,col6
BIZ001,Pawsome Pets Inc.,pawsomepets.com,Pawsome,PAWSOME PETS INC,Premium pet supplies
BIZ002,Bean Bliss Coffee,beanbliss.com,,,Artisan coffee roasters
BIZ003,,,,,
BIZ004,Tech Solutions,techsol.io,Tech,TECH SOLUTIONS,Software consulting
```

The output is below. The third line ends with one space after the colon, because the name is blank.

```
VERIFIED: Pawsome Pets Inc.
NOT VERIFIED: Bean Bliss Coffee
NOT VERIFIED: 
VERIFIED: Tech Solutions
```

**Example 2 (Part 2):**

```
col1,col2,col3,col4,col5,col6
BIZ001,Pawsome Pets Inc.,pawsomepets.com,Pawsome,PAWSOME PETS INC,Premium pet supplies
BIZ002,Bean Bliss Coffee,beanbliss.com,Bean,Bean,Artisan coffee roasters
BIZ003,Oakridge Furniture,oakridge.com,Oak,OAKRIDGE CUSTOM WOODWORKING AND FURNITURE EMPORIUM,Custom furniture
BIZ004,Tech Solutions,techsol.io,Tech,ITCS,Software consulting
```

The lengths of col5 are 16, 4, 50 and 4, so only the first business passes.

```
VERIFIED: Pawsome Pets Inc.
NOT VERIFIED: Bean Bliss Coffee
NOT VERIFIED: Oakridge Furniture
NOT VERIFIED: Tech Solutions
```

**Example 3 (Part 3):**

```
col1,col2,col3,col4,col5,col6
BIZ001,Pawsome Pets Inc.,pawsomepets.com,Pawsome,PAWSOME PETS INC,Premium pet supplies
BIZ002,Global Goods Market,globalgoods.com,Global,ONLINE STORE,Various products
BIZ003,Northwest Tech,nwtech.com,NW Tech,NORTHWEST INNOVATION TECH,Technology solutions
BIZ004,Sweet Dreams,sweetdreams.com,Sweet,SWEET DREAMS CREAMERY,Ice cream shop
```

The last business passes because its "shop" is in col6.

```
VERIFIED: Pawsome Pets Inc.
NOT VERIFIED: Global Goods Market
VERIFIED: Northwest Tech
VERIFIED: Sweet Dreams
```

**Example 4 (Part 4):**

```
col1,col2,col3,col4,col5,col6
BIZ001,land water,landwater.com,land,land water LLC,Environmental services
BIZ002,Acme Global Trading,acme.com,Acme,XYZ ENTERPRISES,Import export services
BIZ003,Maple Ridge Bakery,maplebakery.com,Maple,MAPLE RIDGE BAKERY LLC,Artisan baked goods
BIZ004,Innovation Labs Inc,innovlabs.com,Labs,INNOVATION RESEARCH,R&D services
```

The match rates are 100%, 33%, 100% and 100%. The last name takes "Labs" from col4 and "Innovation" from col5.

```
VERIFIED: land water
NOT VERIFIED: Acme Global Trading
VERIFIED: Maple Ridge Bakery
VERIFIED: Innovation Labs Inc
```

**Example 5 (Part 5):**

```
col1,col2,col3,col4,col5,col6
BIZ001,Pawsome Pets Inc.,pawsomepets.com,Pawsome,PAWSOME PETS INC,Premium pet supplies
BIZ002,Bean Bliss Coffee,beanbliss.com,,,Artisan coffee roasters
BIZ003,Short Name,short.com,Short,SHRT,Products
BIZ004,Generic Store,generic.com,Store,RETAIL,Various items
BIZ005,Mismatched Corp,mismatch.com,Wrong,DIFFERENT BUSINESS,Services
```

```
VERIFIED: Pawsome Pets Inc.
ERROR_MISSING_FIELDS: Bean Bliss Coffee
ERROR_INVALID_LENGTH: Short Name
ERROR_GENERIC_NAME: Generic Store
ERROR_NAME_MISMATCH: Mismatched Corp
```

**Example 6 (Part 5, mine):** A quoted field may hold a comma.

```
col1,col2,col3,col4,col5,col6
B1,"Smith, Jones, and Co",sj.com,Smith,"SMITH, JONES, LEGAL",Law
```

The output is `VERIFIED: Smith, Jones, and Co`. Two of the four name words, `smith,` and `jones,`, appear in col5.

**Example 7 (Part 5, mine):** Several rules fail at once, and the first one decides.

```
col1,col2,col3,col4,col5,col6
B1,Acme,a.com,Other,THE BIGGEST RETAIL SHOP IN THE WHOLE TOWN,Things
```

The output is `ERROR_INVALID_LENGTH: Acme`, even though col5 also holds blocked words and does not match the name.

## Constraints

The source gives no size limits. This bank uses these.

- The input can hold up to about 100,000 rows.
- Fields are Unicode text.
- `part` is an integer from 1 to 5. Any other value raises `ValueError`.
- Use the standard library only.

## Variants

1. **Phone-screen version (source, short notes only):** Write `validate_phone_screen(csv_data, whole_word=False)`. It differs from the main version in these ways.
   - A row with no business name is skipped and gives no output line.
   - A named business must have values in the other required columns.
   - The field with a length limit accepts 5 to 32 characters, and spaces are counted. The notes do not name the field.
   - A description with a banned word or phrase is rejected. One candidate matched substrings, and the notes say to confirm whether whole words are required.
   - At least half of the name words must appear in a field that resembles a nickname, after suffixes such as LLC and Inc are ignored.
   - The output uses verified or not verified, in input order.
   - The checks were grouped into four parts. The requirements of the fourth part are not given.
2. **New grad team screen, 2027 (source, notes only):** The slot was 60 minutes, and about 45 were left for code after introductions and questions. The input format was different from the widely shared copies of this problem, and adapting to it took a lot of the time. The new format is not described. The candidate finished two parts, was praised for communication and code design, and was still rejected.
3. **Whole-word blocking (raised by a source question):** Write `contains_blocked_term(description, whole_word=False)`. With `whole_word=True`, "WORKSHOP" must not count as "SHOP".
4. **Punctuation in names (raised by a source question):** Write `name_matches(name, short_description, full_description, ignore_punctuation=False)`. With `ignore_punctuation=True`, "Ben & Jerry's" must match "BEN JERRYS", and "Inc." must be ignored like "Inc".
5. **Large files (raised by a source hint):** Write `validate_stream(lines, part=5)`. It takes any iterable of text lines and yields the output lines without holding the whole file in memory.

## Follow-ups

All of these come from the source.

1. Which edge cases would break the code?
2. Can you trust the CSV format, or should you check for errors?
3. What happens when a row lacks whole columns, and what do you print when the name is empty?
4. Do special characters count as empty?
5. Does a blocked word count when it is part of another word, such as SHOP inside WORKSHOP?
6. Are there other words to block, and should other columns be checked?
7. Can col4 and col5 be combined for the name check?
8. How do you handle punctuation, as in "Ben & Jerry's"?
9. What if the name has no words left after "LLC" is removed?
10. How do you handle abbreviations, such as "IBM" for "International Business Machines"?
11. What if the file is too large for memory?
12. What if a user puts SQL or HTML into a field?

## Assumptions

Each line settles a point that the source leaves open. "Source code" means the sample program on the question page.

1. **Return value:** The function returns the lines joined with `\n` and no final newline, as the source code does. An input with no business rows returns an empty string.
2. **Wrong number of columns:** A row that does not have exactly six fields fails the Part 1 rule, as in the source code. Its name is the second field, or blank when there is no second field.
3. **Blank lines:** A line that is empty or holds only whitespace is skipped, and so is a line that holds only an empty quoted field (`""`). This includes blank lines before the header. A line such as `,,,,,` is a real row and fails.
4. **Header:** The first line that is not blank is the header. Its contents are not checked.
5. **Quoting:** Quoted fields follow the usual CSV rules, so a comma inside quotes is data. The source code splits on commas, and its hints ask for a real parser. The opening quote must come directly after the comma. A quoted field that is never closed, or that has text after its closing quote, raises `ValueError`.
6. **Printed name:** The name is printed after trimming. A line break inside a quoted name is printed as one space, so that each business still gives one line.
7. **Whitespace:** Trimming and splitting use Python's definition of whitespace, which includes tabs and the no-break space. A zero-width space counts as text.
8. **Special characters:** Any character that is not whitespace counts as text, so a field that holds only `-` is not empty.
9. **Length:** The length is the number of Unicode code points. Spaces inside the text count. Lengths 5 and 31 pass, and 4 and 32 fail.
10. **Blocked words:** A term matches anywhere in col5, even inside a longer word, as in the source code. "WORKSHOP" is therefore blocked by default. The space in a two-word term must be exactly one space.
11. **Whole words:** With `whole_word=True`, the characters directly before and after the term must not be letters or digits. An underscore or a hyphen is a valid edge.
12. **Repeated name words:** Each different word counts once, as in the source code. "New New York" has two words.
13. **Exactly half:** A rate of exactly 50% passes.
14. **Suffixes:** Only the whole words "LLC" and "Inc" are ignored, in any case. "Inc." with a period stays a normal word, as in the source code.
15. **No words left:** A name with no words after the suffixes are removed fails the name match, as in the source code.
16. **Ignoring punctuation:** With `ignore_punctuation=True`, every character that is not a letter or digit is deleted from each word, and a word with nothing left is dropped. Accented letters written in two ways count as equal.
17. **Phone-screen fields:** The length limit applies to col5 before trimming, because the notes count spaces. The blocked words also apply to col5. The nickname field is col4, and col5 does not help the name match. "Inc." with a period still counts as a word here, so "Pawsome Pets Inc." with the nickname "Pawsome" matches one word of three and fails. The fourth part is not implemented, because nothing is known about it.
