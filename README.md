# One day of world news, one picture — Sunday, 29 November 2026

[![event](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/fuziolee/news-image-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/fuziolee/news-image-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129)

Entry for the make.fun bounty
[news-image-20261129](https://make.fun/bounty/news-image-20261129):
sum up 29 November 2026's world news in one image.

## What the image shows

A dense 1024x1024 front page, "SUNDAY, 29 NOVEMBER 2026", with
**50 stories from 7 regions** (Europe 9, Middle East 7, Asia 9,
Americas 11, Africa 7, Oceania 4, Global 3), all of which happened
or were first reported on 29 November 2026:

- **The Day in UTC** — a 6-entry timeline (Mike Love's death first
  reported, Swiss polls close, the Swiss arms vote, the Cygnus
  launch, the Citi shake-up, Sanchez concedes in Spain).
- **4 hero stories** — Spain swings right (PP 132, Vox 52),
  the third mine strike in the Strait of Hormuz, Pakistan sending
  troops to defend Saudi Arabia, and Ebola deaths passing 6,000
  in DR Congo.
- **12 more stories in brief** — SpaceX's two Falcon 9 launches,
  Israel's Gaza stabilisation force, the Swiss referendums,
  Bangladesh's crackdown, Mexico vs the DEA, Zelenskyy's plea for
  interceptors, the Duterte trial eve, the WHO on Cuba, El
  Salvador's Haiti deployment, South Africa's upgrade, the OPEC+
  split, and Trump's film-production plan.
- **Where it happened** — a world map with 16 numbered dots, one
  per hero/brief story, plus 34 small dots for the one-liners,
  with a region-colour legend.
- **Also on Sunday** — 34 more stories in brief, each on exactly
  one line.
- **Date check** — a full-width banner and footer stating every
  story happened or was first reported on 29 November 2026, with
  "CLAIM = one side's account, not independently confirmed."

Sources: Reuters, AP, AFP, BBC, ABC, Guardian, Al Jazeera, SpaceX,
ICC, S&P, FAZ, Kyiv Independent, The New Times.

## How to run

`main.py` draws the image from scratch with Python's standard
library only (no network, no fonts from disk — the glyphs are a
hand-built 5x7 bitmap font). It is deterministic: every run writes
byte-identical output.

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # ...or to any path you pass
```

Output: `entry.png`, 1024x1024, under 1 MiB.

## License

MIT — see `LICENSE`.
