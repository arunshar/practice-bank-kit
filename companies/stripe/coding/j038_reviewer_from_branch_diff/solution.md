# j038: Review assignment from a branch diff (solution)

The source gives the task in three steps and shows no examples. This solution follows the Assumptions list of question.md.

**Set up JGit before the round:** The report names setup as the thing that stopped a candidate with correct code. I have not run these steps.

1. Ask the recruiter for the Java version, the build tool and the JGit version, and ask whether the starter project brings the dependency.
2. Create a small Maven or Gradle project with the dependency `org.eclipse.jgit:org.eclipse.jgit`. Match its major version to your Java. As far as I know, version 7 needs Java 17, version 6 needs Java 11 and version 5 runs on Java 8.
3. Build it once while you are online, so that the library is in your local cache. Save a copy of the API documentation, because the official pages can be down.
4. Make a test repository with two branches that add, edit, delete and move a file. Run the Java code of Follow-up 1 on it from a fresh terminal. Compare its list with `git diff --name-only --no-renames main feature`.
5. Check three common faults. The folder that you open must be the repository or its `.git` folder. A branch that exists only on the remote resolves as `origin/feature` and not as `feature`. The editor must use the same Java version as the build tool.

**Clarifying questions:**
- Which parts follow after the first one? The source mentions a Part 1 and describes no later part. Keep the three steps in separate functions, so that a new rule touches only one of them.
- What are the CSV columns, and does a row name a file or a folder? We take `path,owner` with exact file paths. Variant 1 adds folders.
- Who wins when two owners have the same count? The name that sorts first wins, so the result is the same on every run.
- What happens to a changed file that has no owner? We ignore it, and we return `None` when nothing remains.
- Do added and deleted files count? We count both, and a deleted file is looked up by its old path.
- Does a moved file count once or twice? It counts as two paths in the base problem and once in Variant 3.
- Do we compare the two branch tips, or start from the commit where they split? The base problem compares the tips, and Variant 4 offers both.
- Can the author of the pull request be chosen? The base problem has no author. Variant 2 removes the author.

**Brute force:** Build the union of the paths and compare the two branches for each path. For every owner, scan the whole list of changed files and count the files of that owner. With $c$ changed files and $k$ owners, the counting costs $O(kc)$ time.

**Optimal approach:** The key insight is that the task is three separate steps: a set difference, a dictionary lookup and a count. Each step needs one pass, and only the first step depends on git.

1. Compare the snapshots. Keep a path from the base when the head lacks it or has other content. Then add each head path that the base lacks.
2. Parse the CSV with a real CSV parser into a dictionary from path to owner. Report bad rows at once.
3. Look up the owner of each changed path, skip the paths without an owner, and count per owner.
4. Take the smallest key `(-count, name)`. This picks the highest count and then the first name, with no sort.

This split also helps in the reported round. Steps 2 to 4 are plain functions that you can test without a repository, and only step 1 changes when JGit supplies the list.

**Why it is optimal:** Suppose that both branches are equal, every file has an owner, and an algorithm skips the content of one file. That content could differ between the branches, and the right answer would then be the owner of that file and not `None`. The algorithm cannot tell the two cases apart, so it must read every file. A skipped CSV row could be malformed or could name a second owner, so every row must be read too. The time is therefore at least linear in the input, and this solution reaches that bound in expectation.

This argument covers plain dictionaries of contents. A real repository stores a hash for each file and each folder. Git skips a folder whose hash is the same in both trees, so its comparison can touch far less than the whole repository.

**Complexity:** Let $n$ be the number of paths in both snapshots and $L$ the total length of the contents. Let $r$ be the number of CSV rows, $c$ the number of changed files and $k$ the number of owners. Path and name lengths count as constant.

| Step | Time | Extra space |
|---|---|---|
| Compare the snapshots | $O(n + L)$ expected | $O(c)$ |
| Parse the CSV | $O(r)$ expected | $O(r)$ |
| Count and choose | $O(c)$ expected | $O(k)$ |
| `changed_files` in sorted order | $O(n + L + c \log c)$ expected | $O(c)$ |

**Variants:**
1. **Folder ownership:** For `a/b/c.py`, look up the exact path, then `a/b/`, then `a/`, then `/`. The first hit is the most specific rule. A path with $d$ folders costs $d + 2$ lookups at most, however many rules exist. The slash stays in the key, so `src/` does not match `src2/a.py`. The method is a loop, so a deep path is safe.
2. **Ranked reviewers:** Count once, remove the author, and sort by `(-count, name)`. This costs $O(c + k \log k)$. With a small limit $m$, `heapq.nsmallest` brings the last part to $O(k \log m)$.
3. **Moved files:** Group the deleted paths by content. For each added path, take one deleted path with the same content. A dictionary makes this expected $O(n + L)$ work plus the sorts. Comparing every deleted path with every added path would cost their product.
4. **A real repository:** `git diff --name-only -z` gives the list. The option `-z` ends each path with a zero byte, so spaces and accents arrive unquoted. The option `--no-renames` lists both paths of a move, as in the base problem. The form `A...B` starts at the split point. The suffix `^{commit}` on each name makes git refuse a name that stands for a file or for several commits. Without it, `main^!` gives a wrong list and no error. Git also reports a file when only its mode changes, for example when it becomes executable. The dictionary version cannot see that.

