# Row spacing check

I inspected early examples and compared several detectors of horizontal strokes, vertical strokes, components, density, and row spacing on S184–S197. Row spacing showed the clearest directional tendency. I recorded this design before running this new measurement on S198–S206. Earlier studies had already seen those pages and their mark positions.

**Primary question.** Does the row nearest a mark have more space above than below it? Use a 300 px crop beginning 38 px right of the rightmost recorded mark center on the page. This horizontal choice uses mark positions. Within that crop detect all rows before looking at any mark heights. Use luminance at least 24 levels below a 33 × 33 local mean, density smoothed vertically with a 2.8 px Gaussian, and peaks over 0.048 with prominence 0.024 and spacing at least 20 px. Retain peak centers strictly between y = 100 and y = 1600.

Test S198–S206. Take the Phase 8 interior targets, omitting first and last marks and keeping y = 180 through 1499. Look for the nearest peak to y + 8, a correction for the observed alignment of the mark center above the ink peak on the exploratory pages. Ties favor the earlier peak. If it is within 17 px and has both neighbors, score its preceding interpeak distance minus its following distance. Cap each distance at 60 px to limit the impact of missed rows. Otherwise score zero. Add all scores with equal weight per target. Report distance means among matches separately. Larger positive sums favor the hypothesis.

Use all 1,320 circular offsets of the targets within this vertical test band, holding offsets equal within each page. Combine the independent uniform page shifts by exact convolution for a one-sided upper-tail probability. Also group pages from the same leaf using identical offsets. These are alignment tests, not classifiers of text meaning or paragraph boundaries.

**Sensitivity.** Repeat at offsets 0, 4 and 12, move the crop 60 px farther into the page and remove the 60 px cap by excluding a match whenever either gap exceeds it. These variations check dependence on assumptions. Keep the primary result regardless of the variations.
