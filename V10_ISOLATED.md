# Isolated shapes from the S115 ring

[Contact sheet for all 17 shapes](data/v10/isolated/contact.png) · [Nine S138 margin details](data/v10/isolated/S138.png) · [Results and coordinates](data/v10/isolated/results.json)

**The most interesting visual lead is a pair of tall upright strokes with a loop at the upper right.** The seventh position of the repeated [S115 ring](data/scans/S115.jpg) found its closest isolated match near (140, 752) on [S138](data/scans/S138.jpg). This is one of nine distinct marks in the left margin beside a block of writing. The search used the original images and the 68 previously marked positions on S115. It used no transcription, token boxes, historical names or outside examples.

Those nine marks do not reliably reproduce the order on S115. Even one matching outline could have different uses on the two pages. The numbers here index positions in the earlier ring study and carry no proposed meaning.

## Follow the evidence

The contact sheet shows the top two distinct scans per position at each of two isolation settings. Coordinates are the upper left of the detected box. The enlarged margin study instead reports centers of the inspection windows. Every query has a best result, including queries that returned a poor match.

| S115 position | Scan and upper left (x, y) | Visual inspection |
| --- | --- | --- |
| 7 | [S138](data/scans/S138.jpg) (130, 735) | Two uprights and a loop. The 20 × 33 px component scored 0.691 with 3 px clear. The stricter 6 px border dropped this particular hit. |
| 7 | [S200](data/scans/S200.jpg) (452, 594) | A related upright form within the writing, with a less similar upper join. |
| 3 | [S084](data/scans/S084.jpg) (875, 881) | A compact double loop, the strongest result at the stricter border setting. |
| 9 | [S138](data/scans/S138.jpg) (604, 137) | A more complex joined figure in the first line. It sits in the body of the writing, separate from the margin list. |
| 1 | [S045](data/scans/S045.jpg) (1172, 274) | A small loop. Such forms are widespread. At the 3 px setting, 174 other scans relative to S115 met or exceeded the median source comparison score for this position. |
| 14 | [S138](data/scans/S138.jpg) (1231, 93) | A useful failure. The strict search chose part of the upper-right page number. The elaborate ring shape is poorly represented. |

## Nine marks on S138

![Neighboring scan details and ranked examples from S115](data/v10/isolated/S138.png)

I selected S138 for closer inspection **after** the search. I marked nine 40 × 50 pixel windows by eye and compared the largest centrally weighted ink component in each against the same four-example templates. The first and last marks have unstable assignments. The third is a weak fit despite a stable first choice. For the seventh mark, position 7 ranked first at all three contrast cutoffs.

At cutoff 20, the individual winners in top-to-bottom order were **2, 3, 7, 4, 1, 2, 7, 4, 12**. Forcing one continuous path around the ring picked positions 1 through 9, but only two individual winners agreed with those positions.

To check the order, I scored all 17 starts in both directions by mean similarity, retaining the best of 34. I repeated the full search with 9,999 random permutations of the 17 reference columns. The last column repeats the test with the discovery mark omitted from scoring, keeping its gap in the path.

| Ink cutoff | Best mean | Shuffled median | Fraction at least as good, with plus-one correction | Same test omitting item 7 |
| --- | ---: | ---: | ---: | ---: |
| 13 | 0.364 | 0.320 | 0.0563 | 0.2789 |
| 20 | 0.364 | 0.319 | 0.0511 | 0.2670 |
| 26 | 0.344 | 0.308 | 0.0885 | 0.2253 |

Without item 7, the best path starts at column 14 for every cutoff. These permutations address the choice of direction and start, leaving page selection and inspection decisions uncontrolled. They are exploratory comparisons. The list provides no dependable evidence for a shared consecutive order.

## Coverage and calibration

Across all 213 available JPEG scans, S115 supplied the references and the other 212 supplied candidates. This includes binding views and blank surfaces. In each image, ink had to fall more than 20 grayscale levels below its 31 × 31 local average. The search retained eight-connected components 5–65 pixels wide and 6–60 high, at least 22 pixels in area, filling at most 83% of their box. A clear border requires no other thresholded ink inside the expanded rectangle, including within the original box.

| Required clear border | Retained components | Scans with candidates | Recovered source regions | Correctly ranked among recovered |
| --- | ---: | ---: | ---: | ---: |
| 3 pixels | 14,115 | 209 | 20 / 68 | 16 / 20 |
| 6 pixels | 1,443 | 194 | 16 / 68 | 12 / 16 |

The stricter set is contained in the larger set. Clear space in a thresholded image can still occur between neighboring parts of one written group. An object could also be a decoration, hole, stain or fragment. The search tests approximate upright resemblance only. Large rotations and detached strokes can be missed.

**Two different source checks matter.** Given all 68 preselected regions and hiding one run at a time, the other three runs identify 54 of 68 positions correctly and put 64 of 68 in the top three. The search method was refined on these same images. An earlier, noisier mask and similarity rule recovered just 33 first choices. These figures are internal calibration.

When the detector must first locate a single isolated component in the unwrapped source itself, only 20 of 68 reference rectangles reach an intersection-over-union of 0.5 at the looser setting. That test uses the original mark windows to define target boxes and accounts for the seam of the unrolled ring. Positions 8 through 15 have no recovered boxes at that threshold. Failure to find such a shape elsewhere is weak evidence of absence.

## Comparison details

The program unrolls the ring using the existing [geometry](src/ring_order_v9.py) and [centers](data/v9/rings/centers.txt). It starts after the largest gap, takes midpoint boundaries between groups and gives the tall fourteenth group extra room. It thresholds the source at 13 levels below a 21 × 21 local mean and removes small disconnected flecks. These source windows can contain several pieces.

Each mask is fitted to a 36 × 36 square with its aspect ratio intact. Gaussian smoothing and subtraction of a wider blurred image reduce the influence of solid blobs. The unit-length images are compared by cosine similarity with a penalty for differences in log width and log height. Each source example gets its best view at −9°, 0° or +9°, then the four scores are averaged. The comparison is sensitive to stroke joins, scale and mask choices. Scores are similarities, not probabilities. The saved results include the ten highest-scoring distinct scans per query and setting, plus each candidate’s rank among the 17 shapes.

## Reproduce

Run from the project root with Python, NumPy, SciPy and Pillow.

```sh
python3 -B src/isolated_v10.py
python3 -B -m unittest discover -s tests -p 'test_isolated_v10.py'
```

[Source](src/isolated_v10.py) · [Tests](tests/test_isolated_v10.py)
