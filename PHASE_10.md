# Where the shapes from 57v appear again

[Search the scans](atlas/search.html) · [See the original ring](atlas/rings.html) · [All 17 shapes side by side](data/v10/isolated/contact.png) · [Counts by scan](data/v10/trails/coverage.csv)

**The clearest recurring pair is a small loop followed by a crossed loop with a tail, positions 1 and 2.** Two different visual methods agreed on 140 such pairs on the 23 check pages. About 74 would be expected if the local marks were randomly reordered. A longer candidate on folio 23v resembles positions 17, 1, 2 and 3. Its first mark is ambiguous. No reliable recurrence of all 17 emerged.

These are visual positions on the ring. We do not know how many distinct signs they represent, whether they have a reading direction, or what they mean. The work uses the manuscript's scans and its local inventory. No outside alphabet or proposed reading was used.

## The most repeatable pair

![Four versions of positions 1 and 2 on S115 beside a candidate on S200](data/v10/trails/pair.png)

In the [viewer](atlas/search.html), choose **1 → 2 · Both methods**. The first example is on S200 at x 937, y 277. Turn off the boxes to see the extended stroke on the right. Use the arrows to step through all 140. The source examples are individually centered, so judge spacing in the candidate scan.

I used S004–183 except the source to select the most frequent excess pair and triple among the 34 ways of starting and moving around the ring. I [recorded those choices](data/v10/trails/design.md) before scoring S184–206 for this test. Earlier studies had already seen those pages. Within each short horizontal chain, I held fixed the counts of every label and unclassified region. I compared neighboring counts to their exact expectation and 9,999 random reorderings within chains. The last column adjusts for the pair and triple.

| Test on S184–206 | Found | Expected | Adjusted upper tail |
| --- | ---: | ---: | ---: |
| 1 → 2 | 266 | 192.62 | 0.0002 |
| 1 → 2 → 3 | 10 | 8.26 | 0.6546 |
| 1 → 2, both methods agree | 140 | 73.56 | 0.0002 |
| 1 → 2 → 3, both methods agree | 6 | 2.74 | 0.1128 |

The last two rows are follow-up checks on the same pixels. They use a second measure of stroke directions on 10,385 boxes originally assigned to positions 1–3. Only 545 of 1,438 original position 2 assignments agreed with that measure. Three of the 1,438 yielded no usable stroke score. This is an important source of uncertainty. The pair exceeded its expectation on **22 of 23** pages under the agreement rule. The reverse pair also occurred, 253 times in the first test and 86 under agreement. This comparison supports local adjacency. It cannot determine which way to read the text or whether the two shapes form one written unit.

## The most interesting longer candidate

![Ring crops of 17, 1, 2 and 3 with a matching area on folio 23v](data/v10/trails/S047.png)

On [S047, folio 23v](data/scans/S047.jpg), look to the left and slightly below the blue flower, around x 616–699 and y 579–610. The boxes trace the end of one reference pass and the beginning of the next. **Both pixel shape and stroke direction ranked the four requested positions first on these same boxes.** They share the segmentation.

There are three reasons to keep the finding provisional.

1. The gaps measure 10, 1 and 3 pixels. The first mark may belong to a preceding group. A separate arc and small stroke sit above it. If we include those strokes in one larger box, position 17 drops from first to sixth, with similarity falling from 0.905 to 0.533. The scan leaves that boundary uncertain. Two stricter contrast thresholds also cause position 2 to miss the acceptance rule.
2. All five orders of four distinct positions that score at least as highly share positions 1, 2 and 3 in some arrangement. Four contain the consecutive triple 1 → 2 → 3. If we already require that triple to remain together in either direction, the chance of attaining the four-position score under shuffled cycles rises to 0.269.
3. Some marks resemble many different positions. After subtracting each target's and each reference position's average tendency to match, the best four-position example moves to S146. Shuffled cycles do as well or better in 86.4% of trials with the plus-one correction.

The original search found just two other four-position candidates passing every cutoff, [S096](data/scans/S096.jpg) at (846, 326) for 15 → 16 → 17 → 1 and [S185](data/scans/S185.jpg) at (1077, 1183) for 1 → 2 → 3 → 4. The stroke method agreed with only one of four assignments on S096 and two on S185.

## How much was searched?

