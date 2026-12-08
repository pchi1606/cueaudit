# cueaudit

cueaudit audits multiple choice benchmark items for item writing
flaws. It reads only the stem, the options, and the key of each
item, and flags flaws under nine mechanical rules drawn from the
published item writing flaw taxonomy. It runs before any model is
queried. It never runs a model, never calls a network, and never
judges whether a key is correct.

Try it in the browser first: a live demo is at
https://huggingface.co/spaces/prabhuranga/cueaudit. Paste an
item and see the flags the rules raise on it. Nothing you paste
there is stored.

## What it takes in and what it returns

An item is a record with an item id, a stem, an ordered set of 2 to
6 options, and the key given as the integer position of the correct
option, counting from 0. Items load from JSON, JSONL, or CSV files with the
load_items function, or are built directly as Item records.

A JSON or JSONL record carries four fields: item_id (a string),
stem (a string), options (a list of 2 to 6 strings), and key (the
integer position of the correct option, counting from 0). A JSON
file holds a list of records; a JSONL file holds one record on
each line. A CSV file carries a header row naming the columns
item_id, stem, and key, and one column per option named option_1
through option_6, of which the file need carry only as many as
its widest item needs; a missing or empty option cell is dropped
wherever it sits in the row, and the remaining cells, in column
order, are the options. A record that fails validation raises
ValueError naming the record position.

audit_items returns a report holding one result per item. Each
result carries the flags the rules raised on that item. A flag
names its rule, its severity (the word cue for a flag that points
at a guessing advantage, the word structural for a flag that points
at the form of the item), and a plain sentence naming the measured
values behind the flag. The report also holds the flag counts per
rule, and the same counts split by stratum: an item sits in the
numeric_heavy stratum when at least half of its options are numeric
only, and in the text stratum otherwise.

bank_statistics returns the bank level cue statistics: the mean
option count, the share of keys at each option position and the
spread of those shares, the count of items with a unique longest
option and the rate at which the key is that longest option with
its edge over chance, and the count and share of items holding
duplicate options. Chance, in the edge, is the rate expected if
the key were placed uniformly at random among the options of
each item with a unique longest option: one over the number of
options of that item, averaged over those items. Two definition
details govern the position figures: the share at a position is
taken over the items that have that many or more options, and
the spread compares only positions present in at least 10 items.

## The nine rules

All nine rules are deterministic on normalised text. Normalisation
is Unicode NFC, case folding, whitespace collapsed to single
spaces, and surrounding quotation marks removed. Length means the
character count after normalisation.

- R1, key length cue. The key option is the unique longest option
  and its length is at least 1.25 times the mean length of the
  other options.
- R2, duplicate options. Two or more options in one item are equal
  after normalisation.
- R3, overlapping ranges. Two options parse as numeric ranges and
  the ranges share more than a single endpoint value. A range is
  two numbers joined by the word to, an en dash, or a hyphen.
  Ranges that only touch at one endpoint do not fire this rule.
- R4, all or none of the above. An option equals one of those two
  phrases after normalisation.
- R5, negative stem. The stem contains one of the whole words not,
  except, or never. This flag is a prompt to read the stem, and the
  package says so wherever the rule is described.
- R6, absolute terms. A non key option contains one of the whole
  words always, never, all, or none, and the key option contains
  none of them.
- R7, stem echo. A content word of the stem (length 5 or more, and
  not in the frozen stopword list the package ships) appears in
  exactly one option, and that option is the key. The list ships
  in the package as the file stopwords.txt.
- R8, length spread. The longest option in the item is at least
  twice the length of the shortest option.
- R9, mixed option form. The options mix numeric only options with
  options containing letters. An option that is neither completes
  neither side of the mix.

## Where cueaudit sits

Response based item analysis already exists: the CTT package on
CRAN is the named example, and it reports how options performed
once students or models have answered. Flaw detection research
systems also exist: SAQUET and BenchMarkerUI both detect item
writing flaws, and both use model judges to do it. cueaudit covers
the ground before either of those: the item text alone, read by
fixed rules, at the moment a bank is written or audited, with no
responses collected and no model in the loop.

## Limits

