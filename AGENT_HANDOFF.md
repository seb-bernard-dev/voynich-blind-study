# Manuscript research handoff · Phases 8–10

Start with [the Phase 10 report](PHASE_10.md) and [the offline shape search](atlas/search.html). No chat history is needed. These studies use the local manuscript and compare visual patterns. **No verified translation, reading direction, origin or 17-letter alphabet has been established.** Keep hypotheses separate from measurements and check earlier interpretations against the scans.

## What to inspect first

1. On [S115, folio 57v](data/scans/S115.jpg), 68 manually marked stroke groups on the second ring align in four runs of 17. Automatic counts ranged from 65 to 77. The fourfold pattern is stronger evidence than the exact count. The cut after the widest gap and clockwise direction are display choices. [Compare the four runs](atlas/rings.html) · [Marked positions](data/v9/rings/centers.txt) · [Phase 9](PHASE_9.md).
2. In the search viewer select **1 → 2 · Both methods**. Two methods agreed on 140 pairs across S184–206, compared with 73.56 expected from reordering marks within each horizontal chain. The methods share the same segmented pixels. The triple 1 → 2 → 3 did not reliably recur in this check. [Numerical follow-up](data/v10/trails/followup.json) · [Example on S200](data/v10/trails/pair.png).
3. Inspect [the S047 candidate](data/v10/trails/S047.png) with the overlay off. The apparent 17 → 1 → 2 → 3 match depends on whether the arc above the first box belongs to it. Including that arc and a small stroke drops position 17 from first to sixth. The full 17-position order never beat shuffled orders reliably on other scans. [Search design](data/v10/trails/design.md) · [Raw comparisons](data/v10/trails/results.json).
4. The [transcription audit](V10_AUDIT.md) explains why older word strings are unreliable for the ring. See also [curved inscriptions](V10_CIRCLES.md), [isolated marks](V10_ISOLATED.md), [overlapping diagram labels](V9_DIAGRAMS.md), [affected fragment openings](V9_MEMORY.md) and [row spacing](V9_ROWS.md).

## Files and conventions

- Keep `atlas/`, `data/`, `src/` and `tests/` together. Open the HTML files directly after extracting the portable copy into its own folder. The archive covers these studies and their inputs. It omits unrelated project files and Git history.
- [Inventory](data/manifest.json) maps scan IDs to folios. Use the relative path `data/scans/S047.jpg` for S047. Some older metadata contains absolute paths from the original machine. There are 213 JPEGs. The main horizontal comparison excludes eight non-content views and the entire reference scan, leaving 204 target scans. Some foldout views overlap.
- [Coverage](data/v10/trails/coverage.csv) lists counts per scan. [Retained boxes](data/v10/trails/regions.csv) use pixel x, y from the top left, followed by width and height. Restrict to `in_main_test=1` to reproduce the viewer. Consecutive matches require the same scan and trail and consecutive original indices. Gaps in the index break a match. Labels 1–17 are positions. A zero in the nearest-example JSON means the assignment failed a cutoff.
- [Phase 8](MARGIN_STUDY.md) and [the margin viewer](atlas/margins.html) use 324 visually selected centers. Revised Phase 7 reports 327 starred entries. The historical `previous` field in the Phase 8 results reflects the earlier 344 flags at revision `90291b5`. Rerunning with the revised inputs changes that comparison. The original Phase 8 color-order results are unaffected. Preserve the saved version if comparing revisions.

## Verify a working copy

The offline viewers need only a browser. The analyses were checked with Python 3.13.3, NumPy 2.5.3, SciPy 1.18.1 and Pillow 12.1.1. Run these checks from the project root. The focused suites contain 11, 24 and 28 tests respectively.

```sh
python3 -B -m unittest discover -s tests -p 'test_*_v8.py'
python3 -B -m unittest discover -s tests -p 'test_*_v9.py'
python3 -B -m unittest tests.test_reference_audit_v10 tests.test_isolated_v10 tests.test_circles_v10 tests.test_trails_v10
```

For a rebuild, use the commands at the ends of [Phase 8](MARGIN_STUDY.md), [Phase 9](PHASE_9.md) and [Phase 10](PHASE_10.md) in that order. The scripts rewrite generated files. The marked centers, design notes and browser screenshots are retained separately. The portable copy also keeps the original Phase 7 comparison inputs in `history/90291b5/`. The wider Observatory build and its separate integration tests are outside this research handoff. The portable copy includes a SHA-256 inventory for checking the initial files with `shasum -a 256 -c SHA256SUMS`.

## Most useful next check

Test the boundaries of the apparent 1 → 2 pair. Mix shuffled, unlabeled crops of the pair with reversed pairs and similar shapes. Have a reviewer mark joined or split strokes without seeing predicted labels. Then compare agreement after restoring scan positions. Document failures as well as matches. The 23 check pages have already been examined and should be described as reused data in future analyses.
