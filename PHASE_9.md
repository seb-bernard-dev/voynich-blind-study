# Folio 57v repeats a sequence. What else survives a check against the scans?

[Compare the four runs](atlas/rings.html) · [Inspect spacing around stars](data/v9/rows/index.html) · [Review suspect word boxes](data/v9/memory/flagged_tokens.csv) · [Audit diagram labels](data/v9/diagrams/coordinate_audit.csv)

The strongest lead is on [scan S115](data/scans/S115.jpg), in the second band from the outside. **Counting groups of strokes gives a closer match than turning the page through a fixed angle.** In one visual division of the band into 68 groups, the same forms recur every 17 positions. Each horizontal strip below shows one consecutive run of the same physical ring. The four rows are separate stretches of ink.

![The four runs lined up by counting 17 positions. The highlighted column shows a large looped form.](data/v9/rings/ring-order.png)

Look down columns 1, 3, 6 and 14. Then compare the alignment below, where the first row stays fixed and the others follow the nearest group to each exact quarter turn. Some targets land on the same group twice. The large loop in column 14 of row D has slipped to the left.

![The same ring sampled by rigid quarter turns, with the first row fixed.](data/v9/rings/ring-angle.png)

The evidence supports an ordered visual cycle. It does not identify a sound, a letter value, a count of distinct letters, a language or a message. A sequence of signs used for reference, a cyclical list and a copied decorative sequence could all produce a pattern like this.

## Where might the circle begin?

There is a conspicuous gap near the upper left. Measured clockwise from the top of the scan, the largest center spacing in the marked sequence straddles **304°**. It is twice the median spacing. A faint dividing stroke and a small round form on one side are useful landmarks in the [original](data/scans/S115.jpg). I placed the viewer's first column just clockwise of the gap for comparison.

A second check used ink density alone. The longest low-ink runs in the four bands, from outside to inside, were centered near **87.5°, 304.1°, 298.2° and 292.1°**. The latter three cluster in the upper left. The outer band's largest gap is elsewhere. These numbers use the same approximate center for all rings and are sensitive to curvature, fading and ruling. They do not establish a common starting line.

The repeated sequence itself cannot decide where to start. Moving the first position around the circle leaves the interval scores unchanged. Reversing the direction also gives the same scores. Clockwise is a display convention here.

## How strong is the repeat?

| Check on S115 | Result |
| --- | --- |
| Compare all 34 distinct circular separations | 34 steps scored 0.635, 17 scored 0.628, the next highest scored 0.490 |
| Match the mark nearest a 90° turn from each of the 68 centers | Mean similarity 0.527. Only 23 of 68 choices agree with counting 17 steps |
| Physical span of a 17-step jump | 78.3° to 103.4°, averaging 5.2° away from a quarter turn |
| Hold row A fixed and cycle B, C and D through every relative start | The displayed alignment ranked first alone among 4,913 combinations. All six row pairs also favored zero offset |
| Hide one row's position labels and match its individual shapes to the other three rows | The intended column ranked first for 38 of 68 groups and in the top three for 50 of 68 |
| Change center, radius or contrast settings in eight variants | 17 and 34 remained the top two separations in every variant |

The 38/68 result matters. A repeated sequence is easier to recognize than individual handwritten forms. Column 14 is particularly distinctive. Some faint shapes could represent multiple marks or parts of a single mark.

### What depends on human judgment?

I selected S115 after seeing the drawings and marked [68 candidate centers](data/v9/rings/centers.txt) with the full ring visible. Human grouping can favor a repetition that already looks plausible. The individual images in the viewer show surrounding ink, including portions of neighbors where they are tightly spaced. For the numerical comparison, each group stops at the midpoints to its neighbors.

I also tried 35 combinations of smoothing and minimum peak separation on the same ring without supplying the centers or a target count. The detector returned **65–77 groups**. Only two settings gave exactly 68. One of those ranked 34 and 17 first and second, the other favored 18. Across 32 of 35 settings, the strongest separation was within one group of a quarter or a half of that setting’s count. These settings reuse the same pixels. That is an exploratory sensitivity check. The fourfold resemblance is more secure than an exact tally of indivisible symbols.

### Measurement details

The [program](src/ring_order_v9.py) reads S115 directly. Its JPEG bytes occur at offset 63,345,481 in [the local PDF](2002046.pdf). It uses the existing center estimate (916, 772), a radius of 486 pixels and 3,072 angular samples. It subtracts local brightness, suppresses long ruling strokes, centers each group on its ink mass, smooths the centered image and compares normalized pixel arrays by cosine similarity. Each interval score averages across the circle. The 34-step score counts each opposite pair twice, leaving its mean unchanged.

Two random-order comparisons shuffled the groups singly and in contiguous blocks of four. Each of 9,999 trials per comparison searched all 34 separations. In each comparison, zero trial maxima reached even the observed 17-step score. With a plus-one correction the upper-tail estimate is 0.0001. These tests condition on the manual division and the selected ring. They do not correct for choosing this example after inspection or exclude other structured ways of making a design.

