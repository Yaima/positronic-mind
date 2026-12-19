# Lessons

## 2026-12-19: a comparative claim written without checking both numbers

What happened: replacing a stale count in `docs/roadmaps/workspace.md:19-20`, I wrote "the store
has grown past the split's total". The store had 21 requirements; the split had 29. The operator
caught it.

Rule: when prose replaces a number with a comparison ("past", "more than", "doubled"), look up
both sides and write them down before writing the sentence. A pointer to the table is safer
than a comparison; a comparison is still a derived number and goes stale or wrong the same way.
