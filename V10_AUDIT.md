# Which shapes on S115 can we recognize again?

[Check all 68 coordinates, labels and ranks](data/v10/audit/groups.csv) · [Compare original images](atlas/rings.html) · [Full results](data/v10/audit/results.json)

**The inherited labels fail a direct check on the repeated ring.** The older word records cover 24 of the 68 marked centers. Only 11 centers have an unambiguous box of their own. A fresh method using stroke directions recovered the expected position for 54 of the 68 images when the other three runs served as examples. This measures recognition on one ring. It supplies no meanings.

## The 17 boxes are spread across the entire ring

For example, compare column 14 in [the four runs](data/v9/rings/ring-order.png). It is the only column with a separate word box covering each of the four centers. All four recorded v4 labels differ.

| Position | Scan x, y in pixels | v4 box | Label |
| --- | --- | --- | --- |
| A14 | 1105.65, 324.53 | S115_L002_W02 | `ahkkn` |
| B14 | 1358.68, 972.58 | S115_L002_W06 | `bbbkhk` |
| C14 | 745.74, 1227.20 | S115_L002_W09 | `akrall` |
| D14 | 444.32, 654.88 | S115_L002_W13 | `kk` |

On [the original page](data/scans/S115.jpg) the four marks face different directions. The [v3 routine](src/viterbi_lexicon.py#L1767) passes page-aligned crops directly to its word reader. The [v4 routine](src/word_denoiser.py#L451) uses zero rotation for these words. Orientation is a possible source of disagreement. Poor segmentation matters too. Six v4 rectangles contain multiple centers, including D1 through D3 together in S115_L002_W10.

### Coordinate check

I used the [Phase 9 marked angles](data/v9/rings/centers.txt) starting after the largest gap. For clockwise angle θ from the top, the projected scan point is (916 + 486 sin θ, 772 − 486 cos θ). I tested every S115 rectangle with right and bottom limits excluded. A one-to-one match requires that exactly one box contain the center and that the box contain no other marked center. The last column below compares complete recorded strings only when both examples of a position meet this rule.

| Source | Centers covered | Boxes touching centers | One-to-one positions | Identical labels among comparable pairs |
| --- | ---: | ---: | ---: | ---: |
| Early corpus | 24 | 17 | 11 | 1 / 8 |
| v3 | 24 | 17 | 11 | 0 / 8 |
| v4 | 24 | 17 | 11 | 0 / 8 |
| Topology radicals | 39 | 35 | 29 | 0 / 16 |

Among the 35 radical boxes containing a center, 18 have a midpoint more than 25 pixels from the reference radius. Some extend across the space between bands. For example, S115_T0132 covers A14 but has a midpoint at about 540 px. No column has one-to-one radical boxes in all four runs. Moving the reference radius by five pixels either way leaves the v4 counts unchanged. Radical coverage varies between 37 and 39 centers, still with no exact agreements.

Projected centers are a geometric proxy. A missed center can still have some strokes inside a box, and a rectangle covering a center can contain unrelated ink. Even so, no source yields one consistent four-run label for a single column. I did not search the corpus for short label combinations because these records fail the [source recovery check](data/v10/audit/design.md). A negative result from that search would be hard to interpret.

## Recognition from the scan alone

I unrolled [S115](data/scans/S115.jpg) clockwise, subtracted the local background, suppressed long horizontal rules and cut each group at the midpoints to its neighbors. I centered foreground ink and made a modest isotropic size adjustment. Each 48 × 48 patch is represented by a six-by-six grid of eight-bin histograms of unsigned brightness-gradient directions. This retains where and how edges run without requiring their darkness to match exactly.

For each target, the entire run containing it is held out. Its score for each column is its mean cosine similarity to the other three examples. **The guess uses neither neighboring answers nor an enforced one-to-one assignment.** Ties count against the correct rank. Column numbers are visual position labels, not assumed distinct characters.

| Comparison | First choice | Within top three |
| --- | ---: | ---: |
| Earlier pixel method, rerun | 38 / 68 | 50 / 68 |
| Stroke directions, primary settings | **54 / 68** | **65 / 68** |
| Fixed width of 41 samples | 48 / 68 | 65 / 68 |
| Crop width alone | 10 / 68 | 19 / 68 |
| Contrast threshold 9 or 17 | 55 or 49 | 64 or 64 |
| Radius 481 or 491 px | 48 or 57 | 59 or 67 |

- **Most stable** — columns 3, 5 and 10 scored four out of four under the primary method and all five image variants. At the primary settings columns 1, 7, 8, 13 and 17 were also perfect.
- **Main confusions** — only one of four images in column 16 ranked first. A16 favored 13, B16 favored 17 and D16 favored 1. Both A14 and D14 favored 10. Column 14 rises above much of the band, so a tight radial crop can omit important ink.
- **Method disagreement** — stroke directions corrected 20 prior misses and lost four prior successes. In an exploratory check, accepting only identical first choices from both methods kept 38 of 68 targets. Of those, 34 were correct. Both methods missed C11, C12, C15 and D4. The remaining 30 targets receive no answer under this rule.

These are repeated measurements of a single visually selected ring. The original group boundaries and alignment were seen before this analysis. Even a perfect column here could be a poor template for a new hand, a different scale or a fragment cut from a longer inscription. A high score on an isolated candidate elsewhere needs controls for how many candidates were searched.

[Code](src/reference_audit_v10.py) · [Tests](tests/test_reference_audit_v10.py)

```sh
python3 -B src/reference_audit_v10.py
python3 -B -m unittest discover -s tests -p 'test_reference_audit_v10.py'
```