The [inventory](data/manifest.json) has 213 JPEG scans. The horizontal detector processed all 213, masking a 60-pixel margin on either side of the reference radius on S115. It extracted 255,010 candidate ink regions. The tests below use 252,602 regions on the **204 other content scans**, excluding S115 entirely and eight non-content views. Foldout details can show the same physical material twice. Counts refer to detections in scans, never to a census of distinct handwritten signs.

The search compared each candidate to the four examples for each position. It linked regions into 92,312 horizontal chains including singletons. For each length, it tested all 17 starts in both directions against every window. “Retained” requires every region to favor the requested position and clear both cutoffs. The best mean similarity uses every window, including poor individual matches.

| Length | Windows | Retained | Best mean | Shuffled median | Adjusted upper tail |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 160,290 | 3,399 | 0.955 | 0.941 | 1 |
| 3 | 120,371 | 176 | 0.945 | 0.899 | 0.096 |
| 4 | 96,429 | 3 | 0.915 | 0.869 | 0.012 |
| 5 | 79,453 | 0 | 0.865 | 0.845 | 0.384 |
| 6 | 66,357 | 0 | 0.853 | 0.828 | 0.144 |
| 17 | 10,773 | 0 | 0.731 | 0.741 | 1 |

Each of 499 shuffled reference orders received the same maximum search, with a plus-one correction and adjustment across six lengths. I also enumerated all competitive orders for lengths 2–4 and computed their exact chance of appearing in a uniformly shuffled cycle in either direction. For length four, this gives 0.00284 before and **0.0170 after** the six-length adjustment. This answers a narrower question than whether the same signs were deliberately repeated. The sensitivity checks above explain why the result depends on the scoring rule. No correction covers every exploratory method used across the project.

The viewer searches any sequence of 1–17 positions among the 65,382 retained regions. A skipped or weak region breaks a match. For the original consecutive queries, “Closest by average” shows the top example from each of up to six different scans even if some positions failed. Filtering by scan in that mode narrows this shortlist. The viewer numbers start at one. A zero in a saved candidate's label array denotes an unclassified region.

## Other ways of finding the marks

- [Curved writing](V10_CIRCLES.md) covered 58 paths in 34 diagrams on 16 other scans. Neither a full cycle nor an eight-patch run survived both the length adjustment and the checks for commonly matched shapes.
- [The three other rings on S115](data/v10/trails/followup.json) produced no convincing full repeat (p = 0.539). An eight-patch candidate on the inner band at radius 296 looked unusually close (p = 0.002). Only four of the eight individual winners agreed with their assigned positions. Correcting for generic similarity raised the search tail to 0.828. Automatic cuts can divide one shape into two.
- [Isolated marks](V10_ISOLATED.md) were searched on all 212 non-source scans. The seventh mark in the left margin of [S138](data/v10/isolated/S138.png) resembles position 7. The nine marks together lack dependable evidence of the same order.
- [The transcription audit](V10_AUDIT.md) found that the old word boxes cover just 24 of the 68 source centers. This makes matching their recorded strings unreliable. The new stroke-direction method recovered 54 of 68 source positions when each row was withheld in turn.

## Reproduce and inspect

The main comparison fits each component to a common square while preserving its proportions, blurs the ink and scores cosine similarity to each normalized four-example average. A score of 0.795506 or higher (rounded threshold) and a lead of 0.04 over the next-best position qualified. The cutoff is the lower quartile of correctly matched examples in a source-only check. After tuning on that ring the method recovered 46 of 68 positions. Of 34 above both cutoffs, 30 were correct. It placed none of the four held-out examples of position 2 first. Performance on other pages is unknown. Drawings, broken strokes, curved text, faint ink and joined forms all limit coverage.

[Every retained region](data/v10/trails/regions.csv) · [Primary results](data/v10/trails/results.json) · [Follow-up checks](data/v10/trails/followup.json) · [Search program](src/trails_v10.py) · [Follow-up program](src/check_shapes_v10.py)

Run from the project root with NumPy, SciPy and Pillow. Keep the atlas and data directories together for offline viewing.

```sh
python3 -B src/reference_audit_v10.py
python3 -B src/isolated_v10.py
python3 -B src/circles_v10.py
python3 -B src/trails_v10.py
python3 -B src/check_shapes_v10.py
python3 -B -m unittest tests.test_reference_audit_v10 tests.test_isolated_v10 tests.test_circles_v10 tests.test_trails_v10
```
