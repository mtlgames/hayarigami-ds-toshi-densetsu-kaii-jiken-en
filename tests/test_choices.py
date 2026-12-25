"""Every option the player picks starts with a capital, also when it ends the sentence above it (glossary.md)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import textfmt

LOWER = re.compile(r"\[choice[^\]]*\](?:\[[^\]]*\]|[ \"'.])*[a-z]")


def test_choices_start_with_a_capital():
    bad = [r["id"] for name in textfmt.SCRIPTS.values() for r in extract.read(name) if LOWER.search(r["en"])]
    assert not bad, bad
