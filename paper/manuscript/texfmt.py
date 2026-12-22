"""Post-process generated tables: a true minus sign for negative numbers and no signed zeros.

Run after the table generators (build.sh does). Idempotent.
"""
import pathlib
import re

_PRE = r"(?<![\w.\\^_}\-\[])(?<![a-zA-Z]\{)(?<!\^\{)(?<!_\{)(?<!\\\\\[)"
_NEG_ZERO = re.compile(_PRE + r"-(0(?:\.0+)?)(?![\d.])")
_NEG = re.compile(_PRE + r"-(?=\.?\d)")
_BRACKET = re.compile(r"(?<!\\\\\[)(?<=[\[(,; ])-(?=\.?\d)")


def minus(text: str) -> str:
    text = _NEG_ZERO.sub(r"\1", text)
    text = _NEG.sub(r"\\ensuremath{-}", text)
    return _BRACKET.sub(r"\\ensuremath{-}", text)


if __name__ == "__main__":
    for p in sorted((pathlib.Path(__file__).parent / "tables").glob("*.tex")):
        new = minus(p.read_text())
        if new != p.read_text():
            p.write_text(new)
