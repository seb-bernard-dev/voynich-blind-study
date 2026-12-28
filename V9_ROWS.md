# Extra space above rows near the margin stars

[Inspect each target in the scans](data/v9/rows/index.html) · [Recorded design](data/v9/rows/design.md) · [Measurements](data/v9/rows/results.json) · [Code](src/row_geometry_v9.py)

Across the nine pages reserved for this check, **the row near a margin star had a larger gap above it than below it on average on every page**. Among 95 matched positions, the average distances between the centers of neighboring rows were 34.84 pixels above and 32.21 below. There were 64 larger gaps above, 26 larger below and five ties. One of 96 targets could not be matched by the rule.

This supports an association between the marks and local text layout. The spacing could help locate some divisions in the writing. Its specificity is limited. Among 185 candidate rows with more space above, only 64 matched a tested star. The results cannot establish whether any particular row begins a passage or what the writing means.

## Look at two marks on one page

On [S200](data/scans/S200.jpg), the star at height 581 pixels coincides with a detected row 43 pixels below the preceding row and 31 above the following one. The star at height 769 shows the reverse. Its matched row at height 789 has a gap of 27 pixels above and 39 below. The [inspector](data/v9/rows/index.html) shows the marks and measured positions together, including failures.

## Design

Phase 8's writing-only test compared three heights using a combination of stroke length and ink density. It failed on S198–S206. Here I asked a narrower question about **spacing around an already located mark**.

I explored stroke, component, ink density and line spacing measures on S184–S197. Then I [fixed the spacing rule](data/v9/rows/design.md) before computing the new scores on S198–S206. These pages were already seen and analyzed in Phase 8. The split checks this procedure within one document. A fresh independent replication would need other data.

1. Use the [margin coordinates](data/v8/margins.txt) to place a single 300-pixel-wide strip on each page. The strip starts 38 pixels to the right of that page's rightmost mark center. This choice uses the horizontal position of the marks. The detector then estimates rows on the whole strip without consulting mark heights, colors or any transcription.
2. Count pixels more than 24 grayscale levels below a 33 × 33 local mean. Smooth row density vertically with a Gaussian of standard deviation 2.8 pixels. Use peaks spaced at least 20 pixels apart, minimum height 0.048 and minimum prominence 0.024. Keep peaks strictly between heights 100 and 1600.
3. Omit the first and last marks on each page and any outside heights 180–1499. For each target, find the nearest peak to a point eight pixels below its center, a correction suggested by the exploratory pages. Accept peaks within 17 pixels of that point and with both neighbors present. The detector picks the upper peak if two are equally close.
4. Subtract the distance to the following peak from the distance to the preceding one. Cap each distance at 60 pixels so a missed line has limited influence. Unmatched targets score zero. The primary statistic is the sum over all 96 targets. No matched target on the nine check pages had a gap above the cap.

| Sample | Matched / tested | Mean above on matches | Mean below on matches | Mean signed difference per target, including zeros |
| --- | ---: | ---: | ---: | ---: |
| S184–S197, exploratory | 169 / 176 | 35.85 px | 32.28 px | +3.43 px |
| S198–S206, check | 95 / 96 | 34.84 px | 32.21 px | +2.60 px |

The high match count is expected because many rows lie less than 34 pixels apart. It is the **direction of the spacing difference** that matters here.

## Controls

I moved all targets together on each page by each of 1,320 vertical offsets, wrapping within the test interval. This retains the spacing pattern on a circle and leaves all rows in place. For each offset I repeated the identical matching rule. Integer convolution counts the exact distribution of sums under independent, uniformly chosen page offsets. The observed sum was +250 pixels against a shifted expectation of −8.76. The one-sided probability of a value this large or larger was **0.000736**. Using a common shift on both sides of each leaf gave **0.00208**.

| Check pages | Matched | Difference per target | One-sided probability under page shifts |
| --- | ---: | ---: | ---: |
| Recorded primary rule | 95 | +2.60 px | 0.000736 |
| Align at mark center | 93 | +2.96 px | 0.000124 |
| Align 4 px below center | 93 | +2.80 px | 0.000282 |
| Align 12 px below center | 96 | +2.23 px | 0.00345 |
| Move the strip 60 px farther into the writing | 94 | +3.59 px | 0.0000129 |
| Exclude any gap over 60 px | 95 | +2.60 px | 0.000736 |

These variations reuse the same data. The primary strip and the strip moved farther right overlap by 240 pixels. The latter checks possible intrusion by margin strokes.

### Additional diagnostic after seeing the result

I rotated the identities of the matched rows through the list of possible rows per page, preserving the number of matches and their relative row distances around a circle. Candidates were peaks with two neighbors at heights 171–1524, the possible range under the primary matching rule. The same +250 sum was compared with an expected −9.70, giving a one-sided probability of 0.000608 under this rotation model.

Of 368 candidate rows, the spacing contrast ranked matched rows above unmatched rows on the same page about 63% of the time, averaging pages equally and counting ties as half. This modest ranking performance helps distinguish a group tendency from useful prediction for one row. Some rows outside the tested targets may also have marks because of the exclusions.

## Limits

A peak measures the vertical center of concentrated ink, which can shift with the shape and density of the writing, page slant, stains, line curvature or segmentation errors. The measurement does not directly recover a pen baseline or the height of a blank strip of parchment. Neither circular comparison accounts for every possible trend in page layout. The historical order in which text and marks were added remains unknown.

## Reproduce

Run from the project root with Python, NumPy, SciPy and Pillow.

```sh
python3 -B src/row_geometry_v9.py
python3 -B -m unittest discover -s tests -p 'test_row_geometry_v9.py'
```

The [result file](data/v9/rows/results.json) records each strip's left coordinate, detected peak heights, all target matches and sensitivity checks. The offline [inspector](data/v9/rows/index.html) reads the compact exports in the same directory.
