# j013: Business account verification (KYC) from CSV, solution

**Clarifying questions:**

- Can a field hold a quoted comma, or may I split on commas? I will use a real CSV parser either way.
- What do I print for a row with missing columns, or with no name? The main version keeps the row, and the phone-screen version skips it.
- Are both ends of the length range allowed, and is the length taken after trimming? The reports disagree on 31 or 32 characters.
- Does SHOP block WORKSHOP, or must the term be a whole word?
- Which columns count for the name match, and does "Inc." with a period count as "Inc"?
- When several rules fail, do I report only the first one?

**Brute force:** Write a new function for each part. Each function splits the text again and repeats all earlier checks. For the name match, compare each name word with each description word. With $a$ name words and $b$ description words, one row costs $O(a \cdot b)$ word comparisons. The answer is correct, but the copied checks make every new part slower to write and easier to break.

**Optimal approach:** Separate three jobs, which are reading rows, checking rules and printing lines.

1. **Read:** `csv.reader` yields the fields of one row at a time. The code skips blank lines and the header.
2. **Check:** The rules sit in one ordered table of pairs. Each pair holds an error code and a test that a good row passes. The first test that fails gives the code.
3. **Print:** Parts 1 to 4 print `NOT VERIFIED`, and Part 5 prints the code from the table.

The key insight is that Part $k$ only adds row $k$ to the table, for $k \le 4$. Part 5 needs no new rule, because the table already knows which test failed first. The order also makes the later rules safe. They read col4 and col5 by index, and rule 1 has already proved that six fields exist.

The name match puts the words of each field in a set. The union of the col4 and col5 sets is intersected with the name set, so a word that appears in both columns counts once. The test for half is $2 \cdot matches \ge words$, which uses only integers.

**Why it is optimal:** The running time is linear in the input, and no correct algorithm can beat that in the worst case. Take an input with no quotes where every business is verified. Suppose an algorithm never reads some character of a business row.

- If that character is ordinary text, changing it to a comma gives the row seven fields.
- If it is a comma, changing it to a letter gives the row five fields.
- If it is the line break between two rows, changing it to a letter joins the two rows.

Each change alters the correct output, but the algorithm would give the same answer as before. It must therefore read all of those characters.

**Complexity:** Let $N$ be the number of characters in the input and $n$ the number of rows.

- **Time:** The expected time is $O(N)$. Expected is the right word because Python sets use hashing. The blocked-word check is linear in the length of col5, because there are five short, fixed terms. Rule 2 limits only the trimmed text, so outer spaces can still make the raw field long.
- **Space:** `validate_businesses` uses $O(N)$ for the text and the output. `validate_stream` holds only the current row, so its extra space is $O(L)$ for a longest row of $L$ characters.

**Variants:**

1. **Phone-screen version:** `validate_phone_screen` uses the same reader and the same helpers. It skips a row with no name, checks the untrimmed col5 against 5 to 32 characters, and matches the name against col4 only. I would confirm all three choices, because the source notes do not name the fields. The fourth part of that screen is unknown, so I did not guess it.
2. **New grad team screen:** The new input format is not described, so there is nothing to code. The lesson is to read the CSV contract again before typing. Column positions are constants at the top of `solution.py`, so a new column order changes three numbers. The report of a rejection after two finished parts suggests that speed matters. A separate trend report says that three finished parts are generally enough in a screen.
3. **Whole-word blocking:** The pattern asks that no letter or digit comes directly before or after the term. "pet-shop" is still blocked, and "WORKSHOP" passes. Splitting into words would not be enough by itself, because two of the terms hold a space.
4. **Punctuation in names:** The option deletes every character that is not a letter or digit from each word. "Jerry's" becomes `jerrys`, "Inc." becomes `inc` and is ignored, and "&" disappears. NFC normalization runs first, so an accent stored as a separate character is not deleted.
5. **Large files:** `validate_stream` takes any iterable of lines, such as an open file. Open the file with `newline=""`, so that the CSV reader sees line breaks inside quoted fields.

**Follow-ups:**

