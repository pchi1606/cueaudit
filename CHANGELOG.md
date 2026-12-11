# Changelog

## 0.1.4, 2026-12-10

Maintenance release. No rule definition changed. The README now
points to the live demo and shows a screenshot from it, so the
package page carries the current demo link. CITATION.cff now
names version 0.1.4. README
claims about scope, inputs, sources, and provenance were
corrected.

## 0.1.1, 2026-12-04

Maintenance release. No rule definition changed. The key bound is
now enforced on items built directly in code, not only on items
loaded from a file: an item whose key names no option in the item
is refused when the item is built. Stopword loading now splits
the stopword file on any whitespace run, so a file saved with
different line endings loads to the same stopword set. Quotation
and apostrophe handling now follows the pinned rule set exactly:
the quotation marks removed during normalisation are the six
pinned characters, and a curly apostrophe folds to a plain
apostrophe before the stopword check, so a word written with
either apostrophe form matches the same stopword entry. The
README wording is corrected in two places: the stratum rule, and
the limit that the package reads English text.

## 0.1.0, 2026-11-27

First release. Nine deterministic rules for item writing flaws over
the stem, the options, and the key of multiple choice items, with
loaders for JSON, JSONL, and CSV files, per item flags with plain
language detail sentences, flag counts split by stratum, and bank
level cue statistics. Standard library only at runtime.
