# Does the S115 sequence recur on other circles?

**No full repeat stood out across 16 other scans.** A shorter match on S126 looked promising. The same four starting positions that won on every scan also scored best when the target order was discarded. This makes a common visual resemblance a plausible explanation.

[Compare the winning patches and original arcs](data/v10/circles/matches.png) · [Bands 1–29](data/v10/circles/bands_1.jpg) · [Bands 30–58](data/v10/circles/bands_2.jpg) · [Complete scores and locations](data/v10/circles/results.json)

## Results

The reference consists of four [17-position runs on S115](data/v9/rings/ring-order.png). Scores average the similarity of each target patch to all four examples of its reference position. Larger scores indicate a closer visual fit. The scan p column accounts for all settings on that scan. The whole search p column also accounts for searching the other scans. The final column doubles it for testing two lengths, capped at one.

| Positions | Scan | Band | First S115 position | Score | Scan p | Whole search p | Both lengths |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 17 | S125, best | 7 | 15 | .5491 | .021 | .493 | .986 |
| 17 | S129 | 23 | 11 | .5401 | .419 | .974 | 1 |
| 8 | S126, best | 11 | 15 | .6667 | .005 | .035 | .070 |
| 8 | S129, second | 24 | 17 | .6580 | .006 | .076 | .152 |

All four runs above traverse the target counterclockwise. The previous [S129 test](data/v9/rings/transfer.json) fixed the S115 start. Its 2,824 paths give .5244 and p = .6704. A regression test reproduces that score before allowing shifts. Across the expanded search, shuffled maxima had medians of .5490 for 17 positions and .6289 for eight.

## Why the shorter match needs caution

- Inspection of the [S126 arc](data/scans/S126.jpg) and [S129 arc](data/scans/S129.jpg) shows narrow cuts through strokes. S126 includes a faint near-vertical mark in a gap. S129 includes loops and a tall joined shape. The selected cuts do not establish eight intact signs.
- On the 16 scans the best eight-patch runs start at S115 position 16 six times, 15 five times, 17 twice and 1 three times. As a diagnostic, average **every** target patch per segmentation against each reference position, then average the 190 segmentations equally. Even with no target order left, the four easiest eight-position spans start at 16, 15, 17 and 1, in that order. Their mean scores range from .421 to .428. The weakest span starts at 7 and averages .339.
- Two follow-up checks further reduce confidence. Shuffling the eight adjacent pairs of S115 positions as units while keeping position 17 fixed gives whole-search p = .160 for eight and .429 for 17. Subtracting the mean similarity of each patch and then each reference column within a segmentation changes the leading scans to S122 and S159, with p = .278 and .153 respectively under single-position shuffles. These are exploratory checks without a two-length adjustment.

## Scope and controls

The [design](data/v10/circles/design.md) fixed the main search before scoring. The [58 paths](data/v10/circles/bands.txt) trace 34 circular diagrams across S122–S135, S157 and S159. They follow visually chosen radii interpolated every 45 degrees, or constant radii for S129. Each turn has 3,072 samples starting at the top and moving clockwise. Paths can drift, especially on S132a and S159. S131 is faint. Dividers, interruptions and illustration strokes can enter the sample. This survey cannot establish absence elsewhere.

The search uses the [S115 marked centers](data/v9/rings/centers.txt) beginning after the largest gap. It centers blurred ink profiles on their mass and normalizes each before averaging the four reference runs. Three automatic settings per band find candidate patches. The 16 earlier S129 settings are included as well. We test every start on both circles and both directions on the target, allowing wraparound and keeping individual patches upright. Windows touching any of ten blank patches are excluded. This leaves 576,980 comparisons at length 17 and 580,040 at length eight.

Each of 999 seeded trials shuffles the reference positions once for all scans and repeats the entire search. Tail areas count ties and include the observed order. They measure the effect of rearranging this reference under the specified search. The many overlapping comparisons are dependent.

As a positive control, each S115 run in turn was withheld from the reference. All four returned the original direction and relative phase over 17 positions, each p = .001. With automatic cuts and manual centers used to assign patches to runs, all four still favored clockwise order, with p = .001 to .003 per run. These checks use the same ring and cannot measure sensitivity to different handwriting or image scales.

## Reproduce

Run from the project root. JSON record numbers, target indices and reference starts are zero-based. Band numbers and reported S115 positions are one-based.

```sh
python3 -B src/circles_v10.py
python3 -B -m unittest discover -s tests -p 'test_circles_v10.py' -v
```
