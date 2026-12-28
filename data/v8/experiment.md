# Margin experiment design

Recorded after the visual census and an exploratory comparison of several text scores on S184–S197, before computing the text score on S198–S206. All margins and some whole scans have been seen. The last nine pages are a computational check within this document. This is exploratory work, with no claim to independent replication or blind annotation.

## Color order

Count changes between successive marks from top to bottom per page. Compare to all reorderings of that page's colors, first with totals fixed, then with both endpoints fixed as well. Compare with the page joins in scan order and flag gaps in the supplied foliation. Repeat with an optical rule independent of the visual red flags. Use the 90th percentile of red minus green in the 17 px center square minus the median in the 51 px square, with cutoffs 10, 12 and 15. Count the tiny S190 mark, also report without it. The color and spacing analyses use the whole census and are descriptive or exploratory.

## Can the interior of the page locate a margin mark?

Use only image columns from 37% to 88% of page width. Take interior marks, excluding the first and last on each page, at heights from 180 through 1499 pixels. Compare the score at each observed height with its two neighbors 32 px above and below. A win must be strictly greater than both. The score was selected on S184–S197 and combines three differences in standardized traces. For position y use vertical strokes (y+16 minus y−20), right ink (y+24 minus y−24) and central ink (y+24 minus y−12), summed with equal weights. Use 49 px local grayscale mean minus 25, four-column horizontal tolerance, over 90% ink in a 23 px vertical window, and Gaussian smoothing with sigma 5. Central columns stop at 70% of page width. Normalize each trace over rows 150 through 1549.

Primary check on S198–S206 only. Compare total wins to a circular shift of all target heights together within each page on the 1,320-pixel interval, independently per page. Calculate the exact upper tail over all combinations by convolution. Report each feature separately for diagnosis. An above-baseline result would support alignment with writing layout, without proving exact starts, the number of entries or their meaning.

## Is the color linked to the writing?

Compare red against other marks on two measures, distance to next mark and the above text score. Average within-page contrasts equally over pages. Use a two-sided sign flip of each page's contrast to preserve the within-page pattern, and double the two p-values to account for both comparisons. This assumes exchangeability of color orientation across pages, a simplification given page-edge preferences. No interpretation of a null result as proof of equivalence.
