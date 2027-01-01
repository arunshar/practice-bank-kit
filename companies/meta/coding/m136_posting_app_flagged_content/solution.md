# m136: Solution

**Clarifying questions:**

- Who should see the warning: the author before posting, the readers, or both?
- Which policies exist, who owns the term list, and how often does it change?
- Should a mask hide the text from the client completely, or only on the screen?
- Which error costs more, a missed violation or a wrong flag on a harmless post?
- Does a flagged post stay up, wait for a person, or disappear?
- How do I run the app and its tests, and which files should I leave alone?
- Which AI tools are fine, and may I add packages?

**What the source reports:** The live additions carry more weight than the solo result, in the view of one candidate. The source page also advises you to practice shipping a small Node and React feature in under one hour with an AI coding tool: scaffold it, let the AI write the first pass, then run it to check it. It also suggests a fixed plan for moderation: a blocklist, a light classifier, a review queue for people and a threshold per policy. The practice version follows that plan.

**Brute force:** Try every substring of the text, check its two edges, split it into words and compare it with every term. With text length $n$ and total rule length $B$, this costs $O(n^2 (n + B))$ time before the final sort. The tests use it as the reference.

One combined regular expression is the version that an AI tool often writes first. It returns matches that do not overlap. For `Free  money now`, the pattern `free\s+money|money` reports the phrase only, so the mask on `money` is lost.

**Optimal approach:** Separate three jobs: find the flags, turn them into display runs, and store posts.

1. **Find:** Split the text into case-folded words, and keep the original start and end of each word. Store the terms in a trie whose edges are whole words. From each word of the text, walk down the trie while the next word follows after whitespace only. Each finished term on the walk gives its flags.
2. **Display:** Add 1 at the start and subtract 1 at the end of each flag, in one array per action. One pass keeps the two running counts, so it knows for each character whether a mask or a warning covers it. Mask wins. Cut a new segment when the kind changes.
3. **Store:** Keep the raw text on the server, and store the rendered result next to it. The preview, the post calls and the feed return only the rendered result, and only the review call returns the raw text.

The back end must do the masking. If the browser does it, the raw text is still in the network response, and a direct API call skips the check.

**Why it is optimal:** In the worst case a detector must read all $n$ characters, because a character that it skips could complete or break a term. It must also write all $F$ flags. The trie walk adds a factor $L$, the number of words in the longest term, and a final sort. For short terms this is close to linear. An Aho–Corasick automaton over words would remove the factor $L$. I would mention it and keep the trie, because I expect terms of a few words and the trie is easier to explain and change live.

**Complexity:** All bounds are expected, because they use hashing. Policy names count as constant length. $E$ is the number of posts that the feed examines, hidden ones included. $N$ is the total text length of all posts. $Q$ is the number of entries in the review heap. A look-alike table doubles the reading work, and the bounds stay the same.

| Operation | Time |
|---|---|
| Build a `Detector` | $O(B)$ |
| `find_flags` | $O(nL + F \log F)$ |
| `to_segments` | $O(n + F)$ |
| `preview` | $O(nL + F \log F)$ |
| `create_post` | as `preview`, plus $O(\log Q)$, the scorer call and $O(K \log K)$ for $K$ policies with thresholds |
| `get_post`, `moderate` | $O(1)$ |
| `feed` | $O(E)$ |
| `next_review` | $O(1)$, plus $O(\log Q)$ for each decided entry that it drops |
| `replace_rules` | $O(B + NL + F_{all} \log F_{all})$, where $F_{all}$ counts the flags of all posts |

The space is $O(N + B)$ plus the stored warning names. Rendering one text uses $O(n + F)$ extra space.

**Variants:**

