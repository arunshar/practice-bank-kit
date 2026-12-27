# k008: Generate random NFTs without duplicates

**Metadata:** kind coding, topic backtracking and recursion, role untagged (treated as SWE), level untagged, round untagged (listed under general coding), reported May 2026, 2 mentions (rank 9 in the May 2026 trend guide).

**Source:** a reported Coinbase interview (May 2026). Only a title, a count and a few keywords were available. The keywords cover combinations of attribute values, no duplicates, and one attribute with a 60/40 weighting. The signature, the rules and the numbers below are my reconstruction of the standard form.

## Problem

An NFT (non-fungible token) collection is described by a list of attributes, such as background and hat. Each attribute has a list of possible values. One NFT takes exactly one value for every attribute.

Write a function that creates `count` random NFTs, and make sure that no two of them are the same. Two NFTs are the same when they agree on every attribute.

```python
Attributes = Mapping[str, Sequence[str]]   # attribute name -> possible values
Nft = dict[str, str]                       # attribute name -> chosen value

def generate_unique_nfts(attributes: Attributes, count: int, rng: random.Random) -> list[Nft]
```

- Every ordered list of `count` different NFTs must be equally likely.
- All randomness must come from `rng`, so that a seeded generator gives a repeatable result.
- Raise `ValueError` when `count` is larger than the number of different NFTs.

## Examples

All of these examples were written for this bank. The source shows none for the base problem. They use this collection:

```text
background: gold, blue
hat:        cap, crown, none
```

**Example 1:** The collection allows 2 * 3 = 6 different NFTs.

**Example 2:** With `count = 4`, one valid result is the list below. Any other list of 4 different NFTs is just as likely.

```text
{background: blue, hat: none}
{background: gold, hat: cap}
{background: blue, hat: cap}
{background: gold, hat: none}
```

**Example 3:** With `count = 6`, the result holds all 6 NFTs in a random order.

**Example 4:** With `count = 7`, the function raises `ValueError`.

**Example 5:** With `count = 0`, the function returns an empty list.

## Constraints

The source shows no numeric limits. These limits were written for this bank:

- There are at least 1 and up to 40 attributes, with 1 to 100 values each. One hand-made edge case uses 3000 attributes with a single value each.
- `count` can reach $10^5$.
- A weight or a share is at most $10^{15}$.
- The number of different NFTs can be far larger than memory allows, such as $10^{40}$.

## Variants

**Weighted attribute:** This one comes from the source, which gives a 60/40 split as its only data. One attribute uses weights in place of equal chances. The source does not say whether 60/40 is a chance or an exact share, so this entry covers both readings.

1. **The weights are chances:** Implement `generate_unique_weighted_nfts(attributes, weights, count, rng)`. The argument `weights` maps an attribute name to one positive integer per value. The weight of an NFT is the product of the weights of its values, and an attribute without weights counts as 1 for each value. NFTs are picked one after another. Each pick chooses among the NFTs that are still unused, with probability equal to weight over total unused weight.
2. **The weights are an exact split:** Implement `generate_unique_quota_nfts(attributes, attribute, shares, count, rng)`. The number of NFTs per value must match the shares exactly after rounding. The helper `split_count(count, shares)` does the rounding.

My examples for the weighted variants use the collection above with `gold: 60, blue: 40`:

- In reading 1, the first NFT is gold with probability 0.6. Each gold NFT has probability 0.2, and each blue NFT has probability 2/15.
- In reading 1, suppose that the first NFT is gold with a cap. The second NFT is then gold with probability 120/240 = 0.5.
- In reading 2, `count = 5` gives exactly 3 gold and 2 blue NFTs.
- In reading 2, `count = 4` has ideal shares of 2.4 and 1.6, so the split is 2 and 2.
- In reading 2, `count = 6` needs 4 gold NFTs. Only 3 exist, so the function raises `ValueError`.

**Repeats allowed:** This warm-up was written for this bank. Implement `generate_nfts(attributes, count, rng, weights=None)`, in which every NFT is independent of the others.

**Count and list everything:** This warm-up is based on the source keyword about combinations. Implement `count_unique(attributes)` and `list_all_nfts(attributes)`.

**One at a time:** This variant was written for this bank. Implement a class `NFTMinter(attributes, rng, weights=None)`. Its method `mint()` returns one NFT that it has not issued before, and `remaining()` returns how many are left.

## Follow-ups

The source suggests the first two questions, but it does not show their order. The others were written for this bank.

1. How do you guarantee that no NFT appears twice?
2. How does the solution change when one attribute is weighted 60/40?
3. The collection has $10^{40}$ possible NFTs. What changes?
4. The caller asks for almost every possible NFT. What changes?
5. A new rule says that some values cannot appear together. How do you support it?
6. Several servers mint from the same collection. How do you keep NFTs unique?
7. Buyers must be able to trust that the draw was fair. What do you change?
8. How do you test a random function?

## Assumptions

The source leaves all of these points open, so each one is a stated choice.

- **Identity:** Two NFTs are equal when every attribute has the same value. Position in the list and any token id do not count.
- **Output order:** Attributes appear in each dictionary in their input order. `list_all_nfts` follows the listed order of the values, and the last attribute changes fastest.
- **Too many requested:** The function raises `ValueError` and returns no partial result. `NFTMinter.mint()` raises `LookupError` when nothing is left.
- **Exact fit:** `count` equal to the number of different NFTs is valid. In that case the weights change only the order.
- **Count:** `count` must be an integer that is at least 0. A negative, fractional or boolean count raises `ValueError`.
- **Attributes:** An empty collection, an attribute without values, and a value listed twice in one attribute each raise `ValueError`. The same value may appear under two different attributes.
- **Weights:** Weights are positive integers, so 0.6 and 0.4 are written as 60 and 40, or as 3 and 2. A zero, negative, fractional or boolean weight raises `ValueError`. A weighted attribute must name exactly its listed values, and an unknown attribute raises `ValueError`.
- **Rounding in the exact split:** Every share is rounded down first. The leftover units go, one each, to the largest fractions. The value listed first wins a tie, so a 50/50 split of 1 NFT goes to the first value.
- **Exact split that cannot fit:** The function raises `ValueError` when one value needs more NFTs than exist for it.
- **Chance in the exact split:** Every ordered result that meets the split is equally likely.
- **Randomness:** The caller passes a `random.Random`. It is suitable for practice and simulation, and follow-up 7 covers a public sale.
