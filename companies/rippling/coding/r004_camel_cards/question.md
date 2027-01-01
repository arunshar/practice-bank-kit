# r004: Camel Cards hand comparison with extensible hand types

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged (difficulty medium) | **Round:** phone screen and onsite coding, 60 minutes, AI allowed | **Reported month:** Nov 2026 (last asked 4 Nov 2026) | **Mentions:** 7 in the trend guide for 7 May to 3 Nov 2026, with 12 linked discussions

**Source:** a reported Rippling interview (Nov 2026).

**Detail level:** The rules, the variants and the follow-up on lost cards come from the source. One section about the approach was not available, so its content is unknown. This bank chose the class interface and the `?` mark.

## Problem

Two players each hold a hand of four cards. A card is a digit from `1` to `9`, and `9` is the strongest. A hand is a string that lists the cards in the sequence in which they were dealt, so the rightmost character is the newest card.

Write `evaluate(hand1, hand2)`. It returns `"HAND_1"` when the first hand wins, `"HAND_2"` when the second hand wins, and `"TIE"` when neither wins.

Compare the hand types first. This list runs from strongest to weakest:

1. Four of a kind
2. Two pair
3. Three of a kind
4. One pair
5. High card

Two pair ranks above three of a kind here, which differs from normal poker.

When both hands have the same type, compare the newest cards, then the cards dealt just before them, and so on back to the first card. The first position that differs decides the winner. Do not sort the hands. If all positions agree, the result is a tie.

The interviewer will ask for more hand types later. Design the code so that a new type is easy to add. An object-oriented design is expected.

This bank uses the following interface:

```python
evaluate(hand1, hand2, rules=None) -> str          # default: the four-card rules

class HandType(ABC):                               # the base class of every type
    name: str
    matches(cards) -> bool

rules = Ruleset(hand_size, hand_types)             # types from strongest to weakest
rules.type_names() -> list[str]
rules.hand_type(cards) -> str                      # the name, such as "two pair"
rules.compare(hand1, hand2) -> int                 # 1, 0 or -1
rules.with_type(new_type, above="one pair") -> Ruleset
four_card_rules() -> Ruleset

hand = Hand(cards, rules)
hand.hand_type() -> str
hand.compare(other) -> int                         # 1, 0 or -1
```

The type names are the phrases in the lists on this page, in lower case.

## Examples

These examples come from the source:

| Hand | Type |
|---|---|
| `9999` | four of a kind |
| `2332` | two pair |
| `9998` | three of a kind |
| `5233` | one pair |
| `2345` | high card |

| Call | Result | Reason |
|---|---|---|
| `evaluate("2332", "2442")` | `"HAND_2"` | Both are two pair. The newest cards are equal, and then 3 is below 4. |
| `evaluate("2345", "1345")` | `"HAND_1"` | Both are high card. Only the first card differs, and 2 is above 1. |

These examples were written for this bank:

| Call | Result | Reason |
|---|---|---|
| `evaluate("1122", "9998")` | `"HAND_1"` | Two pair beats three of a kind. |
| `evaluate("2323", "3232")` | `"HAND_1"` | The cards are the same, but the newest card is 3 against 2. |
| `evaluate("2332", "2332")` | `"TIE"` | Every position agrees. |

## Constraints

- A hand has exactly four characters in the base problem, and each one is a digit from `1` to `9`.
- The source gives no other limits. This bank allows a `Ruleset` hand size from 1 to 9.

## Variants

1. **Five cards:** Some sessions deal five cards. The ranking is the four-card list with two additions. "Five of a kind" goes to the top, and "full house" goes directly above two pair. The same-type rule does not change. Write `five_card_rules()`, and call `evaluate(hand1, hand2, five_card_rules())`.
2. **Completing a hand:** The input has fewer than five cards because the trailing cards are missing. Each missing card may become any label. Write `best_hand(partial_hand)` and `worst_hand(partial_hand)`, which return the strongest and the weakest complete hand. A five-card input comes back unchanged. Both functions accept `rules=None`, which means the five-card rules.
   - From the source: `best_hand("99")` returns `"99999"`, and `worst_hand("99")` returns `"99321"`.
   - Written for this bank: `best_hand("2334")` returns `"23344"`, and `worst_hand("")` returns `"54321"`.
3. **Class sketch first:** Some interviewers ask for the fields and methods of an abstract `HandType` class and a `Hand` class before you write `evaluate`.

## Follow-ups

1. **Lost cards:** A network failure may lose cards from one hand or from both. Write `evaluate_partial(hand1, hand2, rules=None)`. It returns `"HAND_1"`, `"HAND_2"` or `"TIE"` only when the known cards prove that result, and `"UNKNOWN"` otherwise. The default is the four-card rules. The examples below were written for this bank.
   - `evaluate_partial("999?", "9981")` returns `"HAND_1"`.
   - `evaluate_partial("999?", "9991")` returns `"UNKNOWN"`, because the first hand could win or tie.
2. **New type:** Add a type to the ranking without changing the comparison code. This bank tests it with a straight, which is a hand where each card is one above the card before it.
3. **Speed:** Start with a simple version of `best_hand` and `worst_hand`. Then explain how you would make it faster.
4. **Limited deck:** Suppose that each label has a fixed number of copies in a shared deck. Explain what changes for lost cards.
5. **Working with AI:** You may have to retype the ranking for the AI tool, because the prompt may not be copyable. Explain how you would catch two swapped types.

## Assumptions

- **Hand size:** The base problem uses four cards. The five-card rules are a separate ruleset, and hands of different sizes are never compared.
- **Tie:** Two hands tie only when they are the same string. The same cards dealt in a different sequence do not tie.
- **Card supply:** There is no limit on copies of a label. The source example `99999` implies this.
- **Marking a lost card:** `?` marks a lost card at a known position. A short string means that the trailing cards are missing, so `"999"` equals `"999?"`. The completion functions accept both forms.
- **Possible tie:** If one hand can only win or tie, the result is `"UNKNOWN"`.
- **All cards lost:** An empty string is a valid partial hand.
- **Overlapping types:** If a hand matches several types, it takes the strongest one in the ranking.
- **Added type:** `with_type` returns a new ruleset, and the original does not change. The new type sits directly above the named one.
- **Invalid input:** A wrong length, a non-string, the digit `0`, a letter or a non-ASCII digit raises `ValueError`. So do an unknown or repeated type name, an empty type list and a hand that matches no type. A ruleset whose hand size is not an integer from 1 to 9 raises `ValueError` too. Comparing two `Hand` objects with different rules also raises `ValueError`. Two rulesets count as the same when their hand sizes and their ordered lists of type names are equal, so two separate calls of `four_card_rules()` give the same rules.