- **Variant 1, scores and review:** The scorer is a function that the app receives, so a fake one works in tests and a real service can replace it. Each score becomes a status through the limits of its own policy, and the strictest result wins. A heap orders the waiting posts by (scorer failed, negative score, id). A decision only changes the status, and `next_review` drops decided entries when they reach the top. Each post enters the heap at most once. The blocklist and the status stay independent: rules decide how a post looks, and scores and people decide whether it is shown.
- **Variant 2, new rules at run time:** Build the new detector first, so that a bad rule fails before anything changes. Then render every stored post again and compare it with the stored result. This works because the raw text was kept. An app that stored only the masked text could not undo a mask.
- **Variant 3, disguised spelling:** Read the text a second time with invisible characters skipped and look-alikes replaced, and keep the original position of every character. Both readings are needed: `gun$` contains `gun` in the first reading and `guns` in the second. The terms go through the same table, so a term such as `ak1` still matches when an invisible character splits it. The price is a false positive: with `1` read as `i`, the text `aki` also matches `ak1`. Letters split by spaces or dots are still missed.

**Follow-ups:**

- **How would you defend your back-end choices?** The server finds and masks, so no client can skip the check or see the hidden text. It sends segments, so the client never handles offsets. This matters because Python counts code points and JavaScript counts UTF-16 units: `gun` starts at 2 in Python and at 3 in JavaScript in the text `a😀gun`. The detector is a pure function, so its tests need no server. In-memory data is right for a mock, and I would name the database tables that replace it: posts, rules with versions, and decisions.
- **Where would the moderation model run?** The blocklist runs inside the API process, because it is cheap and the author needs an answer while typing. The model runs as its own service behind one function call. It can then use other hardware, scale alone and change version without a deploy of the app. The post is saved first, and a job sends it to the model. For severe policies I would hold the post until the score arrives. For the others I would show it and act later. If the model fails, the rules still work and the post goes to review. m101 has the full model design.
- **What changes at the size of a real social network?** The rule list becomes a versioned file that every API server loads. Each post stores the version that rendered it. A rule change then starts a background job, and a search index finds the posts that contain the changed terms, so the job does not read every post. The review list moves to durable storage. A reviewer gets a lease on a post, so that two people do not decide the same one. Priority should combine the score with the expected views.
- **How do you measure it?** I would sample flagged posts for precision and sample unflagged posts to estimate recall, both per policy. I would track how often people overturn a decision, the age of the oldest waiting post, the failure rate of the scorer and the delay of the preview. An A/B test shows whether the warning makes authors edit their text before posting.
- **What about a news report or a quoted insult?** A term rule cannot see context. I would use a warning for ambiguous terms and keep masks for terms that are almost never harmless. The model and the reviewers handle context. I would also record which rule caused each overturned decision and remove rules that are often wrong.
- **What about languages without spaces between words?** Whole-word matching fails there, because a long run of characters counts as one word. I would run a word segmenter for those languages, or match substrings and accept more false flags that go to review. Each term would carry its language.
- **How did you use the AI tool, and how do you know that the code is right?** Describe what you really did in the round. A good version is this: I wrote the rules, the interface and about ten examples first. The tool wrote the first pass and the page layout. I read every line of the detector, ran my examples, and compared it with a slow version on random texts. I can explain each part without the tool.
- **What would you build next?** I would add an appeal button for authors, an edit flow that checks the text again, and a log of who changed which rule.

**Pitfalls:**

- Masking in the browser leaks the raw text. Check the response in the network tab during the demo.
- Drawing the post with `innerHTML` or `dangerouslySetInnerHTML` allows script injection. Map segments to elements.
- A `\b` edge fails in two ways. It treats `_` as a letter, so it misses `gun_free`. In JavaScript it knows only ASCII letters, so it finds `gun` inside `égun`.
- A JavaScript regular expression with the `g` flag keeps its position between calls to `test`, so the same call can return `true` and then `false`.
- Lowercasing the whole text first can change its length and shift the positions. Fold each word, and keep the original positions.
- Waiting for the model can let the rules change in between. Render with the current rules after the wait ends.
- A failure of the model must not block posting, and it must not count as a clean score.
- Generated code often handles only normal input. Test a blank post, overlapping terms and two flags that touch.

**Plan for the round:** The times are mine, and they fit the phase lengths in the source.

