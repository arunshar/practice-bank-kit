# g146: Build a Huffman tree from symbol counts, then discuss the code table and decoding

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE, level L6 on the page (one related discussion is about L6 and one is about L4), round onsite coding (45 minutes), difficulty hard, frequency low, reported May and Jun 2026 (last asked 1 Jun 2026), mentions 2.

**Source:** a reported Google interview (Jun 2026). The mention count is the number of related discussions listed on the page. The page says that the interviewer expects about 25 minutes of code followed by discussion. It also asks for clean code in which the tree node is documented.

## Problem

You want to store a text in as few bits as possible. You know how often each symbol appears in it. Each symbol gets its own string of bits, and no symbol's string may be the start of another symbol's string.

Such a code can be drawn as a binary tree. Each symbol sits at a leaf. The path from the root to that leaf spells its bits, with 0 for a step to the left and 1 for a step to the right.

The cost of a tree is the sum, over all symbols, of the symbol's count times the depth of its leaf. A Huffman tree is a tree with the smallest possible cost.

You get a map from symbol to count. Write `build_huffman_tree(frequencies)`, which returns the root of a Huffman tree. Returning an equivalent map from symbol to bits is also acceptable, and `huffman_codes(frequencies)` does that.

Each node is a `HuffmanNode` with these fields:

- `weight` is the count of a leaf, or the sum of the weights of the two children.
- `symbol` is the symbol of a leaf, or `None` for an inner node.
- `left` and `right` are the children, or `None` for a leaf.

## Examples

Example 1 comes from the source. The source only says that the result is the standard tree with `f` near the root. I computed the depths and the cost. The other examples are mine.

| # | frequencies | result |
|---|---|---|
| 1 | `{"a": 5, "b": 9, "c": 12, "d": 13, "e": 16, "f": 45}` | `f` has depth 1. `c`, `d` and `e` have depth 3. `a` and `b` have depth 4. The cost is 224 bits. |
| 2 | `{"a": 3, "b": 3}` | Both symbols have depth 1, and the cost is 6 bits. |
| 3 | `{"a": 3}` | The root is a single leaf. |
| 4 | `{}` | `None` |

One valid code for example 1 is `f` = `0`, `c` = `100`, `d` = `101`, `a` = `1100`, `b` = `1101`, `e` = `111`. A fixed code of 3 bits for each symbol would cost 300 bits.

## Constraints

- The source states no limits.
- Each count is an integer of at least 1. Any other count raises `ValueError`.
- The tree can be as deep as the number of symbols minus 1, so the code must not fail on a deep tree.

## Variants

The source shows no variants. These two are mine.

1. **Sorted counts:** The counts arrive sorted from smallest to largest, and you only need the smallest cost. Can you do it in linear time? Write `min_total_bits_sorted(counts)`. It raises `ValueError` when the counts are out of order or below 1. Example 1 gives 224.
2. **Codes from lengths only:** You send only the length of each code. Both sides must rebuild the same code from the lengths. Write `canonical_codes(lengths)`. Shorter codes come first, and symbols with equal lengths follow alphabetical order. Each code is the smallest one that is still free. For the lengths in example 1 the result is `f` = `0`, `c` = `100`, `d` = `101`, `e` = `110`, `a` = `1110`, `b` = `1111`. The lengths are integers, and the code does not check their type. It raises `ValueError` when a length is below 1 or when no valid code has these lengths.

## Follow-ups

The first four come from the source. The others are mine.

1. Produce the code table from the tree. Write `code_table(root)`.
2. Encode a text and decode it again. Write `encode(symbols, codes)` and `decode(bits, root)`. Why does decoding always give back the same text?
3. When is a Huffman code the best choice, and when is it not? What happens when the counts are not known in advance, as in a stream?
4. Compare it with arithmetic coding.
5. Prove that your tree is optimal.
6. How long can one code become?
7. How would you store the result in a real file?

## Assumptions

- **Ties:** Several trees can have the same smallest cost. Any of them is correct, and the tests accept any of them.
- **One symbol:** A single leaf has an empty path. The code table gives that symbol the bit string `0`, so that the length of the text is not lost. The cost is then one bit for each symbol in the text.
- **No symbols:** The tree is `None`, the code table is empty, and only the empty bit string can be decoded.
- **Symbols:** A symbol is a string, often one character. `encode` takes any sequence of symbols, and `decode` returns a list of symbols.
- **Bits:** Bits are the characters `0` and `1` in a string. This keeps the focus on the tree.
- **Unknown symbol:** `encode` raises `ValueError` for a symbol without a code.
- **Bad bits:** `decode` raises `ValueError` for a character other than `0` or `1`, for a path that is not in the tree, and for bits that end in the middle of a code.