**Follow-ups:**
1. **JGit in Java:** Open the repository, resolve both branches, and let `DiffFormatter.scan` compare the two commits. A `DiffEntry` has an old path and a new path. The unused side holds `/dev/null`, so a deleted file must use its old path. I have not compiled or run the code below. Check the calls against your JGit version before the interview. The second method is also the Java practice that the source suggests: count files per owner in a `Map<String, Integer>` and return the largest.

   ```java
   import java.io.*;
   import java.util.*;
   import org.eclipse.jgit.api.Git;
   import org.eclipse.jgit.diff.*;
   import org.eclipse.jgit.lib.*;
   import org.eclipse.jgit.util.io.DisabledOutputStream;

   final class ReviewAssigner {
     static Set<String> changedFiles(File dir, String base, String head) throws IOException {
       try (Git git = Git.open(dir);
            DiffFormatter diff = new DiffFormatter(DisabledOutputStream.INSTANCE)) {
         Repository repo = git.getRepository();
         ObjectId from = commit(repo, base);
         ObjectId to = commit(repo, head);
         diff.setRepository(repo);
         diff.setDetectRenames(false);  // A move is one deleted and one added path.
         Set<String> paths = new TreeSet<>();
         for (DiffEntry e : diff.scan(from, to)) {
           boolean deleted = e.getChangeType() == DiffEntry.ChangeType.DELETE;
           paths.add(deleted ? e.getOldPath() : e.getNewPath());
         }
         return paths;
       }
     }

     private static ObjectId commit(Repository repo, String name) throws IOException {
       ObjectId id = repo.resolve(name + "^{commit}");
       if (id == null) throw new IllegalArgumentException("unknown branch: " + name);
       return id;
     }

     static Optional<String> pickReviewer(Set<String> changed, Map<String, String> owners) {
       Map<String, Integer> counts = new TreeMap<>();  // The names stay in sorted order.
       for (String path : changed) {
         String owner = owners.get(path);
         if (owner != null) counts.merge(owner, 1, Integer::sum);
       }
       String best = null;
       for (String owner : counts.keySet()) {
         // Only a strictly larger count replaces the best, so the first name wins a tie.
         if (best == null || counts.get(owner) > counts.get(best)) best = owner;
       }
       return Optional.ofNullable(best);
     }
   }
   ```

   To run it cold, add a `main` method that prints `changedFiles(new File(args[0]), args[1], args[2])`. Read the CSV with the library that the project already has. `line.split(",")` breaks on quoted fields, so say that aloud if you use it to save time.
2. **Tips or split point:** A pull request normally shows the work since the split, so the split point is the better default for review. With a tip comparison, new commits on the base branch look like changes of the author, and the wrong owner can win. In JGit, a `RevWalk` with `RevFilter.MERGE_BASE` and both commits marked as starts returns the split commit. Branches with unrelated histories have none, and the code must handle that case.
3. **Moved and edited:** Exact matching misses this case. Git compares the contents of deleted and added files and calls a pair a move when they are similar enough. Its default threshold is 50 percent. In JGit, call `setDetectRenames(true)` on the formatter. The result is a guess, so I would credit one owner for the pair and never drop the file.
4. **Spreading the load:** Keep the ranking from Variant 2 and choose among the top few. Prefer the owner with the fewest open reviews, and skip people who are away. A cap on open reviews per person is easy to explain. Record the reason for each choice, so that people can question it.
5. **Better measures:** A one-line edit and a new module count the same today. Changed lines are a finer measure, but generated files and lock files then need an exclusion list. Recent authorship of the changed lines points at people who know the code now. I would start with the file count and compare measures on past pull requests by checking who really reviewed them.
6. **Several owners or none:** With several owners, credit each of them with the file, or credit the team and let the team choose a member. For a file with none, fall back to a folder rule and then to a default owner. Report unowned files, because they show gaps in the ownership file.
7. **Which version of the CSV:** Read it from the base branch. If the head version counted, an author could edit the file and choose the reviewer. A change to the ownership file should itself need approval from its current owner.
8. **As a service:** A webhook puts each event on a queue, and a worker fetches the two commits and runs this code. Make the job safe to repeat by keying it on the pull request and the head commit. Later pushes should keep the current reviewer unless the ownership has clearly changed. When the ownership file is broken, use a default reviewer and raise an alert.
9. **Testing the Java version:** Test the counting with plain sets and maps first. Then create a temporary repository in the test, commit on two branches, and check an added, an edited, a deleted and a moved file. The Python tests here do the same with the `git` program.

**Pitfalls:**
- Meeting JGit for the first time in the round. A wrong version or a missing dependency costs more time than the whole count.
- Reading only the new path of a `DiffEntry` turns each deleted file into `/dev/null`.
- Testing with `base.get(path) != head.get(path, "")` confuses an empty file with a missing one.
- Matching a folder with `startswith("src")` also catches `src2/`.
- Returning the first maximum of an unordered map gives a result that can change between runs.
- Passing a branch name straight to a command line lets a name such as `--output=x` act as an option.
- Forgetting to close the repository, the formatter or the walk leaks resources in Java. Use try-with-resources.

**How to say it in the interview:**
1. "I will confirm the CSV layout, the tie rule, and what to do with files that have no owner."
2. "I split the work into three parts: list the changed files, load the owners, and count. Only the first part touches the git library."
3. "I will write the counting first and check it with a small map from owner to count. Then I will connect the JGit comparison, which I have tried on a small repository before."
4. "I print the raw list of changes early, so I can see how an added, a deleted and a moved file look."
5. "The highest count wins, and the first name breaks a tie, so the result is stable. The work is linear in the input."
6. "Next I would compare from the split point, add folder rules, and leave out the author."
