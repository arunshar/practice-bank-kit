# p015: HTML parser with a deliberately vague prompt

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles software engineer | level untagged | difficulty untagged | frequency untagged | round virtual onsite, coding round | reported Oct 2026 | mentions 1

**Source:** This is a reported Apple interview (Oct 2026). Only a short summary was available. It names the task, says that the input and output were left open on purpose, and gives a little advice. It shows no example, no limits and no follow-ups. Every concrete rule below was written for this bank as practice.

**Round context:** The same onsite had a system design round on trending URLs (the most visited ones), a coding and design round on an LRU cache, and a behavioral round about past projects. The candidate did not pass.

## Problem

**What was reported:** The interviewer asks you to write an HTML parser. The prompt does not say what comes in or what must come out, and that gap is deliberate. Your first job is to ask for real examples. Then write down the input, the output and the corner cases before you code. For practice, spend three minutes on your own list of questions before you read on.

**Practice version (written for this bank):** Write `parse_html(html)`. It receives simplified HTML as one string and returns the top-level nodes in order. A node is one of these two things:

- A string holds a piece of text.
- An `Element` holds a tag name in `tag`, a dictionary in `attributes`, and its own list of nodes in `children`.

The function raises `ValueError` when the input breaks the rules. The most important rule is that each end tag must match the most recent start tag that is still open.

## Examples

The source shows no examples. All of these were written for this bank. `Element` is shortened to `E(tag, attributes, children)`.

| Input | Output |
|---|---|
| `<p>Hi</p>` | `[E("p", {}, ["Hi"])]` |
| `one<i></i>two` | `["one", E("i", {}, []), "two"]` |
| `<P Title='x > y'>1 &lt; 2</P>` | `[E("p", {"title": "x > y"}, ["1 < 2"])]` |
| the empty string | `[]` |
| `<b><i>x</b></i>` | `ValueError`, because `</b>` arrives while `<i>` is open |
| `<p>x` | `ValueError`, because `<p>` is never closed |

Here is a larger input.

```html
<div id="a"><p>Hello <b>big</b> world</p><br></div>
```

It gives this output.

```python
[E("div", {"id": "a"}, [
    E("p", {}, ["Hello ", E("b", {}, ["big"]), " world"]),
    E("br", {}, []),
])]
```

## Constraints

The source states no limits. This bank uses these limits:

- The input has 0 to 1,000,000 characters.
- Elements may be nested 50,000 levels deep.
- Do not use a library HTML parser.

## Variants

The source names no variants. All of these were added for this bank, because the report does not say what the interviewer wanted to compute. The first three and the last one take the node list that `parse_html` returns.

1. **Deepest nesting:** `max_depth(nodes)` returns the largest number of elements nested in one another. Text does not count, so `[]` and `["x"]` give 0. The larger example above gives 3.
2. **Visible text:** `text_pieces(nodes)` returns the text strings in document order and skips anything inside `script` and `style`. In each string, every run of whitespace becomes one space, and spaces at both ends are removed. Strings that end up empty are left out. The larger example gives `["Hello", "big", "world"]`.
3. **Find by tag:** `find_elements(nodes, tag)` returns every element with that tag name in document order. An element comes before the elements inside it. The case of `tag` does not matter, and an invalid tag name raises `ValueError`.
4. **Repair bad nesting:** `parse_html_repaired(html)` accepts wrong nesting. An end tag with no matching open element is ignored. An end tag that matches an outer element also closes every element opened inside it. Elements still open at the end of the input are closed there. A tag that is itself badly written still raises `ValueError`.
5. **Write HTML back:** `to_html(nodes)` returns HTML text. Parsing that text must give back the same nodes for any list that `parse_html` returned.

| Input to variant 4 | Output |
|---|---|
| `<p>x` | `[E("p", {}, ["x"])]` |
| `a</b>c` | `["ac"]` |
| `<b><i>x</b>y</i>` | `[E("b", {}, [E("i", {}, ["x"])]), "y"]` |

## Follow-ups

The source lists no follow-ups. All of these were added for this bank.

1. What do you ask first when the prompt gives no input and no output?
2. The document arrives in chunks and does not fit in memory. What changes?
3. How does your parser differ from a real browser?
4. The page comes from an untrusted user. What can go wrong?
5. Could one regular expression do this job?
6. How would you support a query such as "every `p` inside a `div`"?

## Assumptions

The source leaves every one of these points open. Each choice below is a practice rule for this bank.

1. **Case:** Tag names and attribute names are stored in lower case. Only the letters A to Z are changed.
2. **Tag names:** A tag name starts with an ASCII letter and continues with ASCII letters, ASCII digits or hyphens. It follows `<` or `</` with no space between.
3. **Whitespace:** Exactly five characters count as whitespace: space, tab, line feed, form feed and carriage return. A no-break space is ordinary text.
4. **Text:** `parse_html` keeps text exactly, including strings of only whitespace. Empty text makes no node, so `<p></p>` has no children. A plain `>` in text is allowed. A plain `<` in text is an error and must be written `&lt;`.
5. **Touching text:** Two pieces of text with only a comment or an ignored end tag between them become one string. So `a<!--x-->b` gives `["ab"]`.
6. **Void elements:** These tags never have children or an end tag: `area`, `base`, `br`, `col`, `embed`, `hr`, `img`, `input`, `link`, `meta`, `source`, `track` and `wbr`. An end tag such as `</br>` is an error.
7. **Self-closing form:** `<div/>` is an empty element for every tag.
8. **Attributes:** The forms are `name="v"`, `name='v'`, `name=v` and `name` alone, which has the value `""`. Whitespace may surround `=`. Whitespace must come before each attribute name.
9. **Attribute characters:** A name may not contain whitespace, quotes, `<`, `>`, `/` or `=`. A quoted value may contain `<`, `>` and line breaks. An unquoted value may not be empty and may not contain whitespace, quotes, `<`, `>`, `=` or a backtick. A slash belongs to an unquoted value, so `<a href=/x/>` opens an element whose `href` is `/x/`.
10. **Duplicates:** The first of two attributes with the same name wins.
11. **End tags:** Whitespace may come before the `>`, but nothing else may.
12. **Character references:** Only `&amp;`, `&lt;`, `&gt;`, `&quot;` and `&#39;` are decoded, in text and in attribute values. Decoding happens once, so `&amp;lt;` becomes `&lt;`. Any other `&` stays as it is.
13. **Comments and doctype:** A comment runs from `<!--` to the next `-->` after it, and it is dropped. A doctype is `<!doctype`, one whitespace character, and then anything up to the next `>` with no `<` in between. It is dropped anywhere in the input. An unfinished comment and any other `<!` or `<?` are errors.
14. **Script and style:** Their content is one plain string up to the first matching end tag, with nothing decoded. In variant 4, a missing end tag means that the content runs to the end of the input.
15. **No implied end tags:** `<p>one<p>two</p></p>` is a `p` inside a `p`. A browser would treat it differently.
16. **Hand-built nodes in variant 5:** `to_html` raises `ValueError` for a bad tag or attribute name, for children under a void element, for an element inside `script` or `style`, and for script or style text that contains its own end tag. An attribute with an empty value is written as `name=""`.