- The validated scope is items whose options are text. An item
  sits in the numeric_heavy stratum when at least half of its
  options match the numeric form alone: digits, with commas and
  one decimal point allowed, and one leading minus sign. Options
  written as code, as percentages, or as fractions do not match
  that form, so items built from such options are placed in the
  text stratum. Items in the numeric_heavy stratum are reported
  apart, and the flaw reading for that stratum is the measured
  result for that stratum, not the headline reading for text
  items.
- The statistics are cue measurements, not item quality
  judgments, and a flagged item can still be a good item.
- Rule R5 flags a word, not a fault: a negative stem can be the
  right way to write an item, and the flag only asks a reader to
  check the negation emphasis.
- The rules are written for English text. Where a rule reads
  whole words, a word is a run of the ASCII letters and digits,
  so a letter outside that set, such as an accented letter, ends
  a word at that character, and the absolute term list and the
  stopword list are English lists.
- The package reads item text only. It says nothing about whether
  a key is right, whether an item is hard, or whether a bank is
  fair.

## Install

cueaudit has no runtime dependency beyond the standard library.
It is built and tested on Python 3.12, and the package metadata
declares support for Python 3.11 and 3.12.

    pip install cueaudit

## Worked example

The bank below holds 12 constructed items: one firing case for
each rule, and three items that draw no flag. The same bank ships
with the source distribution at tests/fixtures/worked_example.json.
Keys are stated as positions, counting from 0.

- we-01. Stem: What is the capital of France? Options: Paris,
  London, Berlin, Madrid. Key position 0.
- we-02. Stem: Which city is the capital of France? Options:
  Paris, the seat of the French government; A port city on the
  channel; A town in the green hills; A city near the border. Key
  position 0.
- we-03. Stem: Which of these is a primary colour? Options: Red,
  Blue, Red, Green. Key position 0.
- we-04. Stem: Which band holds the value 25? Options: 10 to 30,
  20 to 40, 50 to 60, 70 to 80. Key position 0.
- we-05. Stem: Which of these is a metal? Options: Iron plate,
  Wooden plank, Glass panel, All of the above. Key position 0.
- we-06. Stem: Which of the following is not a fruit? Options: A
  carrot, An apple, A grape, A peach. Key position 0.
- we-07. Stem: Which statement about sound is correct? Options:
  Sound travels through air as a wave; Sound always travels in a
  straight line; Sound moves through water; Sound fades with
  distance. Key position 0.
- we-08. Stem: A cartographer draws maps of coastlines. What does
  a cartographer produce? Options: Maps drawn by a trained
  cartographer; Charts of ocean temperatures at depth; Lists of
  mountain heights in the alps; Tables of river lengths by region.
  Key position 0.
- we-09. Stem: Which animal lives in the sea? Options: Cod; A
  very large whale shark specimen; A small coastal crab; A young
  harbour seal. Key position 2.
- we-10. Stem: Which of these values is the largest? Options: 42,
  17, 99, six. Key position 2.
- we-11. Stem: Which value is twice ten? Options: 10, 20, 30, 40.
  Key position 1.
- we-12. Stem: Which bird cannot fly? Options: A swift in flight;
  An ostrich; A sparrow of hedges; A grey heron. Key position 1.

The audit and the bank statistics for this bank, exactly as the
package prints them:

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

Two readings worth noting. Item we-05 draws two flags, because the
all or none of the above option also carries an absolute term, and
flags are independent per rule by design. Item we-12 draws no flag
even though its longest option is not the key: a long distractor on
its own breaks no rule in the set.

## Sources for the rule set

The rules are narrowed from the item writing flaw taxonomy of
Haladyna, Downing, and Rodriguez (2002), A review of
multiple-choice item-writing guidelines for classroom assessment,
Applied Measurement in Education 15(3), and from the flaw list of
Tarrant, Knierim, Hayes, and Ware (2006), The frequency of item
writing flaws in multiple-choice questions used in high stakes
nursing assessments, Nurse Education in Practice 6(6). A 2026
study in the Journal of Educational Evaluation for Health
Professions measured flaws of the same family in machine generated
medical items. Full citations sit in CITATION.cff.

## Licence

MIT. See the licence expression in the package metadata.

## Releasing

Releases are published from GitHub with trusted publishing. Each release carries provenance attestations that link the published files back to the source and the build. The next version will be the first release published this way.