For the gap check, a column was treated as low ink if fewer than three pixels in the central 32-pixel strip exceeded 22 grayscale levels of local contrast. Changing the threshold to two or four pixels kept the second band's peak between 303.6° and 306.1°. See the [full score tables](data/v9/rings/results.json).

## Does that sequence appear in another circular inscription?

I chose [S129](data/scans/S129.jpg) for a separate check and [recorded the search](data/v9/rings/transfer_design.md) before scoring it. I averaged the four image signatures at each of the 17 positions. The search compared this ordered row to two text bands using eight automatic groupings per band, every starting position and both directions. Each shuffled order of the reference received the same search.

| Target | Candidate runs | Best match | Median best match after shuffling | Upper tail |
| --- | ---: | ---: | ---: | ---: |
| Source band on S115 | 1,264 | 0.744 | 0.548 | 0.0002 |
| Two bands on S129 | 2,824 | 0.524 | 0.527 | 0.6704 |

The search recognized its own source, which reuses pixels. **It found no evidence of the same consecutive sequence on S129.** The comparison holds the reference cut fixed, permits no omissions and can split or join groups incorrectly. It cannot exclude individual shared forms or different uses of the same signs. [Search code](src/ring_transfer_v9.py) · [Full results](data/v9/rings/transfer.json)

## Three other approaches

### 1. Can spacing explain the margin stars?

On all nine pages reserved for the new spacing check, a detected row near a star had more space above it on average than below. In 95 matched cases, center-to-center gaps averaged **34.84 pixels above and 32.21 below**. Allowing both sides of a leaf to shift together gave a one-sided probability of 0.00208 under the shift model.

A larger gap above alone was a poor locator. Only 64 of 185 rows meeting that condition matched one of the tested marks. The [earlier test](MARGIN_STUDY.md) that tried to locate stars using ink density and vertical strokes still failed. This new measurement asks what is different near a known mark. The check pages had already been used for other studies.

[Read the controls and exceptions](V9_ROWS.md) · [Inspect each row](data/v9/rows/index.html)

### 2. Can we reconnect separated pieces of writing?

Using only symbol frequencies, a pairing rule matched left and right pieces of recorded fragments in **56.15% of 1,633 comparisons**, against a 50% baseline. The result weakened to 52.47% in an earlier extraction. Ordering adjacent fragments vertically failed at 46.84% in 174 comparisons. These measurements concern the transcription and the layout. Shared appearance and segmentation could both contribute.

A more consequential finding concerns the apparent first words. On S184–S206, **186 recorded word boxes contain the centers of 182 margin stars**. Every one of these boxes is first in its fragment. Treating those records as ordinary words can create a false pattern of passage openings.

| Recorded v4 label | Original first positions | After omitting flagged boxes | After omitting affected fragments |
| --- | ---: | ---: | ---: |
| `a` | 60 | 60 | 58 |
| `t` | 45 | 18 | 18 |
| `gt` | 21 | 0 | 0 |
| `quccd` | 15 | 16 | 15 |
| `kg` | 13 | 0 | 0 |
| `ak` | 11 | 0 | 0 |
| All labels | 1,342 | 1,341 | 1,156 |

The table counts fragment starts only. For example, `gt` occurs 22 times in this section, of which 21 are first and cover stars. The remaining occurrence is elsewhere in a fragment. With flagged boxes omitted, the next available token becomes first. One fragment becomes empty. Both exclusions are sensitivity checks. A box may contain useful writing as well as a star, so the source records are preserved.

[Full analysis](V9_MEMORY.md) · [All 186 IDs](data/v9/memory/flagged_tokens.csv) · [Counts and comparisons](data/v9/memory/results.json)

### 3. Do illustration labels point to their neighboring paragraphs?

**309 of 1,079** proposed labels have at least 80% of their area inside one recorded word box. Two pairs use exactly the same rectangle. Counting both appearances as independent evidence risks finding a match with the very same ink.

A fresh search used 106 isolated inscription candidates and 16 separate body strips on six scans. The paragraph beneath a drawing had no reliable advantage over other paragraphs on that scan. Original forms matched better than reflected forms, but grouping related scans by leaf weakened that result. No specific word-to-object assignment passed this check.

[Visual examples and controls](V9_DIAGRAMS.md) · [All 1,079 label coordinates](data/v9/diagrams/coordinate_audit.csv)

## What remains open?

The four runs give us repeated examples of how the same position can look when drawn several times. That makes S115 a useful benchmark for the manuscript’s automatic transcription. A proposed reading would need a separate check linking forms to meanings. The S129 search and the illustration comparisons supplied no such link.

## Reproduce the studies

From the project root with NumPy, Pillow and SciPy installed, run the local analyses and the focused test suite. The ring viewer and row inspector work from local files with the atlas and data directories together.

```sh
python3 -B src/ring_order_v9.py
python3 -B src/ring_transfer_v9.py
python3 -B src/row_geometry_v9.py
python3 -B src/sequence_memory_v9.py
python3 -B src/diagram_links_v9.py
python3 -B -m unittest discover -s tests -p 'test_*_v9.py'
```
