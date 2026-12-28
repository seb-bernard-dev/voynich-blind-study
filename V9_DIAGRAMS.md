# Do isolated forms recur in the text below the drawings?

**The clearest result is a source problem.** In the older data, 309 of 1,079 proposed diagram labels share at least 80% of their area with a single word box in the corpus. A separate search across disjoint image regions found no reliable preference for the text block beneath the associated illustration band.

## One inscription can appear in two inventories

![Two cases where the old label and corpus word occupy exactly the same rectangle](data/v9/diagrams/duplicate_windows.png)

The two exact matches are L0073 on [S033](data/scans/S033.jpg) and L1057 on [S190](data/scans/S190.jpg). Both are tagged as botanical in the old label inventory. The second sits in running text beside the stars. Both label and word records describe the same physical ink in each example.

The [coordinate audit](data/v9/diagrams/coordinate_audit.csv) compares every earlier label to the word boxes on its own scan. There are 175 whose best intersection divided by the area of the union reaches 70%. That test penalizes large size differences. The 309 count above divides by label area alone. The two counts can overlap. Shared pixels can reflect a deliberate decision to include isolated inscriptions in the corpus. A later analysis must exclude these overlaps before counting independent recurrences.

For six scans I also marked running-text areas manually. Of 115 earlier labels, 57 fell at least 80% inside these areas, 20 fell at least 80% in my isolated lettering boxes and 38 met neither threshold. Of the 57, 34 also passed the single-word coverage test. Examples of other failures include L0905 on S176, which covers part of a painted band. These are samples of the legacy classifications. There was no attempt to label everything on each scan.

## A separate visual test

I chose [S162](data/scans/S162.jpg), [S176](data/scans/S176.jpg), [S177](data/scans/S177.jpg), [S178](data/scans/S178.jpg), [S182](data/scans/S182.jpg) and [S183](data/scans/S183.jpg) for their repeated bands of drawings and horizontal text. After seeing the scans and a sample of earlier patches, I manually selected **106 isolated lettering candidates** and **16 body strips**. I wrote down the [region choices](data/v9/diagrams/regions.txt) and [comparison plan](data/v9/diagrams/design.md) before scoring. The old transcriptions and object names play no role in this search. A candidate can include more or less than a complete word.

Each candidate was searched at original size across every marked strip on its scan. All source and target boxes are disjoint. Within a scan the strips were cropped centrally to equal dimensions to avoid giving longer paragraphs more chances to win. I used local grayscale contrast, slight smoothing and the largest normalized correlation over integer translations. Repeating the same 299 searches with a horizontal reflection of the candidate preserves its size, ink quantity and stroke lengths.

| Comparison | Observed result | One-sided tail | Adjusted for two questions |
| --- | ---: | ---: | ---: |
| Original vs reflected, signs swapped per scan | 0.4940 vs 0.4628 | 0.0156 | 0.0313 |
| Same comparison, signs swapped by numbered leaf | +0.0312 | 0.0625 | 0.1250 |
| Assigned strip vs other strips on the same scan | +0.00355 | 0.2516 | 0.5032 |

All six scans favored the original orientation, consistent with shared directional strokes. **The result weakens when related scans stay together.** S176 and S177 are sides of leaf 99. S182 and S183 are both catalogued as parts of 102v. That leaves only four numbered leaves for this sensitivity check.

For the position test I reassigned entire bands to text strips, preserving each band’s membership and the number of strips per scan. The calculation covers all 6,912 combinations. Each scan gets equal weight, each band equal weight within its scan, and each candidate equal weight within its band. Both tests assume exchangeability under their respective null models. The scans were selected by layout, so this is exploratory evidence.

## What the strongest matches look like

[Inspect the top two matches on each scan](data/v9/diagrams/examples.png) · [Coordinates and scores for every comparison](data/v9/diagrams/results.json)

The highest score, 0.770 for S176.2.1, occurs in block 4, two blocks away from its assigned block. The small looped shapes resemble one another, but the window clips neighboring strokes. S162.1.2 scores 0.737 in its assigned block. Its final descending stroke looks similar while the left end differs. Maximizing over many windows rewards partial coincidences. Neither pair establishes a repeated word or object name.

This test could miss forms that change scale, slope, spacing or shape. It also assumes that a caption relates to the block below. Other relationships and meanings remain unresolved.

## Reproduce

Run from the project root with Python, NumPy, SciPy and Pillow.

```sh
python3 -B src/diagram_links_v9.py
python3 -B -m unittest discover -s tests -p 'test_diagram_links_v9.py'
```

The [program](src/diagram_links_v9.py) rebuilds the audit, score file and both image panels. The [five tests](tests/test_diagram_links_v9.py) check normalized search against a direct calculation, recovery of a known patch, geometry separation, permutation counts and duplicate coordinates.
