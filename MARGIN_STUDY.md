# How the margin stars change color

[Inspect the 324 marks](atlas/margins.html) · [Coordinates and visual labels](data/v8/margins.txt) · [All measurements](data/v8/results.json) · [Test design](data/v8/experiment.md)

**The strongest rule is about order on a page.** On each of 23 marked pages, the observed sequence changes color as often as possible if we hold its two end colors and its color totals fixed. Sixteen pages alternate perfectly. Seven have repeats. The rule tolerates those repeats for a specific reason that can be checked by eye.

A useful way to see it is to look for a counterexample. Find a page with **two reds together** somewhere and **two non-reds together** anywhere else on that same page. No page in the visual census has both. The evidence supports a local convention for arranging marks. The words, intended use, authorship and origin remain open.

## Start with the hardest page

Open [S194, folio 108r](data/scans/S194.jpg). Read the left margin from top to bottom. These two rows show the scan details in that order, from left to right. The colored underline records the visual label.

![S194 has five red marks and eleven others.](data/v8/sequence-S194.png)

![S197 alternates throughout its nineteen marks.](data/v8/sequence-S197.png)

[S197](data/scans/S197.jpg) alternates throughout. S194 has 11 non-red stars and five red ones. The last mark is red, so it has only one neighbor. Each of the other four red marks has two. Even a perfect rearrangement of the interior could only give nine color changes. That is exactly what appears.

**Try hiding one color.** If the marks immediately above and below agree, guess the opposite. Among 278 interior marks, this rule makes 253 guesses and gets 251 right. It skips 25 mixed neighborhoods. Both errors are on S194, at mark 5 near (149, 511) and mark 14 near (140, 1396), the middle of each run of three non-red marks. This is a descriptive check on the same pages used to notice the pattern. An overlap between these neighborhoods makes the guesses dependent.

## What was counted

I inspected the left margins on S184–S207, checked the opposite edges for adjacent leaves, and recorded approximate centers in the [native JPEG scans](data/scans/). The program located all 24 JPEG streams byte for byte, in order, inside [2002046.pdf](2002046.pdf). The output records the PDF and scan hashes and each stream’s byte offset. No external alphabet, language model, historical attribution or prior token labels enter these measurements.

- S184–S206 contain **324 candidate marks**, 163 visibly red and 161 other. S207 has no comparable margin sequence. The count refers to visible marks. One mark per text unit is an untested assumption.
- The unusually small [S190](data/scans/S190.jpg) mark at (132, 329) is included. Excluding it gives 323 marks, 285 changes among 300 pairs, and 17 perfectly alternating pages. All 23 still reach their conditional maximum.
- On [S203](data/scans/S203.jpg) three marks appear beyond a curved page edge. I excluded them as belonging to a different leaf. The top mark on [S188](data/scans/S188.jpg) is included even though its placement is unusual.
- This is one visual census, made with the surrounding marks visible. Position, faint paint, edge damage and expectations could influence labels. The color checks below share the manually chosen centers. They cannot detect an omitted star.

### Searching for missed marks without color

A second pass searched for compact ink clusters in grayscale, with no coordinates supplied to the detector. It scanned a fixed strip of each page (45 ≤ x < 500 and 70 ≤ y < 1750). I explored contrast settings on these scans, so this is a check for omissions on the same material.

Of 1,967 peaks, at least one fell within 16 pixels of **312 of the 324** visual marks. I reviewed 76 extra peaks, chosen because they were within 60 pixels horizontally of the interpolated margin or had an unusually strong response (at least 0.30). The patches showed writing, page edges, damage and parts of already counted marks. I found no convincing additional star among those 76. In the viewer, open **Contact sheet** and expand **Grayscale check** to see the candidates.

All 12 missed marks were in the non-red class. This bias matters because an automated count alone could exaggerate the proportion of red marks. The selected review leaves many low-scoring peaks away from the estimated margin unchecked, and the detector could miss faint marks in the first place.

## Testing alternatives

| Scope | Color changes | Interpretation |
| --- | ---: | --- |
| Adjacent marks on the same page | 285 / 301 (94.7%) | Strong tendency to alternate |
| Joins in scan order | 11 / 22 (50.0%) | The pattern often stops at page edges |
| Joins excluding the foliation gap after S195 | 11 / 21 (52.4%) | Removing the gap leaves the contrast intact |

Eighteen pages begin with red and seventeen end with red. These preferences matter. The 22 joins are few and share pages. They cannot establish the original binding order or prove that someone restarted a count at every page.

**Reordering experiment.** All distinct arrangements preserving each page’s two color totals are given equal weight. With independent arrangements across pages the expected number of changes is 159.63. The exact upper-tail probability of at least 285 is approximately 2.25 × 10⁻⁶². Fix both endpoints on every page as well and the expectation becomes 160.25, with an upper tail of 1.56 × 10⁻⁵⁹. The calculation counts arrangements by dynamic programming, then combines their distributions with integer arithmetic. These numbers describe narrow random-order models chosen after inspection. A simple alternating decoration would also defeat both models. They give no probability that any interpretation of the writing is true.

