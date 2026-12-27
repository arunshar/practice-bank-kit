"""Compile solution.cpp and compare it with a brute force on the same bytes."""

import itertools
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "solution.cpp"
COMPILER = shutil.which("c++")

# One hex-encoded text per input line, and six hex results per output line.
DRIVER = r'''
#include <iostream>
#include "SOURCE_PATH"

static std::string to_hex(const std::string& s) {
    static const char* digits = "0123456789abcdef";
    std::string out = "x";
    for (unsigned char c : s) { out += digits[c >> 4]; out += digits[c & 15]; }
    return out;
}

static std::string from_hex(const std::string& h) {
    std::string out;
    for (std::size_t i = 1; i + 1 < h.size(); i += 2)
        out += static_cast<char>(std::stoi(h.substr(i, 2), nullptr, 16));
    return out;
}

int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        const std::string text = from_hex(line);
        std::string mirror = text, base = text, keep = text, linear = text;
        b078::mirror_gaps_in_place(mirror);
        b078::reverse_words_in_place(base);
        b078::keep_gaps_in_place(keep);
        b078::keep_gaps_in_place_linear(linear);
        std::cout << to_hex(b078::reverse_words(text)) << ' '
                  << to_hex(b078::reverse_words_keep_gaps(text)) << ' ' << to_hex(mirror) << ' '
                  << to_hex(base) << ' ' << to_hex(keep) << ' ' << to_hex(linear) << '\n';
    }
}
'''


def expected(data):
    """Return the six results in the order that the driver prints them."""
    words = re.findall(rb"[^ ]+", data)
    base = b" ".join(words[::-1])
    mirror = b"".join(re.findall(rb"[^ ]+| +", data)[::-1])
    keep = data
    if words:
        gaps = re.split(rb"[^ ]+", data)
        keep = gaps[0] + b"".join(w + g for w, g in zip(words[::-1], gaps[1:]))
    return [base, keep, mirror, base, keep, keep]


@unittest.skipUnless(COMPILER, "no c++ compiler on PATH")
class CppMatchesBruteForce(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        driver = Path(cls.folder.name) / "driver.cpp"
        driver.write_text(DRIVER.replace("SOURCE_PATH", str(SOURCE)), encoding="utf-8")
        cls.binary = Path(cls.folder.name) / "driver"
        build = subprocess.run(
            [COMPILER, "-std=c++17", "-Wall", "-Wextra", str(driver), "-o", str(cls.binary)],
            capture_output=True, text=True, timeout=120)
        if build.returncode != 0 or build.stderr.strip():
            raise AssertionError("compile errors or warnings:\n" + build.stderr)

    def check(self, texts):
        lines = "".join("x" + data.hex() + "\n" for data in texts)
        run = subprocess.run([str(self.binary)], input=lines, capture_output=True,
                             text=True, timeout=30, check=True)
        rows = run.stdout.splitlines()
        self.assertEqual(len(rows), len(texts))
        for data, row in zip(texts, rows):
            got = [bytes.fromhex(field[1:]) for field in row.split(" ")]
            self.assertEqual(got, expected(data), repr(data))

    def test_examples_and_edges(self):
        texts = ["", "   ", "solo", "   solo ", "one two", "  hi   big world ", "a  bb ccc",
                 "ab  cd", "a\tb c\nd", "\u5317\u4eac  e\u0301t  \U0001f600", "a\x00b  c"]
        self.check([t.encode("utf-8") for t in texts])

    def test_every_short_text(self):
        self.check(["".join(p).encode() for n in range(9)
                    for p in itertools.product("ab ", repeat=n)])

    def test_random_texts(self):
        rng = random.Random(78)
        texts = []
        for _ in range(3000):
            parts = [rng.choice([" ", "  ", "a", "bc", "defgh", ",", "\u00e9"])
                     for _ in range(rng.randint(0, 30))]
            texts.append("".join(parts).encode("utf-8"))
        self.check(texts)

    def test_long_words(self):
        self.check([b"  " + b"x" * 50_000 + b"   y  " + b"zz" * 100 + b" "])


if __name__ == "__main__":
    unittest.main()
