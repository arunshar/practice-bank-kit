# s027: Convert number words to an integer across languages

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Microsoft interview (Oct 2026). The report is thin. It gives the task, a few word values and two follow-ups. It gives no function signature, no full example and no list of languages.

## Problem

A number is written in words, in Chinese, English or another language. Return the integer that it stands for.

You are given the vocabulary as a mapping from word to value. In English, `one` maps to 1, `eleven` maps to 11 and `thousand` maps to 1000. In Chinese, `万` maps to 10000 and `亿` maps to 100000000.

Languages group large numbers in different ways.

- English closes a group after every three digits, with thousand, million and billion.
- Chinese closes a group after every four digits, with 万 ($10^4$) and 亿 ($10^8$).

Solve the problem in two parts.

1. **Part 1:** Write `words_to_int_with_rules(words, values, small_units, group_units)`. The caller may configure each language. `small_units` holds the unit words used inside a group, such as `hundred` or `百`. `group_units` holds the words that close a group.
2. **Part 2:** Write `words_to_int(words, values)`. The interviewer points out that many languages exist and asks you to stop configuring grouping rules for each one. Only the word-to-value mapping remains.

`words` is a list of tokens in reading order.

## Examples

The source gives only these word values: one = 1, two = 2, eleven = 11, 万 = 10000 and 亿 = $10^8$. All the full examples below were written for this bank.

| Words | Result |
|---|---|
| one hundred twenty three | 123 |
| two million three hundred thousand forty five | 2300045 |
| 三 百 二 十 一 | 321 |
| 一 亿 二 千 三 百 万 零 五 | 123000005 |
| 一 万 亿 | 1000000000000 |
| 三 億 五 千 万 (Japanese) | 350000000 |
| quatre vingt dix neuf (French, with vingt = 20 and dix = 10) | 99 |
| one trillion two thousand million (Part 2 only) | 1002000000000 |
| zero | 0 |

## Constraints

The source states no limits. These were chosen for this bank.

- There may be up to $10^5$ words, although real numbers use far fewer.
- Results can be larger than 64 bits.
- Every value in the mapping is a non-negative integer.

## Variants

1. **Rules allowed (source):** Part 1, where the grouping rules of each language are configured.
2. **Mapping only (source):** Part 2, where one function serves every language.
3. **Raw text (written for this bank):** `split_number_text(text, values, fillers)` turns text such as `One hundred and twenty-three` or `一亿二千三百万零五` into tokens. `text_to_int(text, values, fillers)` returns the integer. `fillers` holds words with no value, such as `and`.

## Follow-ups

The first two come from the source. Its answers to them were not available. The rest were written for this bank.

1. Make one solution work for English, Chinese, Japanese and other languages with no grouping configuration for each language.
2. Is the mapping-only solution really simpler to configure than the one with rules?
3. Can the word values alone be enough for every language?
4. How would you detect input that is not a proper number in its language?
5. What changes in C++ or Java, where integers have a fixed size?
6. How would you test this for a language that you do not speak?

## Assumptions

- **Input format:** The source leaves it open. The two main functions take tokens, and the raw-text variant handles splitting.
- **Languages:** The source leaves the list open. The tests cover English, Chinese, Japanese, French, Spanish and Indian English samples, and German through whole-word entries.
- **Kind of number:** The input is a non-negative cardinal number in its full written form. Signs, decimals, ordinals and year readings such as "nineteen eighty four" are out of scope.
- **Short spoken forms:** The Chinese short form 两万五, which people use for 25000, is out of scope. Written in full, 20005 is 两万零五.
- **Missing one:** A unit with nothing before it counts once, so `hundred` is 100 and 十五 is 15.
- **Size after a unit (Part 2):** What follows a word must build a part smaller than that word's value. An equal part is also rejected, so `five five`, `million million` and 万万 raise `ValueError`.
- **Zero words (Part 2):** A zero word is valid alone. Otherwise it must stand between two nonzero words, and the word after it must be smaller than the word before it. So 一万零五 is valid, and 零五, 五零 and 一零五 raise `ValueError`.
- **Checks in Part 2:** The checks use values only. Some sequences that no speaker would say still return a number. For example, `four twenty` returns 80, because the same values are correct French.
- **Checks in Part 1:** The words must form a well-formed number. The function rejects empty input, unknown words, and a group unit that is neither smaller than the previous group unit nor larger than all earlier ones. Other badly formed input has no defined result.
- **Bad mapping:** A used word whose value is negative, a boolean or not an integer raises `ValueError`.
- **Raw text:** Case, character width and accent encoding do not matter. Spaces, commas and hyphens separate words, and words may also touch. A leading hyphen is therefore not a minus sign, so `-five` gives 5. The longest word wins, as long as the rest can still be read. Digits are unknown words unless the mapping lists them.