| Time | Work |
|---|---|
| Briefing, 30 min | Ask the questions above. Draw the path from the composer to the API, the detector, the store and the feed. Say where the model goes later. |
| Solo, 0 to 10 min | Run the app, read the post route, and write the interface and the examples. |
| Solo, 10 to 25 min | Build the detector and its tests. Commit. |
| Solo, 25 to 45 min | Connect the routes and the page. Commit when it works end to end. |
| Solo, 45 to 60 min | Try hostile input, fix what breaks, and list decisions and known gaps. Add no new feature here. |
| Walkthrough | Demo for 3 minutes, show the data flow, then the detector, then the gaps. |
| Each live request | Repeat it in your own words, ask two questions, name the files that change, write one failing test, let the AI draft, read the diff aloud, run it. |

**Node and React code:** I ran the two Node files below on Node v25.9.0. The output of `render` matched the Python model on 20,000 random short texts. A second set with rare characters showed one difference, which is the meaning of whitespace. JavaScript counts U+FEFF as whitespace, and Python does not. Python counts U+0085 and U+001C to U+001F, and JavaScript does not. I sent requests to the handler inside one process, so I have not tested it over a real connection. I have not run the React file.

The Node version covers posting, the preview, the full feed and Variant 2. It has no route for a single post and no feed limit. It lowercases words, so it does not match `STRASSE` with `straße`, which Python's case folding does. It paints each flag character by character, which is fine for short posts.

```js
// moderation.mjs: pure functions, so they are easy to test without a server.
const WORD = /[\p{L}\p{N}\p{M}]+/gu;
const ONE_WORD = /^[\p{L}\p{N}\p{M}]+$/u;
const MARKS = Symbol("marks");

export function compile(rules) {
  const root = new Map();
  for (const { term, policy, action } of rules) {
    const words = term.toLowerCase().trim().split(/\s+/);
    if (!words.every((w) => ONE_WORD.test(w))) throw new Error(`bad term: ${term}`);
    if (action !== "warn" && action !== "mask") throw new Error(`bad action: ${action}`);
    let node = root;
    for (const word of words) {
      if (!node.has(word)) node.set(word, new Map());
      node = node.get(word);
    }
    node.set(MARKS, [...(node.get(MARKS) ?? []), { policy, action }]);
  }
  return root;
}

export function render(root, text) {
  const words = [...text.matchAll(WORD)].map((m) => ({
    key: m[0].toLowerCase(), start: m.index, end: m.index + m[0].length,
  }));
  const level = new Uint8Array(text.length); // 0 plain, 1 warn, 2 mask
  const warnings = new Set();
  for (let i = 0; i < words.length; i++) {
    let node = root;
    for (let j = i; j < words.length; j++) {
      if (j > i && text.slice(words[j - 1].end, words[j].start).trim() !== "") break;
      node = node.get(words[j].key);
      if (!node) break;
      for (const { policy, action } of node.get(MARKS) ?? []) {
        if (action === "warn") warnings.add(policy);
        const wanted = action === "mask" ? 2 : 1;
        for (let k = words[i].start; k < words[j].end; k++) level[k] = Math.max(level[k], wanted);
      }
    }
  }
  const segments = [];
  for (let start = 0, end; start < text.length; start = end) {
    for (end = start + 1; end < text.length && level[end] === level[start]; end++);
    const run = text.slice(start, end);
    const kind = ["plain", "warn", "mask"][level[start]];
    segments.push({ kind, text: kind === "mask" ? run.replace(/\S/gu, "*") : run });
  }
  return { segments, warnings: [...warnings].sort() };
}
```

