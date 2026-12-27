# s145: Translate a sentence one word at a time, then serve it under high traffic

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: software engineer (from the linked report title) | level: L64 (from the linked report title) | round: untagged | reported month: Dec 2026 | mentions: 1

**Source:** a reported Microsoft interview (Dec 2026).

## Problem

You are given `m` word mappings. Each mapping says that a source word translates to a target word. You are also given one sentence whose words are separated by spaces.

Translate the sentence one word at a time:

- A word that is the source of a mapping is replaced by that mapping's target.
- A word with no mapping stays as it is.
- A translated word is not translated again. If `a` maps to `b` and `b` maps to `c`, then `a` in the sentence becomes `b`.

The text form of the input is:

1. The first line holds `m`.
2. Each of the next `m` lines holds `a b`, which maps `a` to `b`.
3. The last line holds the sentence.

The output is the translated sentence.

Write these two functions:

- `translate(mappings, sentence)` takes `(source, target)` pairs and the sentence, and returns the translated sentence.
- `translate_input(text)` takes the text form above and returns the translated sentence.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine.

**Example 1 (from the source):**

```text
input:
2
hello bonjour
world monde
hello world
output:
bonjour monde
```

**Example 2 (mine, no second translation):**

```text
input:
2
a b
b c
a b
output:
b c
```

**Example 3 (mine, unknown word and letter case):**

```text
input:
1
cat chat
Cat sees cat
output:
Cat sees chat
```

**Example 4 (mine, repeated source and punctuation):**

```text
input:
2
hi salut
hi coucou
hi hi!
output:
coucou hi!
```

## Constraints

- `m <= 10^5`.
- The sentence has at most 10^5 words.

The source gives no limit on word length. It shows no variants, and its hints and solution were not available.

## Variants

The source shows no variant. The one below is mine, for practice after the base problem.

**V1 (mine), one long-running translator:** Write a class `Translator` that receives the mappings once and then serves many sentences.

- `Translator(mappings, version=1)` holds the first set of mappings.
- `translate(sentence)` returns the translated sentence.
- `translate_batch(sentences)` returns `(version, translations)`. Every sentence in one batch is translated by the same set of mappings.
- `replace_mappings(mappings, version)` installs a complete new set. The new version number must be larger than the current one. A rejected call raises `ValueError` and leaves the old set in place.
- `version` is the number of the set in use.

## Follow-ups

1. (From the source.) How would you run this translation service under high traffic? The source gives no traffic numbers, latency target or update rate.
2. (Mine.) How do you change the mappings while requests are being served?
3. (Mine.) What changes when the mappings no longer fit on one machine?
4. (Mine.) What changes when a phrase of several words can have its own translation?

## Assumptions

The source leaves these points open. Each one has a stated choice, and the code and tests follow it.

- **Repeated source word:** the last mapping wins.
- **Letter case:** matching is exact, so `Cat` and `cat` are different words.
- **Punctuation:** it is part of the word, so `hi!` does not match `hi`.
- **Separator:** only the space character separates words. A tab or other character is part of a word.
- **Repeated, leading and trailing spaces:** they are kept exactly as they were.
- **Empty sentence:** the result is the empty string.
- **Mapping words:** a source or target that is empty or contains a space is invalid and raises `ValueError`.
- **Count line:** `m` is written with the ASCII digits 0 to 9 only. Spaces around it are ignored. A sign, a blank or other digits raise `ValueError`.
- **Mapping line:** it holds exactly two words. One or more spaces may separate them. Anything else raises `ValueError`.
- **Line endings:** lines end with `\n` or `\r\n`.
- **Sentence line:** it must exist. Only empty lines may follow it. A text that ends right after the last mapping line's newline has an empty sentence.
- **Size limits:** the code does not reject inputs larger than the stated limits.
- **High traffic:** the source gives no numbers. The solution states its own numbers and calls them assumptions.
