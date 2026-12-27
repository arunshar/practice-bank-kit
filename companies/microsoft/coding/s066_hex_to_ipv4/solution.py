"""Convert between 8 hexadecimal characters and a dotted IPv4 address."""

HEX_LENGTH = 8

_ASCII_DIGITS = "0123456789"
_HEX_DIGITS = "0123456789ABCDEF"

# Map each accepted character to its value. Lowercase letters are added
# explicitly, so no Unicode case rule can let another character in.
_HEX_VALUE = {ch: value for value, ch in enumerate(_HEX_DIGITS)}
_HEX_VALUE.update({ch: value for value, ch in enumerate("0123456789abcdef")})


def _parse_octets(hex_text: str) -> list[int]:
    """Validate the text and return its four byte values from left to right."""
    if len(hex_text) != HEX_LENGTH:
        raise ValueError(f"expected {HEX_LENGTH} characters, got {len(hex_text)}")
    octets = []
    for start in range(0, HEX_LENGTH, 2):
        value = 0
        for ch in hex_text[start:start + 2]:
            if ch not in _HEX_VALUE:
                raise ValueError(f"not a hexadecimal character: {ch!r}")
            value = value * 16 + _HEX_VALUE[ch]
        octets.append(value)
    return octets


def hex_to_ipv4(hex_text: str) -> str:
    """Return the address a.b.c.d for 8 hexadecimal characters.

    The first two characters give a. Raise ValueError for any other input.
    """
    return ".".join(str(octet) for octet in _parse_octets(hex_text))


def hex_to_ipv4_reversed(hex_text: str) -> str:
    """Return the address a.b.c.d when the first two characters give d.

    Raise ValueError unless the input is 8 hexadecimal characters.
    """
    return ".".join(str(octet) for octet in reversed(_parse_octets(hex_text)))


def ipv4_to_hex(address: str) -> str:
    """Return 8 uppercase hexadecimal characters for the address a.b.c.d.

    Raise ValueError unless there are four decimal parts from 0 to 255
    without leading zeros.
    """
    parts = address.split(".")
    if len(parts) != 4:
        raise ValueError("expected four parts")
    pairs = []
    for part in parts:
        # Three digits are enough for 255, so longer parts are rejected early.
        if not 1 <= len(part) <= 3 or any(ch not in _ASCII_DIGITS for ch in part):
            raise ValueError(f"not a decimal part: {part!r}")
        if len(part) > 1 and part[0] == "0":
            raise ValueError(f"leading zero: {part!r}")
        value = int(part)
        if value > 255:
            raise ValueError(f"part is above 255: {part!r}")
        pairs.append(_HEX_DIGITS[value >> 4] + _HEX_DIGITS[value & 15])
    return "".join(pairs)
