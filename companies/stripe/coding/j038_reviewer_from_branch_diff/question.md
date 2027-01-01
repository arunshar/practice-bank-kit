# j038: Review assignment from a branch diff (JGit)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, an integration round in Java | **Reported:** May 2026 (last asked 23 May 2026) | **Mentions:** 1 (the source calls it a single report)

**Source:** a reported Stripe interview (May 2026). The source gives the three steps of the task, the language, the JGit library and some advice on setup. It mentions a Part 1, so the round probably has more parts, but it does not describe them. It shows no code and no data. The signatures, the CSV layout, the examples, the variants, the follow-ups and every rule under Assumptions are mine.

## Problem

A team wants each pull request to get a reviewer automatically. You have a git repository with two branches, and a CSV file that says who owns each file. Compare the two branches and list the files that changed. Then name the person whose files appear most often in that list.

The reported round uses Java and the JGit library to compare the branches. In this Python version, each branch is a dictionary that maps a file path to the file's content. Variant 4 runs on a real repository.

- `changed_files(base, head) -> list[str]` returns the paths that differ between the two branches, in sorted order.
- `parse_owners(csv_text) -> dict[str, str]` reads the ownership file and maps each path to its owner.
- `pick_reviewer(base, head, owners_csv) -> str | None` returns the chosen owner.

A file counts as changed when it was added, deleted or modified. Each file in the CSV has one owner.

## Examples

The source shows no examples. All of these are mine.

**Example 1:**

```
base = {"api/pay.py": "v1", "api/refund.py": "v1", "web/home.js": "v1", "README.md": "v1"}
head = {"api/pay.py": "v2", "web/home.js": "v2", "README.md": "v1", "api/tax.py": "v1"}

owners_csv:
path,owner
api/pay.py,alice
api/refund.py,alice
api/tax.py,bob
web/home.js,bob
README.md,carol

changed_files(base, head) = ["api/pay.py", "api/refund.py", "api/tax.py", "web/home.js"]
pick_reviewer(base, head, owners_csv) = "alice"
```

`api/refund.py` was deleted and `api/tax.py` was added. Alice and Bob own two changed files each, and the tie goes to the name that sorts first.

**Example 2:** The branches are `base = {"a.txt": "1", "b.txt": "1", "c.txt": "1"}` and `head = {"a.txt": "2", "b.txt": "2", "c.txt": "2"}`. The CSV gives `a.txt` to `zoe`, `b.txt` to `zoe` and `c.txt` to `amy`. The result is `"zoe"`, who owns two of the three files.

**Example 3:** The two branches are equal. `changed_files` returns `[]`, and `pick_reviewer` returns `None`.

**Example 4:** The only changed file is `notes.txt`, and the CSV does not list it. `pick_reviewer` returns `None`.

## Constraints

- The source states no size limits.
- Both snapshots and the CSV fit in memory.
- Paths are relative to the root of the bank and use `/`. Paths and owner names are case-sensitive.
- The Python version uses only the standard library. Variant 4 also needs the `git` program.

## Before the round

- The source warns that the official JGit site and its getting-started pages have been down at times. One candidate had correct code, but a small mistake in the JGit setup stopped Part 1 from running. Prepare a project that builds and runs on your machine.
- Ask your recruiter which Java version the starter code uses and whether Python is allowed.

## Variants

The source lists no variants. These four are mine.

1. **Folder ownership:** A CSV path that ends in `/` now covers every file below that folder, at any depth. The path `/` alone covers the whole repository. The most specific rule decides: an exact file rule comes first, and then the deepest folder. Write `owner_of(path, rules) -> str | None` and `pick_reviewer_with_folders(base, head, rules_csv) -> str | None`. For example, take the rules `/` to `root`, `api/` to `alice` and `api/pay.py` to `bob`. Then `api/pay.py` belongs to `bob`, `api/v2/x.py` belongs to `alice` and `apis/x.py` belongs to `root`.
2. **Ranked reviewers:** Write `rank_reviewers(changed, owners, author=None, limit=None) -> list[tuple[str, int]]`. It returns pairs of an owner and a file count, best first. The author of the pull request never appears, and `limit` caps the length of the list.
3. **Moved files:** A file that moved without an edit should count once. Write `changed_files_with_renames(base, head)`, which returns `(old_path, new_path)` pairs. An added file has `None` as its old path, and a deleted file has `None` as its new path. Then write `pick_reviewer_with_renames(base, head, owners_csv)`. It credits the owner of the old path, or the owner of the new path when the old one has no owner.
4. **A real repository:** Write `changed_files_git(repo_dir, base_ref, head_ref, from_merge_base=False) -> list[str]`. It compares two branches of a repository on disk. With `from_merge_base=True`, it compares the head branch with the commit where the two branches split, so later work on the base branch is left out.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How would you do the comparison with JGit in Java?
2. Should a pull request compare the two branch tips, or start from the commit where they split?
3. How would you treat a file that moved and was also edited?
4. One owner has most of the files and gets every review. How would you spread the load?
5. Is the number of files a good measure? What else could you count?
6. How would you treat a file with several owners, or a file with none?
7. The CSV itself is in the repository. Which version of it should you read?
8. How would you run this as a service that reacts to each pull request?
9. How would you test the Java version in the interview?

## Assumptions

1. **Which comparison:** The base problem compares the two branch tips directly, because the report says that two branches are compared. Variant 4 offers the comparison from the split point.
2. **Changed:** A file is changed when it exists in only one branch or when its contents differ. Contents are compared exactly, so a change in white space counts. An empty file differs from a missing file.
3. **CSV layout:** The first line that is not blank must be the header `path,owner`, in that order. Letter case and spaces around the header names do not matter. Each later line has exactly two fields.
4. **CSV details:** Blank lines are skipped, and a leading byte order mark is ignored. Quoted fields follow the usual CSV rules. Spaces around an owner are removed. Spaces in a path are kept, because git allows them.
5. **Bad CSV:** `parse_owners` raises `ValueError` for a missing or wrong header, a wrong number of fields, an empty path, an empty owner or broken quotes. It also rejects a path that starts with `/`, except the single path `/` from Variant 1.
6. **Repeated path:** The same path with the same owner is harmless. The same path with two owners raises `ValueError`.
7. **Match rule:** The base problem matches the exact path. Folder rules work only in Variant 1, where `src/` does not cover `src2/a.py`.
8. **Files without an owner:** They are ignored. When no changed file has an owner, the result is `None`.
9. **Tie rule:** Among owners with the same count, the name that sorts first in Python's string order wins. Upper-case letters therefore come before lower-case ones.
10. **Moves in the base problem:** A moved file counts as one deleted path and one added path. Each path is credited to its own owner.
11. **Moves in Variant 3:** Only an exact copy of the content counts as a move. The old path must be gone from the head branch, and the new path must be absent from the base branch. When several files share the same content, the sorted old paths are paired with the sorted new paths, and leftover paths stay added or deleted. Empty files follow the same rule. The pairs are sorted by new path, and a deleted file is placed by its old path.
12. **Ranking in Variant 2:** The order is by count from high to low, and then by name. A path that appears twice in `changed` counts once. The author is removed before the limit applies. A limit of 0 gives an empty list, and a negative limit raises `ValueError`.
13. **Empty path in Variant 1:** `owner_of` raises `ValueError` for an empty path.
14. **Git errors in Variant 4:** An empty reference, a reference that starts with `-` or `^` and a reference that contains `..` raise `ValueError`. So does a reference that does not name exactly one commit, such as an unknown branch, and every other comparison that git refuses.
