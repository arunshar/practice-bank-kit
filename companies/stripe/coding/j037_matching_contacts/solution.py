"""j037: pair each person with the contacts on the same email domain, in order of preference."""

from __future__ import annotations

import heapq
import sys
from typing import Iterable, NamedTuple, Optional


class _Contact(NamedTuple):
    contact_id: str
    email: str
    domain: str
    attributes: dict[str, str]


class _Preference(NamedTuple):
    field: str
    rules: list[str]  # accepted values, most wanted first
    required: bool


class _Person(NamedTuple):
    person_id: str
    email: str
    domain: str
    preferences: list[_Preference]


# ---------------------------------------------------------------- parsing


def read_rows(text: str) -> tuple[list[str], list[str]]:
    """Return the person rows and the contact rows of the whole input text.

    The text holds a count, that many person rows, a second count, and that
    many contact rows. Blank lines at the end are ignored. Raise ValueError
    when a count is not a whole number or when the number of rows is wrong.
    """
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    blocks: list[list[str]] = []
    at = 0
    for _ in range(2):
        count = lines[at].strip() if at < len(lines) else ""
        # str.isdigit alone also accepts digits from other scripts.
        if not (count.isascii() and count.isdigit()):
            raise ValueError(f"line {at + 1} must hold a row count, got {count!r}")
        rows = lines[at + 1 : at + 1 + int(count)]
        if len(rows) < int(count):
            raise ValueError(f"expected {count} rows after line {at + 1}")
        blocks.append(rows)
        at += 1 + int(count)
    if at != len(lines):
        raise ValueError(f"unexpected text after line {at}")
    return blocks[0], blocks[1]


def email_domain(email: str) -> str:
    """Return the lowercase domain of an email address.

    The domain is the text after the last "@". Spaces around the address are
    ignored. Raise ValueError unless there is an "@", a non-empty name before
    the last one, no inner whitespace, and a domain with at least two non-empty
    labels.
    """
    email = email.strip()
    name, _, domain = email.rpartition("@")
    labels = domain.split(".")
    if (
        not name
        or len(labels) < 2
        or not all(labels)
        or any(ch.isspace() for ch in email)
    ):
        raise ValueError(f"bad email: {email!r}")
    return domain.lower()


def _split_row(row: str) -> tuple[str, str, str]:
    columns = [column.strip() for column in row.split(",")]
    if len(columns) != 3 or not columns[0]:
        raise ValueError(f"bad row: {row!r}")
    return columns[0], columns[1], columns[2]


def _normalize(text: str) -> str:
    """Trim and fold the case of a field name or a value."""
    text = text.strip().casefold()
    if not text or any(ch in text for ch in "=~|;"):
        raise ValueError(f"bad field or value: {text!r}")
    return text


def _parse_attributes(text: str) -> dict[str, str]:
    attributes: dict[str, str] = {}
    for item in text.split(";") if text else []:
        # A missing "=" leaves an empty value, which _normalize rejects.
        raw_field, _, raw_value = item.partition("=")
        field = _normalize(raw_field)
        if field in attributes:
            raise ValueError(f"repeated field: {field!r}")
        attributes[field] = _normalize(raw_value)
    return attributes


def _parse_preferences(text: str, allow_optional: bool) -> list[_Preference]:
    preferences: list[_Preference] = []
    seen: set[str] = set()
    for item in text.split(";") if text else []:
        required = not (allow_optional and "~" in item)
        raw_field, _, raw_values = item.partition("=" if required else "~")
        field = _normalize(raw_field)
        if field in seen:
            raise ValueError(f"repeated field: {field!r}")
        seen.add(field)
        rules = [_normalize(value) for value in raw_values.split("|")]
        preferences.append(_Preference(field, rules, required))
    return preferences


def _parse_people(rows: list[str], allow_optional: bool = False) -> list[_Person]:
    people: list[_Person] = []
    seen: set[str] = set()
    for row in rows:
        person_id, email, text = _split_row(row)
        if person_id in seen:
            raise ValueError(f"repeated person id: {person_id!r}")
        seen.add(person_id)
        people.append(
            _Person(
                person_id,
                email.lower(),
                email_domain(email),
                _parse_preferences(text, allow_optional),
            )
        )
    return people


def _parse_contacts(rows: list[str]) -> list[_Contact]:
    contacts: list[_Contact] = []
    seen: set[str] = set()
    for row in rows:
        contact_id, email, text = _split_row(row)
        if contact_id in seen:
            raise ValueError(f"repeated contact id: {contact_id!r}")
        seen.add(contact_id)
        contacts.append(
            _Contact(
                contact_id, email.lower(), email_domain(email), _parse_attributes(text)
            )
        )
    return contacts


# --------------------------------------------------------------- matching


def _group_by_domain(contacts: list[_Contact]) -> dict[str, list[_Contact]]:
    groups: dict[str, list[_Contact]] = {}
    for contact in contacts:
        groups.setdefault(contact.domain, []).append(contact)
    return groups


def _candidates(
    person: _Person, groups: dict[str, list[_Contact]]
) -> list[_Contact]:
    """Contacts filed under the person's domain, without the person's own address."""
    return [c for c in groups.get(person.domain, []) if c.email != person.email]


def matches(rule: str, value: str, wildcards: bool = False) -> bool:
    """Return True when the value satisfies the rule.

    Without wildcards, the two texts must be equal. With wildcards, each "*"
    in the rule stands for any run of characters, which may be empty. Letter
    case counts here, because the rows are lowercased when they are parsed.
    """
    if not wildcards or "*" not in rule:
        return rule == value
    first, *middle, last = rule.split("*")
    if len(value) < len(first) + len(last):
        return False
    if not (value.startswith(first) and value.endswith(last)):
        return False
    start, end = len(first), len(value) - len(last)
    for piece in middle:
        # The leftmost place leaves the most room for the later pieces.
        found = value.find(piece, start, end)
        if found < 0:
            return False
        start = found + len(piece)
    return True


