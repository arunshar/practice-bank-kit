"""j037: match contacts to people by email domain, then filter and rank them."""

from __future__ import annotations

import heapq
from typing import Iterable, NamedTuple, Optional


class _Contact(NamedTuple):
    contact_id: str
    email: str
    domain: str
    attributes: dict[str, str]


class _Preference(NamedTuple):
    field: str
    position: dict[str, int]  # value -> place in the person's list, 0 is best
    required: bool


class _Person(NamedTuple):
    person_id: str
    email: str
    domain: str
    preferences: list[_Preference]


# ---------------------------------------------------------------- parsing


def email_domain(email: str) -> str:
    """Return the lowercase domain of an email address.

    Spaces around the address are ignored. Raise ValueError unless there is
    exactly one "@", a non-empty name, no inner whitespace, and a domain with
    at least two non-empty labels.
    """
    email = email.strip()
    name, _, domain = email.partition("@")
    labels = domain.split(".")
    if (
        email.count("@") != 1
        or not name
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
        position: dict[str, int] = {}
        for index, value in enumerate(raw_values.split("|")):
            position.setdefault(_normalize(value), index)  # earliest place wins
        preferences.append(_Preference(field, position, required))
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


def _rank_key(person: _Person, contact: _Contact) -> Optional[tuple[int, ...]]:
    """Return the sort key of a contact, or None when a required item fails."""
    key: list[int] = []
    for preference in person.preferences:
        value = contact.attributes.get(preference.field)
        place = None if value is None else preference.position.get(value)
        if place is None:
            if preference.required:
                return None
            # One place after every listed value.
            place = max(preference.position.values()) + 1
        key.append(place)
    return tuple(key)


def _ids(contacts: Iterable[_Contact]) -> list[str]:
    return [contact.contact_id for contact in contacts]


def _keyed(
    person: _Person, groups: dict[str, list[_Contact]]
) -> list[tuple[tuple[int, ...], int, str]]:
    """Accepted contacts as (key, input order, id) triples, still in input order."""
    result = []
    for order, contact in enumerate(_candidates(person, groups)):
        key = _rank_key(person, contact)
        if key is not None:
            result.append((key, order, contact.contact_id))
    return result


def match_by_domain(people: list[str], contacts: list[str]) -> dict[str, list[str]]:
    """Return, for each person id, the contact ids on the same email domain.

    Contacts are in input order, and the person's own address is left out.
    """
    parsed_people = _parse_people(people)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {p.person_id: _ids(_candidates(p, groups)) for p in parsed_people}


def filter_by_preferences(
    people: list[str], contacts: list[str]
) -> dict[str, list[str]]:
    """Return the domain matches that satisfy every preference item of the person.

    Contacts are in input order.
    """
    parsed_people = _parse_people(people)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {
        p.person_id: [contact_id for _, _, contact_id in _keyed(p, groups)]
        for p in parsed_people
    }


def rank_matches(people: list[str], contacts: list[str]) -> dict[str, list[str]]:
    """Return the accepted contacts of each person, best first.

    Earlier preference items matter more, and earlier values are better.
    Contacts that are level on every item are in input order.
    """
    parsed_people = _parse_people(people)
    groups = _group_by_domain(_parse_contacts(contacts))
    return {
        p.person_id: [contact_id for _, _, contact_id in sorted(_keyed(p, groups))]
        for p in parsed_people
    }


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
