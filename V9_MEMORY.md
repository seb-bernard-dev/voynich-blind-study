# Which fragments belong together?

The recorded symbols contain a small clue to which pieces share a row. A separate attempt to recover the order of nearby rows failed. The clearest finding concerns the transcription itself. In the final marked section some labels frequently represent the **stars in the margin**.

[Flagged token IDs](data/v9/memory/flagged_tokens.csv) · [Design recorded before scoring the last section](data/v9/memory/design.md) · [Measurements and trial indices](data/v9/memory/results.json)

## Check the margin before counting words

On **S184–S206 only**, the v3 and v4 corpora contain 10,044 token boxes. Comparing their coordinates with the [visual margin census](data/v8/margins.txt) places 182 of 324 star centers inside a total of **186 distinct token boxes**. All 186 are first in their extracted fragment, accounting for 13.86% of the 1,342 first positions. The overlap covers 110 of 161 non-red stars and 72 of 163 red ones. It can distort both opening-position and color comparisons. The earlier extraction has 188 overlapping boxes, including 186 first positions.

| v4 token label | Occurrences on S184–S206 | Containing a star center |
| --- | ---: | ---: |
| `gt` | 22 | 21 |
| `kg` | 14 | 13 |
| `t` | 114 | 27 |

These examples were selected after inspecting the data. The letters are project labels. The counts above say nothing about their meanings elsewhere. Inspect [S197](data/scans/S197.jpg) at x 268–311, y 244–270 and x 264–310, y 371–401. The boxed marks labeled `gt` and `kg` respectively are the third and fifth stars. On [S184](data/scans/S184.jpg) the box starting at (128, 227) contains the second star and receives label `k` in both versions.

The CSV records the affected IDs, positions, boxes, visual colors and both transcriptions. The test uses unpadded boxes with the right and bottom boundaries excluded. Center overlap is a review flag. A box can also contain writing. A center outside a box does not exclude partial contact. No labels were deleted or changed. Use the flags to repeat analyses with and without affected fragments.

## A controlled pairing task

Use the first six tokens of each eligible paragraph fragment. Split after three. Take two such fragments from the same scan with similar horizontal limits and vertical separation 22–180 pixels. Given the two left pieces and two right pieces, which arrangement places the right pieces with their own left partners?

For each piece, count individual symbol labels across the three tokens. Ignore internal order. Choose the pairing with the larger sum of cosine similarities of the two count vectors. Both choices contain exactly the same four pieces in the same left and right roles. A tie gets half credit. Full inclusion rules and the search that led to this score are in the [design](data/v9/memory/design.md).

I used S004–S183 for exploration and computed the selected scores separately on S184–S206. Only the scoring choices were held out. Earlier transcription models used this manuscript, some later pages had already been seen and the split changes layout style. Neither the fragments nor their token boundaries are independently established lines or words.

| Test on the v3 transcription | Exploration | Held-out section | Adjusted one-sided p |
| --- | ---: | ---: | ---: |
| Match left and right pieces | 56.15% of 2,926 | **56.15% of 1,633** | 0.00684 |
| Order the inner two of four nearby fragments | 56.69% of 396 | **46.84% of 174** | 1.00 |

For the vertical task, A and D are the outside fragments. Compare AB + CD against AC + BD by cosine similarity of within-token three-symbol counts pooled over each fragment. It had 81 wins, one tie and 92 losses in the held-out section. The procedure cannot establish a reading order.

The horizontal task had 916 wins, two ties and 715 losses. Comparisons share fragments. I grouped wins minus losses over both sides of each physical folio and computed the exact upper tail over all 4,096 possible sign assignments of those 12 totals. This assumes independent symmetric signs under no association, which common production conditions could violate. The table doubles each p-value for the two selected tests. Nine leaves had positive totals, two negative and one zero. Dropping any single leaf gives 55.32%–57.07% accuracy.

## What survives other measurements?

These are follow-up checks on the same pages. They are not fresh validation.

| Pairing test | v3 | Revised v4 | Earlier extraction |
| --- | ---: | ---: | ---: |
| Original test | 56.15% | 54.96% | 52.47% |
| Remove trials touching a star center | 58.17% | 56.38% | 53.39% |
| Expand every token box by 32 px before that exclusion | 58.93% | 56.66% | 53.78% |
| Compare only fragments 22–60 px apart | 55.99% | 53.52% | 53.95% |
| Match positions, box sizes and symbol counts more tightly | 55.93% | 56.92% | 52.04% |
| Subtract predicted symbol counts from geometry and length | 55.54% | 52.73% | 53.65% |

The 32-pixel exclusion retains 924 v3 trials, with 544 wins and one tie. Selection changes which rows are tested, so the increase cannot be credited to removing stars alone. The earlier extraction uses its own segmentation. Its 1,683 original trials yield a nominal folio sign-flip p of 0.131. All three versions share images and some processing.

For the tighter matching check each triplet must differ from its counterpart by at most 150 px at each end, 30 px in mean token width, 5 px in mean height and five total symbol labels. This leaves 489 v3 trials. The residual check uses least squares on the exploration scans to predict each symbol count from token x, y, width, height, symbol count, their squares and position within the first six tokens. Comparing v3 triplets using only mean width, mean height or total symbol count gives 49.45%, 51.35% and 49.51% respectively.

The clustering can reflect repeated forms, writing style, local image quality or how the transcription system divided a line. It offers a limited test for rejoining extracted fragments. It does not decide between a meaningful passage, copying behavior or other production processes.

## Reproduce

Run from the project root with Python and NumPy.

```sh
python3 -B src/sequence_memory_v9.py
python3 -B -m unittest discover -s tests -p 'test_sequence_memory_v9.py'
```

[Analysis](src/sequence_memory_v9.py) · [Seven checks](tests/test_sequence_memory_v9.py)
