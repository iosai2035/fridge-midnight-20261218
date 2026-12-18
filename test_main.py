#!/usr/bin/env python3
"""Tests for the fridge-at-midnight one-liner generator.

Run with pytest, or directly: python3 test_main.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent


def test_winner_within_limit():
    best = main.winner()
    assert 1 <= len(best.line) <= 280
    best.line.encode("utf-8")


def test_winner_is_one_sentence_one_line():
    line = main.winner().line
    assert "\n" not in line
    endings = [c for c in line if c in ".!?"]
    assert len(endings) == 1 and line[-1] in ".!?"


def test_pool_size_and_all_candidates_valid():
    assert len(main.CANDIDATES) >= 12
    for line, _angle, _s, _f in main.CANDIDATES:
        main.gate(line)  # every candidate obeys the brief


def test_scorer_is_deterministic():
    first = [(s.line, s.total) for s in main.ranked()]
    second = [(s.line, s.total) for s in main.ranked()]
    assert first == second
    assert first[0][1] >= first[-1][1]


def test_gate_rejects_invalid():
    bad = [
        "",
        "  padded with spaces.  ",
        "Two sentences. Right here.",
        "No ending mark",
        "Line one.\nLine two.",
        "x" * 281 + ".",
    ]
    for line in bad:
        try:
            main.gate(line)
        except ValueError:
            continue
        raise AssertionError(f"gate accepted invalid line: {line!r}")


def test_winner_lands_on_the_scene():
    line = main.winner().line.lower()
    assert "fridge" in line and "midnight" in line


def test_cliche_and_filler_are_fined():
    clean = main.score(
        "At midnight I stand at the open fridge eating grapes one by "
        "one, like a raccoon who pays rent.", 9.0, 9.0)
    cliched = main.score(
        "At midnight the judgmental yogurt in the fridge is really "
        "just chilling, literally.", 9.0, 9.0)
    assert cliched["cliche"] < 0 and cliched["filler"] < 0
    assert sum(cliched.values()) < sum(clean.values())


def test_repeated_content_words_are_fined():
    parts = main.score("Cheese, cheese, cheese at midnight.", 5.0, 5.0)
    assert parts["repeat"] < 0


def test_default_output_path():
    assert str(main.DEFAULT_OUT) == "/output/entry.txt"


def test_list_flag():
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--list"],
        capture_output=True, text=True, check=True)
    assert main.winner().line in proc.stdout
    assert proc.stdout.count("chars") >= 12


def test_out_flag_writes_winner():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "nested" / "entry.txt"
        proc = subprocess.run(
            [sys.executable, str(HERE / "main.py"), "--out", str(out)],
            capture_output=True, text=True, check=True)
        written = out.read_text(encoding="utf-8")
        assert written == main.winner().line + "\n"
        assert len(written.strip()) <= 280
        assert main.winner().line in proc.stdout


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    for test in tests:
        test()
        print(f"ok {test.__name__}")
    print(f"{len(tests)} tests passed")