def _rank_key(
    person: _Person, contact: _Contact, wildcards: bool
) -> Optional[tuple[int, ...]]:
    """Return the sort key of a contact, or None when a required item fails."""
    key: list[int] = []
    for preference in person.preferences:
        value = contact.attributes.get(preference.field)
        place = len(preference.rules)  # one place after every listed value
        if value is not None:
            for index, rule in enumerate(preference.rules):
                if matches(rule, value, wildcards):
                    place = index
                    break
        if place == len(preference.rules) and preference.required:
            return None
        key.append(place)
    return tuple(key)


def _ids(contacts: Iterable[_Contact]) -> list[str]:
    return [contact.contact_id for contact in contacts]


def _keyed(
    person: _Person, groups: dict[str, list[_Contact]], wildcards: bool = False
) -> list[tuple[tuple[int, ...], int, str]]:
    """Accepted contacts as (key, input order, id) triples, still in input order."""
    result = []
    for order, contact in enumerate(_candidates(person, groups)):
        key = _rank_key(person, contact, wildcards)
        if key is not None:
            result.append((key, order, contact.contact_id))
    return result


def match_by_domain(people: list[str], contacts: list[str]) -> dict[str, list[str]]:
    """Part 1: Return, for each person id, the contact ids on the same email domain.

    Contacts are in input order, and the person's own address is left out.
    """
    parsed_people = _parse_people(people)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {p.person_id: _ids(_candidates(p, groups)) for p in parsed_people}


def filter_by_preferences(
    people: list[str], contacts: list[str]
) -> dict[str, list[str]]:
    """Return the domain matches that satisfy every preference item of the person.

    This is the first half of Part 2. Contacts are in input order.
    """
    parsed_people = _parse_people(people)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {
        p.person_id: [contact_id for _, _, contact_id in _keyed(p, groups)]
        for p in parsed_people
    }


def rank_matches(
    people: list[str], contacts: list[str], wildcards: bool = False
) -> dict[str, list[str]]:
    """Part 2: Return the accepted contacts of each person, best first.

    Earlier preference items matter more, and earlier values are better.
    Contacts that are level on every item are in input order. Part 3 is the
    same call with wildcards=True, where a "*" in a preferred value stands for
    any run of characters.
    """
    parsed_people = _parse_people(people)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {
        p.person_id: [
            contact_id for _, _, contact_id in sorted(_keyed(p, groups, wildcards))
        ]
        for p in parsed_people
    }


# ------------------------------------------------------- input and output


def solve(text: str, part: int) -> str:
    """Return the output text of one part for the whole input text.

    Each line holds a person id and then the contact ids of that person,
    joined by commas. Raise ValueError on malformed input or on a part outside
    1 to 3.
    """
    people, contacts = read_rows(text)
    if part == 1:
        result = match_by_domain(people, contacts)
    elif part in (2, 3):
        result = rank_matches(people, contacts, wildcards=part == 3)
    else:
        raise ValueError(f"part must be 1, 2 or 3, got {part!r}")
    return "".join(",".join([person, *ids]) + "\n" for person, ids in result.items())


def main(part: int = 3) -> None:
    """Read the whole standard input and write the answer to standard output."""
    sys.stdout.write(solve(sys.stdin.read(), part))


# --------------------------------------------------------------- variants


def top_matches(
    people: list[str], contacts: list[str], limit: int
) -> dict[str, list[str]]:
    """Return the first `limit` contacts of each ranked list.

    Raise ValueError when limit is negative or is not an integer.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError(f"bad limit: {limit!r}")
    parsed_people = _parse_people(people)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {
        p.person_id: [
            contact_id
            for _, _, contact_id in heapq.nsmallest(limit, _keyed(p, groups))
        ]
        for p in parsed_people
    }


def match_company_contacts(
    people: list[str], contacts: list[str], public_domains: Iterable[str]
) -> dict[str, list[str]]:
    """Return the domain matches, where a domain in public_domains matches nobody."""
    blocked = {domain.strip().lower() for domain in public_domains}
    parsed_people = _parse_people(people)
    groups = _group_by_domain(
        [c for c in _parse_contacts(contacts) if c.domain not in blocked]
    )
    return {p.person_id: _ids(_candidates(p, groups)) for p in parsed_people}


def match_with_subdomains(
    people: list[str], contacts: list[str]
) -> dict[str, list[str]]:
    """Return the contacts on the person's domain or on any subdomain of it.

    Contacts are in input order, and the person's own address is left out.
    """
    parsed_people = _parse_people(people)
    groups: dict[str, list[_Contact]] = {}
    for contact in _parse_contacts(contacts):
        # File a.b.c under a.b.c, b.c and c, cutting only at the dots.
        labels = contact.domain.split(".")
        for start in range(len(labels)):
            groups.setdefault(".".join(labels[start:]), []).append(contact)
    return {p.person_id: _ids(_candidates(p, groups)) for p in parsed_people}


def rank_with_optional(
    people: list[str], contacts: list[str]
) -> dict[str, list[str]]:
    """Return the ranked contacts, where "field~a|b" items never remove a contact.

    A contact without a listed value is last at that item.
    """
    parsed_people = _parse_people(people, allow_optional=True)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {
        p.person_id: [contact_id for _, _, contact_id in sorted(_keyed(p, groups))]
        for p in parsed_people
    }


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
