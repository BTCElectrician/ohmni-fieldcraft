"""The calc pack never assumes the electrician is a man.

Every message, skill, contract, spec, docstring and comment under src/ohmni_calc/ is public text. None of it
may call the electrician "he", "him", "his" or "himself", or "a man" or "men". Python names are code, not text, and are not read
(wire-derating's figure has a parameter named `his`). A line that really needs one of those words (quoted
code text, or a word about something other than the electrician) goes in ALLOWED with the reason.
"""
import io
import pathlib
import re
import tokenize
import unittest

import ohmni_calc

ROOT = pathlib.Path(ohmni_calc.__file__).resolve().parent
WORD = re.compile(r"\b(him|his|he|himself|men|man's)\b|\ba man\b", re.IGNORECASE)
TEXT_SUFFIXES = {".py", ".md", ".json", ".txt"}
PY_TEXT = {tokenize.STRING, tokenize.COMMENT, getattr(tokenize, "FSTRING_MIDDLE", tokenize.STRING)}

# (path relative to src/ohmni_calc, a piece of the line): each one a word that is not about the electrician.
ALLOWED: set[tuple[str, str]] = set()


def _text_lines(path: pathlib.Path) -> list[tuple[int, str]]:
    """(line number, text) for every line a reader sees: all of a doc, and the strings and comments of a module."""
    text = path.read_text(encoding="utf-8")
    if path.suffix != ".py":
        return list(enumerate(text.splitlines(), 1))
    out = []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in PY_TEXT:
            out += [(tok.start[0] + i, part) for i, part in enumerate(tok.string.splitlines())]
    return out


class NeutralWording(unittest.TestCase):
    def test_no_gendered_pronoun_for_the_electrician(self):
        found = []
        for path in sorted(ROOT.rglob("*")):
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES or "__pycache__" in path.parts:
                continue
            rel = path.relative_to(ROOT).as_posix()
            for n, line in _text_lines(path):
                if WORD.search(line) and not any(rel == f and piece in line for f, piece in ALLOWED):
                    found.append(f"{rel}:{n}: {line.strip()[:120]}")
        if found:
            self.fail(f"{len(found)} line(s) say he, him, his, himself, a man or men:\n" + "\n".join(found[:40]))

    def test_every_allowed_line_still_exists(self):
        # An allowance whose line was reworded is dead weight: take it out.
        for rel, piece in ALLOWED:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(piece, text, f"{rel}: allowed line no longer there: {piece!r}")


if __name__ == "__main__":
    unittest.main()