**Why the maximum works.** A change uses one neighbor connection of each color. Count two connections for every interior mark and one for each endpoint. Whichever color has fewer connections limits the total possible changes. If that color never touches itself, every one of its connections changes color and the bound is reached. This is equivalent to the counterexample test above. The alternation rate, the maximum and the hidden-color exercise are three views of the same pattern.

### Can pixels recover the effect?

At each recorded center, take the 90th percentile of red minus green in a 17 × 17 square and subtract the median of red minus green in a 51 × 51 square. Call the mark red if this excess reaches the indicated threshold. The program does this without using adjacent labels. Thresholds are sensitivity checks on the same images.

| Color rule | Red | Agreements with visual census | Changes out of 301 | Perfect pages | Pages at conditional maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Visual | 163 | — | 285 | 16 | 23 |
| Pixel cutoff 10 | 178 | 303 / 324 | 251 | 10 | 23 |
| Pixel cutoff 12 | 166 | 313 / 324 | 268 | 13 | 22 |
| Pixel cutoff 15 | 152 | 311 / 324 | 262 | 12 | 21 |

The high change rate persists. The claim that **every** page reaches its maximum depends on classification. For instance, dark filled centers on [S200](data/scans/S200.jpg) can have little excess red. The viewer lets you change the rule without moving any mark.

### A lead in the exceptions

[S184](data/scans/S184.jpg) and [S194](data/scans/S194.jpg) account for **11 of the 16** same-color adjacencies. They are also the two pages where red extends farthest into the arms by one measurement. In an annulus from 12 to under 24 pixels around each visually red center, the share of pixels with red excess of at least 15 averages 14.69% and 12.53%, respectively. [S186](data/scans/S186.jpg) follows at 6.38%. Every other page is below 1.2%.

The connection between color spread and repeats was noticed after inspection. Both pages also have more non-red marks, already forcing repeats. Size, wear and intensity affect the annulus. A difference in painting practice is plausible. Inferring a distinct subject or author from it would go beyond these observations.

## A test that failed on new pages

Can the writing locate a mark with the left margin entirely hidden? I tried several scores on S184–S197, then [fixed the procedure](data/v8/experiment.md) before computing it on S198–S206. The last nine pages had already been seen during the visual survey. Only the score calculation was held back.

The score combines changes in ink density and long vertical strokes in the central and right parts of a page. For each eligible interior mark it ranks the actual height against positions 32 pixels above and below. A win requires beating both. For the baseline, shift all targets on each page together through all 1,320 possible vertical offsets, wrapping within the test interval. This preserves their relative spacing on a circle. The comparison is a choice among three given heights, a simpler task than finding marks anywhere.

| Pages | Wins | Shifted expectation | Upper-tail probability |
| --- | ---: | ---: | ---: |
| S184–S197, used to choose the score | 85 / 176 | 61.17 | Omitted after selection |
| S198–S206, reserved for checking | **34 / 96** | **33.56** | **0.5004** |

Shifting both sides of each leaf together gives 0.5007. The combined score failed to generalize. Central ink alone gave 44 / 96 against 33.09 expected, nominal p = 0.0179. It was one of three diagnostic components. Multiplying by three gives 0.0536, so that result stays exploratory. Changes in line spacing or page curvature could also matter.

Two further comparisons used equal weight per page and two-sided page sign flips. The next mark was on average 1.45 pixels closer after red than after other marks (adjusted p = 1.00). The writing score averaged 0.48 units lower at red marks (adjusted p = 0.31). These comparisons assume that either color orientation could occur on each page, a simplification given the endpoint preferences. The two measurements give no clear evidence that red marks designate longer or visibly different passages.

## What changed from Phase 7

The original comparison in [the saved results](data/v8/results.json) under `previous` refers to Git revision `90291b5`. That version produced 365 segments, including 344 flagged as starred and 21 unstarred, with 23 red flags. It assigned the 365 provenance labels by cycling through four names and wrote three all-white figures. Those labels and figures cannot establish links to other sections.

The [revised Phase 7 program](src/star_recipe_canon_v7.py) has since changed. Its local output has 346 entries, 327 flagged as starred and 117 flagged red. Its three figures contain visible content. Rerunning the Phase 8 script updates the `previous` comparison from whichever Phase 7 files are present. The 324 visually chosen centers and the color-order calculation are independent of that comparison. The two inventories use different inclusion and color rules. Their disagreement remains unresolved.

## A way to challenge this result

The most useful independent check would be a second mark inventory made with colors hidden, followed by classification of shuffled, isolated patches without page identities. Record uncertainties before restoring page order. A single well-supported page containing both kinds of same-color pair would overturn the universal claim while leaving the overall tendency measurable. To test meaning, a separate inventory of text boundaries made without seeing the margin would give a better target than the earlier segments.

## Reproduce

From the project root, using Python with NumPy, SciPy and Pillow installed, run the commands below. The first rebuilds the measurements and the offline viewer’s data. The second verifies the calculations against small exhaustive cases and the local scans.

```sh
python3 -B src/margin_study_v8.py
python3 -B -m unittest discover -s tests -p 'test_margin_study_v8.py'
```

[Study code](src/margin_study_v8.py) · [Tests](tests/test_margin_study_v8.py) · [Offline viewer](atlas/margins.html)
