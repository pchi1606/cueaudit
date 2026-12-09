# cueaudit

Audit multiple choice benchmark items for item writing flaws. It reads only the stem, the options, and the key of each item, and flags flaws under nine mechanical rules drawn from the published item writing flaw taxonomy. It runs before any model is queried. It never runs a model, never calls a network, and never judges whether a key is correct.

![cueaudit demo](https://raw.githubusercontent.com/pchi1606/cueaudit/main/docs/images/cueaudit-demo.png)

- GitHub: https://github.com/pchi1606/cueaudit
- Demo: https://huggingface.co/spaces/prabhuranga/cueaudit
- PyPI: https://pypi.org/project/cueaudit/

## What it does

An item is a record with an item id, a stem, an ordered set of 2 to 6 options, and the key given as the integer position of the correct option, counting from 0. Items load from JSON, JSONL, or CSV files, or are built directly as Item records.

audit_items returns a report with one result per item. Each result carries the flags the rules raised on that item. A flag names its rule and its severity. Severity is cue when a flag shows a guessing advantage. It is structural when a flag shows a problem with how the item is built. Each flag also includes a short sentence that gives the measured values. The report also counts flags for each rule. It splits the counts into two groups. An item is in the numeric heavy group when at least half its options are only numbers. All other items are in the text group.

bank_statistics returns the bank level cue statistics. It reports the mean option count, the share of keys at each option position, and the spread of those shares. It also reports the count of items with a unique longest option, how often the key is the longest option and how far that rate is above chance, and the count and share of items holding duplicate options.

The rules are based on the flaw lists of Haladyna, Downing, and Rodriguez (2002) and of Tarrant, Knierim, Hayes, and Ware (2006). Full citations sit in CITATION.cff.

Limits: the validated scope is items whose options are text. The statistics are cue measurements, not item quality judgments. A flagged item can still be a good item. Rule R5 flags a word, not a fault: a negative stem can be the right way to write an item. The rules are written for English text. The package reads item text only. It says nothing about whether an item is hard, or whether a bank is fair.

## Main features

- Nine deterministic rules (R1 to R9): key length cue, duplicate options, overlapping ranges, all or none of the above, negative stem, absolute terms, stem echo (a word from the stem that shows up only in the key), length spread, mixed option form (number options mixed with word options)
- Severity on every flag: cue or structural, with a plain sentence giving the measured values
- Bank level statistics: key position shares and spread, longest option key rate with its edge over chance, duplicate option share
- Stratum split on every count: numeric heavy items apart from text items
- Loaders for JSON, JSONL, and CSV; items can also be built directly
- Standard library only; no runtime dependencies

## Installation

```bash
pip install cueaudit
```

Requires Python 3.11 or 3.12.

## Usage

```python
from cueaudit import Item, audit_items

items = [
    Item("ex-1", "Which of these is a primary colour?",
         ("Red", "Blue", "Red", "Green"), 0),
]
report = audit_items(items)
for result in report.results:
    for flag in result.flags:
        print(result.item_id, flag.rule_id, flag.severity, flag.detail)
```

```
ex-1 R2 structural Options 1 and 3 are identical after normalisation: 'red'.
```

A worked bank of 12 constructed items, one firing case for each rule and three items that draw no flag, ships with the source distribution at tests/fixtures/worked_example.json. Its full printed output is:

```
we-01: no flags
we-02: R1 (cue) The key option is the longest option at 40 characters, which is 1.64 times the mean length of the other options at 24.3 characters.
we-03: R2 (structural) Options 1 and 3 are identical after normalisation: 'red'.
we-04: R3 (structural) The ranges '10 to 30' and '20 to 40' overlap beyond a shared endpoint.
we-05: R4 (structural) Option 4 is 'all of the above', an all or none of the above option.
we-05: R6 (cue) Option 4 contains the absolute term 'all', and the key option contains none of the absolute terms.
we-06: R5 (structural) The stem contains the word 'not'; the stem needs a reader check for negation emphasis.
we-07: R6 (cue) Option 2 contains the absolute term 'always', and the key option contains none of the absolute terms.
we-08: R7 (cue) The stem words 'cartographer' appear in the key option and in no other option.
we-09: R8 (cue) The longest option is 33 characters and the shortest is 3 characters, a spread of 11.00 times.
we-10: R9 (structural) The item mixes 3 numeric only options with 1 option containing letters.
we-11: no flags
we-12: no flags
Counts: R1 1, R2 1, R3 1, R4 1, R5 1, R6 2, R7 1, R8 1, R9 1
Stratum numeric_heavy: R9 1
Stratum text: R1 1, R2 1, R3 1, R4 1, R5 1, R6 2, R7 1, R8 1
Bank items: 12
Mean options per item: 4.0
Key position shares: 0.6666666666666666, 0.16666666666666666, 0.16666666666666666, 0.0
Key position spread: 0.6666666666666666
Unique longest items: 7
Longest option key rate: 0.14285714285714285
Longest option edge: -0.10714285714285715
Duplicate option items: 1
Duplicate option share: 0.08333333333333333
```

## Links

- GitHub: https://github.com/pchi1606/cueaudit
- Demo: https://huggingface.co/spaces/prabhuranga/cueaudit
- PyPI: https://pypi.org/project/cueaudit/

## License

MIT. See the license expression in the package metadata.

## Releasing

Releases are published straight from GitHub using PyPI trusted publishing. Each release carries provenance attestations that link the published files back to the source and the build. The latest release was published this way.