1. **Edge cases:** The main ones are blank lines, missing or extra columns, fields of only spaces, commas and line breaks inside quotes, Windows line endings, lengths 4, 5, 31 and 32, a match of exactly 50%, and a name that is only "Inc". Accents and emojis in names are ordinary text, but their length can surprise you, because the code counts code points. The tests cover each of these.
2. **Trust in the format:** I would not trust it, because users type these fields. A bad column count fails one row. An unclosed quote is different, because it can swallow all the businesses after it. The code raises `ValueError` for that case, so the batch stops and nobody is lost silently. A production job could instead send the file to a review queue.
3. **Missing columns and empty names:** The row fails with `ERROR_MISSING_FIELDS`. The line prints the second field when it exists and a blank otherwise. In production I would also print the business ID, because a blank name does not tell the user which row failed.
4. **Special characters as empty:** The rule says "text", so `-` counts as filled. If placeholders such as `-` or `N/A` are common, I would add an explicit list of them, since each one is a product decision.
5. **SHOP inside WORKSHOP:** Substring matching rejects honest names such as "WORKSHOP" and "RETAILER". Whole-word matching lets "MYSHOP" through. For a fraud check with human review behind it, I would start with whole words and measure both error types. The base code uses substrings because the source does.
6. **More words or columns:** The terms belong in configuration, so that a policy team can change them without a release. With thousands of terms, I would use the Aho–Corasick algorithm, which finds all terms in one pass over the text. Checking col6 would fail Example 3, where "Ice cream shop" is a normal product description.
7. **Combining col4 and col5:** Yes. The rule accepts a word from either column, so the union of the two word sets is exactly the rule. Example 4 needs this, because "Labs" is only in col4 and "Innovation" is only in col5. Do not join the two strings without a space, because that would create a false word at the seam.
8. **Punctuation:** The base rule splits on whitespace, so "Jerry's" and "JERRYS" differ and "&" counts as a word. The `ignore_punctuation` option fixes both. The cost is that different names can become equal, such as "Co-op" and "Coop". The option is also unsafe for scripts such as Hindi, because Python does not count vowel signs as letters and the code deletes them.
9. **No words left:** The match rate would be zero divided by zero. The code returns a mismatch, so a person must look at the account. Passing it would let a business named "LLC" skip the check.
10. **Abbreviations:** I would add a second test that builds the initials of the name and looks for them in the descriptions. Initials are short and collide often, so I would send such a match to review and not verify it directly. Known brands can use a small alias table.
11. **Files larger than memory:** Use `validate_stream` on the open file and write each line as it comes. Rows are independent, so workers can also process separate files in parallel. Cutting one file into chunks is harder, because a line break may sit inside a quoted field.
12. **SQL or HTML in fields:** The validator should not try to clean such text. The code that stores it uses parameterized queries, and the page that shows it escapes HTML. This output has its own injection risk. A quoted name with a line break could add a fake `VERIFIED:` line, so the code prints line breaks as spaces.

**Pitfalls:**

- `line.split(",")` breaks "Smith, Jones, and Co" into three fields.
- Reading `fields[4]` before checking the column count raises `IndexError` on a short row.
- `not all(fields)` without trimming accepts a field of only spaces.
- The error order matters. A row with a 41-character description that also says RETAIL is a length error.
- A list of name words and a set of name words give different rates when a word repeats. "New New York" against "York" is one of two with a set, and one of three with a list.
- "Inc." with a period is not "Inc" under the literal rule. "Pawsome Pets Inc." still passes the main version at two of three words. It fails the phone-screen version, where the nickname "Pawsome" gives one of three.
- The sample program on the source page has a separate version for quoted commas. That version drops rows with a wrong column count without printing anything, which conflicts with the rule of one line per business. This code prints them as failures.
- All five source examples agree with this code, so none of them needs a correction.

**How to say it in the interview:**

1. "I will read the CSV rules back to you first, including quotes, missing columns and empty names."
2. "I will keep reading, checking and printing apart, because you told me that more rules are coming."
3. "Part 1 needs six fields that are not empty after trimming. I will run your example before I go on."
4. "Each new rule is one more row in an ordered table. Rule 1 comes first, so later rules can read the columns safely."
5. "For names I compare sets of lowercase words, and I use integers for the 50% test. I am counting repeated words once, so please tell me if you want something else."
6. "Part 5 only prints the code of the first failed rule. The whole run is linear in the input size, and the same code can stream a large file."