```js
// server.mjs: the mocked back end. It needs no packages.
import { createServer } from "node:http";
import { compile, render } from "./moderation.mjs";

const MAX_BODY = 64 * 1024;

export function createApi(rules) {
  let root = compile(rules);
  const posts = [];
  const view = ({ id, author, rendered }) => ({ id, author, ...rendered }); // never the raw text
  return function handle(method, path, body) {
    const text = typeof body?.text === "string" ? body.text : "";
    switch (`${method} ${path}`) {
      case "GET /api/posts":
        return [200, posts.map(view).reverse()];
      case "POST /api/preview":
        return [200, render(root, text)];
      case "POST /api/posts": {
        const author = typeof body?.author === "string" ? body.author.trim() : "";
        if (!author || !text.trim()) return [400, { error: "author and text are required" }];
        const post = { id: posts.length + 1, author, text, rendered: render(root, text) };
        posts.push(post);
        return [201, view(post)];
      }
      case "PUT /api/rules": { // live extension 2; a real app needs an admin check here
        let next;
        try {
          next = compile(body);
        } catch (error) {
          return [400, { error: error.message }];
        }
        root = next;
        const changed = [];
        for (const post of posts) {
          const rendered = render(root, post.text);
          if (JSON.stringify(rendered) !== JSON.stringify(post.rendered)) changed.push(post.id);
          post.rendered = rendered;
        }
        return [200, { changed }];
      }
      default:
        return [404, { error: "not found" }];
    }
  };
}

export function serve(api) {
  return createServer(async (req, res) => {
    const reply = (status, data) => {
      res.writeHead(status, { "content-type": "application/json" });
      res.end(JSON.stringify(data));
    };
    try {
      const chunks = [];
      let size = 0;
      for await (const chunk of req) {
        size += chunk.length;
        if (size <= MAX_BODY) chunks.push(chunk); // read the rest, but do not keep it
      }
      if (size > MAX_BODY) return reply(413, { error: "body is too large" });
      const raw = Buffer.concat(chunks).toString("utf8");
      let body = null;
      try {
        body = raw ? JSON.parse(raw) : null;
      } catch {
        return reply(400, { error: "body is not JSON" });
      }
      reply(...api(req.method, req.url.split("?")[0], body));
    } catch {
      reply(500, { error: "server error" });
    }
  });
}
```

```jsx
// App.jsx: the feed and the composer.
import { useEffect, useState } from "react";

async function api(method, path, body, signal) {
  const response = await fetch(path, {
    method, signal,
    headers: body ? { "content-type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

// React escapes the text of each segment, so a post cannot inject HTML.
function PostText({ segments }) {
  return (
    <p>
      {segments.map(({ kind, text }, i) => {
        if (kind === "warn") return <mark key={i}>{text}</mark>;
        if (kind === "mask") return <span key={i} role="img" aria-label="hidden text">{text}</span>;
        return <span key={i}>{text}</span>;
      })}
    </p>
  );
}

function Warnings({ names }) {
  return names.length ? <p role="status">This text may break a policy: {names.join(", ")}</p> : null;
}

export default function App() {
  const [posts, setPosts] = useState([]);
  const [draft, setDraft] = useState("");
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("GET", "/api/posts").then(setPosts, (e) => setError(e.message));
  }, []);

  // Ask for a preview 300 ms after the last key press, and drop answers to older drafts.
  useEffect(() => {
    setPreview(null);
    if (!draft.trim()) return undefined;
    const controller = new AbortController();
    const timer = setTimeout(() => {
      api("POST", "/api/preview", { text: draft }, controller.signal).then(setPreview, () => {});
    }, 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [draft]);

  async function submit(event) {
    event.preventDefault();
    try {
      const post = await api("POST", "/api/posts", { author: "me", text: draft });
      setPosts((old) => [post, ...old]);
      setDraft("");
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <main>
      <form onSubmit={submit}>
        <textarea aria-label="New post" value={draft} onChange={(e) => setDraft(e.target.value)} />
        {preview && <Warnings names={preview.warnings} />}
        {preview && <PostText segments={preview.segments} />}
        <button disabled={!draft.trim()}>Post</button>
        {error && <p role="alert">{error}</p>}
      </form>
      {posts.map((post) => (
        <article key={post.id}>
          <strong>{post.author}</strong>
          <Warnings names={post.warnings} />
          <PostText segments={post.segments} />
        </article>
      ))}
    </main>
  );
}
```

**How to say it in the interview:**

1. "I will confirm who sees the warning and whether masked text may reach the client. Then I will write the interface and five examples."
2. "The server finds the terms, builds display segments and keeps the raw text private. The page only draws segments."
3. "I will let the assistant write the first pass from my examples. I will read the detector line by line and run it against a slow version."
4. "Here is the demo: a warning while typing, a masked word in the feed, and no raw word in the network response."
5. "The known gaps are context, disguised spelling and languages without spaces. The model and human review cover the first one."
6. "You asked for human review, so I will change these two files. Rules decide how a post looks, and the status decides whether it is shown, so the new feature touches only the status."
