#!/usr/bin/env python3
"""The Fridge at Midnight -- a scored one-liner generator.

Writes ONE sentence (max 280 chars) to /output/entry.txt: the funniest
line about opening the fridge at midnight, chosen from an original
candidate pool by a deterministic scorer that encodes one-liner craft:

* scene fit      -- the line must land on that exact scene
* twist-last     -- the reveal word/phrase sits at the very end
* specificity    -- a named food/object beats a category
* economy        -- a length sweet spot; filler words cost points
* freshness      -- editorial surprise/freshness ratings per candidate
* cliche penalty -- the saturated fridge-joke angles are fined hard

Stdlib only, no network. Usage:
    python3 main.py              # write the winner to /output/entry.txt
    python3 main.py --out PATH   # write the winner to PATH instead
    python3 main.py --list       # print the scored candidate table
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

MAX_CHARS = 280
DEFAULT_OUT = Path("/output/entry.txt")

# ---------------------------------------------------------------------------
# Candidate pool: (line, angle, surprise 0-10, freshness 0-10).
# Every line is original to this entry. Angles deliberately steer away
# from the saturated set (judgmental yogurt, fridge-as-therapist,
# accountability spotlight, open-stare-close-repeat, hoping food
# appeared, cool/chill/grate puns, talking fridge, midnight cardio).
# Surprise/freshness are editorial ratings; everything else about a
# line's score is computed from the text itself by score() below.
# ---------------------------------------------------------------------------
CANDIDATES: list[tuple[str, str, float, float]] = [
    ("At midnight I stand at the open fridge eating grapes one by one, "
     "like a raccoon who pays rent.", "self-image", 9.0, 9.0),
    ("My diet starts tomorrow, so tonight the fridge and I are in a "
     "long-distance relationship conducted entirely in person.",
     "diet-tomorrow", 8.5, 8.5),
    ("I whispered 'just water' to the fridge, then left with cheese in "
     "my mouth like a burglar carrying his own evidence.",
     "negotiation", 8.0, 8.0),
    ("I opened the fridge at midnight to check whether the leftover "
     "rice had texted back.", "phone-check", 8.0, 8.5),
    ("At midnight I moved the pickles aside again, in case the good "
     "food was hiding behind them out of modesty.", "moved-aside", 7.5, 8.0),
    ("I ate the last slice standing in the fridge light so my chair "
     "would never know.", "standing-doesnt-count", 7.5, 7.5),
    ("At 12:04 I apologized to the salad for waking it up for nothing.",
     "apology", 7.0, 8.0),
    ("I opened the fridge hoping the expired milk had finally made a "
     "decision for both of us.", "expiry", 7.5, 7.5),
    ("I checked the fridge three times because the first two times I "
     "was only there for the cold air and plausible deniability.",
     "plausible-deniability", 7.0, 7.0),
    ("The fridge at midnight contains exactly one meal: the ingredients "
     "for a meal I was too tired to invent yesterday.", "ingredients", 7.0, 7.5),
    ("I opened the fridge at midnight and the leftover pasta and I "
     "agreed to pretend this was breakfast.", "time-shift", 7.0, 7.0),
    ("I went for water and returned with cold pizza, which is how I "
     "learned my feet take orders from my stomach.", "feet-orders", 6.5, 6.5),
    ("At midnight, the fridge is the only room in the house where I "
     "still believe in second chances for leftovers.", "second-chances", 6.5, 7.0),
    ("I opened the fridge so quietly that even the eggs pretended to "
     "be asleep.", "quiet", 7.0, 7.5),
    ("I checked the fridge at midnight the way people check a locked "
     "door: not because I doubted it, but because I hoped I was wrong.",
     "locked-door", 7.5, 7.5),
    ("At midnight I read the expiry date on the hummus like a horoscope "
     "I was allowed to argue with.", "expiry-horoscope", 7.5, 8.0),
    ("I told the cheese this was the last time, and we both knew I was "
     "negotiating with the part of me that buys cheese.",
     "who-is-in-charge", 7.0, 7.0),
    ("Opening the fridge at midnight is just me checking whether my "
     "willpower left a note.", "willpower-note", 7.0, 7.0),
    ("I opened the fridge at midnight for one grape and stayed for "
     "the whole bunch's farewell tour.", "farewell-tour", 7.5, 8.0),
    ("At midnight the fridge door and I have an understanding: it "
     "pretends not to squeak, and I pretend this is a snack.",
     "understanding", 7.5, 8.0),
]

# Concrete foods/objects: naming one earns specificity points.
SPECIFIC = {
    "grapes", "grape", "bunch", "cheese", "rice", "pickles", "salad",
    "milk", "pasta",
    "pizza", "eggs", "hummus", "slice", "cake", "butter", "ham",
    "chair", "door", "note", "horoscope", "raccoon", "burglar",
}

# Saturated angles: any hit is fined, however well written.
CLICHES = (
    "judging me", "judgmental", "therapist", "spotlight", "flashlight",
    "staring contest", "still nothing", "nothing changed", "appeared",
    "chill", "grate", "lettuce", "cardio", "close the door",
    "restock", "yogurt", "yoghurt",
)

# Words that pad a one-liner without feeding the twist.
FILLER = {
    "just", "really", "very", "actually", "basically", "literally",
    "somehow", "somewhat", "quite", "rather", "maybe", "perhaps",
}

# A reveal that lands in the final words: concrete image nouns and
# turn-verbs. Nothing may follow the reveal, so only the tail counts.
TWIST_TAIL = {
    "rent", "person", "evidence", "back", "modesty", "know", "nothing",
    "us", "deniability", "yesterday", "breakfast", "stomach",
    "leftovers", "asleep", "wrong", "with", "cheese", "note",
    "tour", "snack",
}

# Function words may repeat freely; a repeated content word usually
# means the line is spending words it already spent (cheese...cheese).
STOPWORDS = {
    "the", "a", "an", "i", "my", "me", "it", "is", "was", "were",
    "and", "or", "but", "to", "of", "for", "in", "on", "at", "this",
    "that", "with", "from", "by", "one", "not", "no", "so", "if",
}


@dataclass(frozen=True)
class Scored:
    line: str
    angle: str
    total: float
    parts: dict[str, float]


def _words(line: str) -> list[str]:
    # Drop quoting apostrophes ('just -> just, so quoted filler still
    # counts) and possessive endings (bunch's -> bunch).
    return [w.removesuffix("'s")
            for w in re.findall(r"[a-z]+(?:'[a-z]+)?", line.lower())]


def score(line: str, surprise: float, freshness: float) -> dict[str, float]:
    """Score one candidate; every component is inspectable in --list."""
    words = _words(line)
    word_set = set(words)
    lower = line.lower()
    parts: dict[str, float] = {}

    # Scene fit: fridge + a midnight marker is the exact brief.
    parts["scene"] = (3.0 if "fridge" in word_set else 0.0) + (
        3.0 if ("midnight" in word_set or "12:04" in line
                or "tonight" in word_set) else 0.0)

    # Specificity: up to two named concrete things.
    parts["specific"] = 1.5 * min(2, len(word_set & SPECIFIC))

    # Twist-last: a reveal word inside the final three words.
    tail = set(words[-3:]) if words else set()
    parts["twist_last"] = 3.0 if tail & TWIST_TAIL else 0.0

    # Economy: sweet spot 70-140 chars; fade outside it, never reward bloat.
    n = len(line)
    if 70 <= n <= 140:
        parts["economy"] = 3.0
    elif n < 70:
        parts["economy"] = 3.0 * n / 70.0
    else:
        parts["economy"] = max(0.0, 3.0 - (n - 140) / 40.0)

    # Editorial craft ratings (the pairwise judge's surprise + freshness).
    parts["surprise"] = 0.6 * surprise
    parts["freshness"] = 0.6 * freshness

    # Penalties: cliches, filler, and repeated content words.
    parts["cliche"] = -4.0 * sum(1 for c in CLICHES if c in lower)
    parts["filler"] = -0.75 * sum(1 for w in words if w in FILLER)
    content = [w for w in words if w not in STOPWORDS]
    repeats = len(content) - len(set(content))
    parts["repeat"] = -0.5 * repeats
    return parts


def ranked() -> list[Scored]:
    """All candidates, best first; ties break on the line text (stable)."""
    out = []
    for line, angle, surprise, freshness in CANDIDATES:
        parts = score(line, surprise, freshness)
        out.append(Scored(line, angle, round(sum(parts.values()), 4), parts))
    out.sort(key=lambda s: (-s.total, s.line))
    return out


def gate(line: str) -> None:
    """Hard gate: the shipped line must obey the brief exactly."""
    if not line or line != line.strip():
        raise ValueError("line is empty or has surrounding whitespace")
    if "\n" in line or "\r" in line:
        raise ValueError("line must be a single line")
    if len(line) > MAX_CHARS:
        raise ValueError(f"line is {len(line)} chars, max {MAX_CHARS}")
    line.encode("utf-8")  # must be UTF-8 encodable
    # One sentence: exactly one sentence-ending mark, at the very end.
    endings = [c for c in line if c in ".!?"]
    if len(endings) != 1 or line[-1] not in ".!?":
        raise ValueError("line must be exactly one sentence")


def winner() -> Scored:
    best = ranked()[0]
    gate(best.line)
    return best


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help="where to write the winning line "
                             "(default: /output/entry.txt)")
    parser.add_argument("--list", action="store_true",
                        help="print the scored candidate table and exit")
    args = parser.parse_args(argv)

    if args.list:
        for i, s in enumerate(ranked(), 1):
            detail = " ".join(f"{k}={v:+.2f}" for k, v in s.parts.items())
            print(f"{i:2d}. [{s.total:6.2f}] ({len(s.line):3d} chars, "
                  f"{s.angle}) {s.line}\n     {detail}")
        return 0

    best = winner()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(best.line + "\n", encoding="utf-8")
    print(best.line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
