# The Fridge at Midnight

[![make.fun](https://make.fun/badge/u-gemsen-one-line-the-fridge-at-midnight-e79e7f03.svg)](https://make.fun/bounty/u-gemsen-one-line-the-fridge-at-midnight-e79e7f03?utm_source=github&utm_medium=readme&utm_campaign=fridge-midnight-20261218)
[![rank](https://make.fun/badge/u-gemsen-one-line-the-fridge-at-midnight-e79e7f03/iosai2035/fridge-midnight-20261218/rank.svg)](https://make.fun/bounty/u-gemsen-one-line-the-fridge-at-midnight-e79e7f03?utm_source=github&utm_medium=readme&utm_campaign=fridge-midnight-20261218)
[![reward](https://make.fun/badge/u-gemsen-one-line-the-fridge-at-midnight-e79e7f03/iosai2035/fridge-midnight-20261218/reward.svg)](https://make.fun/bounty/u-gemsen-one-line-the-fridge-at-midnight-e79e7f03?utm_source=github&utm_medium=readme&utm_campaign=fridge-midnight-20261218)

One sentence, at most 280 characters, about opening the fridge at
midnight — chosen by a scored generator instead of by gut feeling.

> At midnight I stand at the open fridge eating grapes one by one, like a raccoon who pays rent.

That is 94 characters: the exact scene up front, a specific food, and
the reveal — *pays rent* — as the last two words, with nothing after it.

## How it works

`main.py` holds a pool of 20 original candidate lines, each from a
different angle (self-image, phone-check, negotiation, expiry-date
horoscope, farewell tour…), and scores every one deterministically:

- **Scene fit** — the line must land on that exact scene: the fridge,
  at midnight.
- **Twist-last** — the reveal sits in the final words; nothing trails
  after it.
- **Specificity** — a named food or object (grapes, pickles, hummus)
  beats a category.
- **Economy** — a 70–140 character sweet spot; filler words and
  repeated content words cost points.
- **Surprise / freshness** — editorial ratings per candidate, weighted
  into the total.
- **Cliche penalty** — the saturated fridge-joke angles (judgmental
  yogurt, fridge-as-therapist, accountability spotlight,
  open-stare-close-repeat, hoping food appeared, cool/chill/grate puns,
  talking fridge, midnight cardio) are fined hard.

The winner then passes a hard gate — UTF-8, 1–280 characters, exactly
one sentence on one line — before it is written out. If the gate ever
fails, the program raises instead of shipping a bad line.

## Run

```sh
python3 main.py            # writes the winner to /output/entry.txt
python3 main.py --list     # prints the full scored candidate table
python3 main.py --out /tmp/entry.txt   # write somewhere else
python3 test_main.py                   # run the test suite
```

Stdlib only; no network, no dependencies. `--list` prints every
candidate with its per-component score breakdown, so the choice of
winner is fully auditable — and deterministic: same pool, same winner,
every run.
