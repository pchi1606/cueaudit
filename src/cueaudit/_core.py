"""Core implementation of the cueaudit package.

The module is organised in four parts. The first part holds the data
types that cross the public boundary. The second part holds text
normalisation and the small text measures every rule shares. The
third part holds the nine audit rules. The fourth part holds the
bank level statistics and the file loaders.

Every rule is deterministic on normalised text. Normalisation is
Unicode NFC, case folding, runs of whitespace collapsed to one
space, leading and trailing whitespace stripped, and surrounding
quotation marks removed. Length always means the character count
after normalisation.
"""

import csv
import json
import re
import string
import unicodedata
from dataclasses import dataclass, field
from importlib import resources


# ------------------------------------------------------------------
# Part one: the data types.
# ------------------------------------------------------------------


@dataclass(frozen=True)
class Item:
    """One multiple choice item.

    The key is the integer position of the correct option inside
    the options tuple. An item carries 2 to 6 options, and the
    key must be an integer naming one of those options. Both
    bounds are enforced here at construction, so an item built
    directly is held to them exactly as an item built by the
    loaders is, and a construction outside a bound raises
    ValueError naming the bound and the value given.
    """

    item_id: str
    stem: str
    options: tuple
    key: int

    def __post_init__(self):
        """Enforce the option count and key bounds on every construction path."""
        # Store the options as a tuple whatever sequence the caller
        # passed, so the frozen record cannot be mutated later.
        object.__setattr__(self, "options", tuple(self.options))
        # Enforce the option count bound on every construction
        # path, not only on the loader path: the rules divide by
        # counts taken over the other options, so an item outside
        # the bound would otherwise fail inside a rule with an
        # error that names nothing about the item.
        if not 2 <= len(self.options) <= 6:
            raise ValueError(
                f"an item carries 2 to 6 options; "
                f"item '{self.item_id}' carries {len(self.options)}"
            )
        # Enforce the key bound on every construction path too:
        # the rules read the option at the key position, so a key
        # beyond the last option would otherwise fail inside a
        # rule with an error that names nothing about the item,
        # and a negative key would silently read an option from
        # the end of the tuple.
        if not isinstance(self.key, int) or isinstance(self.key, bool):
            raise ValueError(
                f"the key is the integer position of the correct "
                f"option; item '{self.item_id}' carries key "
                f"{self.key!r}"
            )
        if not 0 <= self.key < len(self.options):
            raise ValueError(
                f"the key names one of the options, counting "
                f"from 0; item '{self.item_id}' carries key "
                f"{self.key} over {len(self.options)} options"
            )


@dataclass(frozen=True)
class FlawFlag:
    """One rule firing on one item.

    The severity is the word cue for a flag that points at a guessing
    advantage and the word structural for a flag that points at the
    form of the item itself. The detail is a plain sentence naming
    the measured values behind the flag.
    """

    rule_id: str
    severity: str
    detail: str


@dataclass(frozen=True)
class ItemResult:
    """The flags raised on one item, in rule order."""

    item_id: str
    flags: tuple


@dataclass(frozen=True)
class AuditReport:
    """The result of auditing a list of items.

    The counts mapping holds one entry per rule that fired at least
    once. The stratum counts mapping groups the same counts by
    stratum; an item is numeric heavy when at least half of its
    options are numeric only, and every other item sits in the text
    stratum.
    """

    n_items: int
    results: tuple
    counts: dict = field(default_factory=dict)
    stratum_counts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class BankStats:
    """Bank level cue statistics for a list of items.

    The statistics are cue measurements, not item quality judgments,
    and a flagged item can still be a good item. Fields that need a
    group of items to be defined carry None when that group is
    empty, as their field notes state.
    """

    n_items: int
    n_options_mean: float
    key_position_shares: tuple
    key_position_spread: object
    unique_longest_items: int
    longest_option_key_rate: object
    longest_option_edge: object
    duplicate_option_items: int
    duplicate_option_share: float


# ------------------------------------------------------------------
# Part two: normalisation and shared text measures.
# ------------------------------------------------------------------

_QUOTE_CHARS = "\"'‘’“”"

# The numeric form shared by rules R3 and R9: digits, commas, one
# decimal point, one leading minus sign, and nothing else.
_NUMBER_RE = re.compile(r"^-?[0-9][0-9,]*(\.[0-9]+)?$")

# A range written with a hyphen separator. Each number keeps its own
# leading minus sign, so a range of negative numbers still parses.
_RANGE_HYPHEN_RE = re.compile(
    r"^(-?[0-9][0-9,]*(?:\.[0-9]+)?)-(-?[0-9][0-9,]*(?:\.[0-9]+)?)$"
)

_WORD_RE = re.compile(r"[a-z0-9]+")

_NEGATIVE_STEM_WORDS = ("not", "except", "never")
_ABSOLUTE_WORDS = ("always", "never", "all", "none")
_ABOVE_PHRASES = ("all of the above", "none of the above")


def _load_stopwords():
    """Read the frozen stopword list shipped with the package."""
    text = (
        resources.files("cueaudit")
        .joinpath("stopwords.txt")
        .read_text(encoding="utf-8")
    )
    return frozenset(text.split())


_STOPWORDS = _load_stopwords()


def normalise(text):
    """Return the normalised form of a piece of text.

    The steps, in order: Unicode NFC, case folding, a curly
    apostrophe folded to a straight apostrophe, every run of
    whitespace collapsed to one space, leading and trailing
    whitespace stripped, and surrounding quotation marks removed.
    """
    folded = unicodedata.normalize("NFC", text).casefold()
    folded = folded.replace("’", "'")
    collapsed = " ".join(folded.split())
    return collapsed.strip(_QUOTE_CHARS)


def _is_number(text):
    """True when the normalised text matches the numeric form."""
    return bool(_NUMBER_RE.match(text))


def _number_value(text):
    """The float value of a text in the numeric form."""
    return float(text.replace(",", ""))


def _parse_range(text):
    """Parse a normalised option as a numeric range, or return None.

    A range is exactly two numbers in the numeric form joined by one
    separator: the word to standing alone, an en dash, or a hyphen.
    An option carrying any other character does not parse.
    """
    if " to " in text:
        parts = text.split(" to ")
        if len(parts) == 2 and all(_is_number(p) for p in parts):
            return (_number_value(parts[0]), _number_value(parts[1]))
        return None
    if "–" in text:
        parts = text.split("–")
        if len(parts) == 2 and all(_is_number(p) for p in parts):
            return (_number_value(parts[0]), _number_value(parts[1]))
        return None
    match = _RANGE_HYPHEN_RE.match(text)
    if match:
        return (_number_value(match.group(1)), _number_value(match.group(2)))
    return None


def _whole_words(text):
    """The whole words of a normalised text, as a set.

    A whole word is a maximal run of letters and digits, so a word
    inside a longer token never counts.
    """
    return set(_WORD_RE.findall(text))


def _tokens(text):
    """The tokens of a normalised text under the rule R7 tokenisation.

    The text is split on whitespace and every token is stripped of
    leading and trailing characters in the ASCII punctuation set.
    Tokens are never split internally, so a hyphen or an apostrophe
    inside a token stays part of the token, and the token length
    counts the whole stripped token.
    """
    return [tok.strip(string.punctuation) for tok in text.split()]


def _has_letters(text):
    """True when the normalised text contains at least one letter."""
    return any(ch.isalpha() for ch in text)


def _stratum(norm_options):
    """The stratum of an item from its normalised options."""
    numeric = sum(1 for opt in norm_options if _is_number(opt))
    if numeric * 2 >= len(norm_options):
        return "numeric_heavy"
    return "text"


# ------------------------------------------------------------------
# Part three: the nine rules.
#
# Each rule function takes the item, its normalised stem, and its
# normalised options, and returns a FlawFlag or None. Flags are
# independent per rule: rule R5 reads the stem only and rule R6
# reads the options only, so one word in one field never raises the
# other rule, and an item may carry several flags by design.
# ------------------------------------------------------------------


def _rule_r1(item, stem, opts):
    """R1, key length cue (cue).

    Fires when the key option is the unique longest option and its
    length is at least 1.25 times the mean length of the others.
    """
    lengths = [len(o) for o in opts]
    key_len = lengths[item.key]
    if lengths.count(max(lengths)) != 1 or key_len != max(lengths):
        return None
    others = [ln for i, ln in enumerate(lengths) if i != item.key]
    mean_others = sum(others) / len(others)
    if key_len < 1.25 * mean_others:
        return None
    detail = (
        f"The key option is the longest option at {key_len} characters, "
        f"which is {key_len / mean_others:.2f} times the mean length of "
        f"the other options at {mean_others:.1f} characters."
    )
    return FlawFlag("R1", "cue", detail)


def _rule_r2(item, stem, opts):
    """R2, duplicate options (structural).

    Fires when two or more options are equal after normalisation.
    """
    seen = {}
    for pos, opt in enumerate(opts):
        if opt in seen:
            detail = (
                f"Options {seen[opt] + 1} and {pos + 1} are identical "
                f"after normalisation: '{opt}'."
            )
            return FlawFlag("R2", "structural", detail)
        seen[opt] = pos
    return None


def _rule_r3(item, stem, opts):
    """R3, overlapping ranges (structural).

    Fires when two options parse as numeric ranges and the ranges
    share more than a single endpoint value. Ranges that only touch
    at one endpoint do not fire.
    """
    parsed = [(pos, _parse_range(o)) for pos, o in enumerate(opts)]
    parsed = [(pos, r) for pos, r in parsed if r is not None]
    for i in range(len(parsed)):
        for j in range(i + 1, len(parsed)):
            (a, b) = parsed[i][1]
            (c, d) = parsed[j][1]
            if max(a, c) < min(b, d):
                detail = (
                    f"The ranges '{opts[parsed[i][0]]}' and "
                    f"'{opts[parsed[j][0]]}' overlap beyond a shared "
                    f"endpoint."
                )
                return FlawFlag("R3", "structural", detail)
    return None


def _rule_r4(item, stem, opts):
    """R4, all or none of the above (structural).

    Fires when an option equals one of the two phrases after
    normalisation.
    """
    for pos, opt in enumerate(opts):
        if opt in _ABOVE_PHRASES:
            detail = (
                f"Option {pos + 1} is '{opt}', an all or none of the "
                f"above option."
            )
            return FlawFlag("R4", "structural", detail)
    return None


def _rule_r5(item, stem, opts):
    """R5, negative stem (structural).

    Fires when the stem contains one of the whole words not, except,
    or never. The flag fires on the word alone, in any stem; it is a
    prompt to read the stem, and the detail says so.
    """
    words = _whole_words(stem)
    for word in _NEGATIVE_STEM_WORDS:
        if word in words:
            detail = (
                f"The stem contains the word '{word}'; the stem needs "
                f"a reader check for negation emphasis."
            )
            return FlawFlag("R5", "structural", detail)
    return None


def _rule_r6(item, stem, opts):
    """R6, absolute terms (cue).

    Fires when a non key option contains one of the whole words
    always, never, all, or none, and the key option contains none
    of them.
    """
    if _whole_words(opts[item.key]) & set(_ABSOLUTE_WORDS):
        return None
    for pos, opt in enumerate(opts):
        if pos == item.key:
            continue
        found = _whole_words(opt) & set(_ABSOLUTE_WORDS)
        if found:
            word = sorted(found)[0]
            detail = (
                f"Option {pos + 1} contains the absolute term "
                f"'{word}', and the key option contains none of the "
                f"absolute terms."
            )
            return FlawFlag("R6", "cue", detail)
    return None


def _rule_r7(item, stem, opts):
    """R7, stem echo (cue).

    Fires when a content word of the stem (length 5 or more under
    the tokenisation, and not in the frozen stopword list) appears
    in exactly one option and that option is the key. When several
    content words qualify, the flag fires once and names them.
    """
    stem_words = {
        tok
        for tok in _tokens(stem)
        if len(tok) >= 5 and tok not in _STOPWORDS
    }
    if not stem_words:
        return None
    option_tokens = [set(_tokens(o)) for o in opts]
    qualifying = []
    for word in sorted(stem_words):
        holders = [i for i, toks in enumerate(option_tokens) if word in toks]
        if len(holders) == 1 and holders[0] == item.key:
            qualifying.append(word)
    if not qualifying:
        return None
    names = ", ".join(f"'{w}'" for w in qualifying)
    detail = (
        f"The stem words {names} appear in the key option and in no "
        f"other option."
    )
    return FlawFlag("R7", "cue", detail)


def _rule_r8(item, stem, opts):
    """R8, length spread (cue).

    Fires when the longest option is at least twice the length of
    the shortest option, whatever the key position.
    """
    lengths = [len(o) for o in opts]
    longest, shortest = max(lengths), min(lengths)
    if shortest > 0 and longest >= 2 * shortest:
        detail = (
            f"The longest option is {longest} characters and the "
            f"shortest is {shortest} characters, a spread of "
            f"{longest / shortest:.2f} times."
        )
        return FlawFlag("R8", "cue", detail)
    return None


def _rule_r9(item, stem, opts):
    """R9, mixed option form (structural).

    Fires when the options mix numeric only options with options
    containing letters. An option that is neither numeric only nor
    letter bearing completes neither side of the mix.
    """
    numeric = sum(1 for o in opts if _is_number(o))
    lettered = sum(1 for o in opts if _has_letters(o))
    if numeric >= 1 and lettered >= 1:
        numeric_word = "option" if numeric == 1 else "options"
        lettered_word = "option" if lettered == 1 else "options"
        detail = (
            f"The item mixes {numeric} numeric only {numeric_word} "
            f"with {lettered} {lettered_word} containing letters."
        )
        return FlawFlag("R9", "structural", detail)
    return None


_RULES = {
    "R1": _rule_r1,
    "R2": _rule_r2,
    "R3": _rule_r3,
    "R4": _rule_r4,
    "R5": _rule_r5,
    "R6": _rule_r6,
    "R7": _rule_r7,
    "R8": _rule_r8,
    "R9": _rule_r9,
}

#: The rule ids of the frozen rule set, in order.
RULE_IDS = tuple(_RULES)


def audit_items(items, rules=None):
    """Audit a list of items and return an AuditReport.

    With rules None the full frozen rule set runs. A caller may pass
    a subset of rule ids; an unknown rule id raises ValueError.
    """
    items = list(items)
    if rules is None:
        selected = list(RULE_IDS)
    else:
        selected = list(rules)
        for rule_id in selected:
            if rule_id not in _RULES:
                raise ValueError(f"unknown rule id: {rule_id}")
    results = []
    counts = {}
    stratum_counts = {}
    for item in items:
        stem = normalise(item.stem)
        opts = [normalise(o) for o in item.options]
        flags = []
        for rule_id in selected:
            flag = _RULES[rule_id](item, stem, opts)
            if flag is not None:
                flags.append(flag)
                counts[rule_id] = counts.get(rule_id, 0) + 1
                stratum = _stratum(opts)
                bucket = stratum_counts.setdefault(stratum, {})
                bucket[rule_id] = bucket.get(rule_id, 0) + 1
        results.append(ItemResult(item.item_id, tuple(flags)))
    return AuditReport(len(items), tuple(results), counts, stratum_counts)


# ------------------------------------------------------------------
# Part four: bank statistics and loaders.
# ------------------------------------------------------------------


def bank_statistics(items):
    """Compute the bank level cue statistics for a list of items.

    The key position shares hold one entry per option position up
    to the longest item; the share at a position is taken over the
    items that have that many or more options. The key position
    spread compares only positions present in at least 10 items and
    is None when no position reaches 10 items. The longest option
    key rate and its edge over chance are None when no item has a
    unique longest option.
    """
    items = list(items)
    n = len(items)
    if n == 0:
        return BankStats(0, 0.0, (), None, 0, None, None, 0, 0.0)
    norm = [[normalise(o) for o in item.options] for item in items]
    n_options_mean = sum(len(o) for o in norm) / n
    max_options = max(len(o) for o in norm)
    shares = []
    for pos in range(max_options):
        holders = [it for it in items if len(it.options) > pos]
        hits = sum(1 for it in holders if it.key == pos)
        shares.append(hits / len(holders))
    eligible = [
        shares[pos]
        for pos in range(max_options)
        if sum(1 for it in items if len(it.options) > pos) >= 10
    ]
    spread = (max(eligible) - min(eligible)) if eligible else None
    unique_longest = 0
    key_is_longest = 0
    chance_sum = 0.0
    duplicate_items = 0
    for item, opts in zip(items, norm):
        lengths = [len(o) for o in opts]
        if lengths.count(max(lengths)) == 1:
            unique_longest += 1
            chance_sum += 1.0 / len(opts)
            if lengths[item.key] == max(lengths):
                key_is_longest += 1
        if len(set(opts)) < len(opts):
            duplicate_items += 1
    if unique_longest:
        rate = key_is_longest / unique_longest
        edge = rate - chance_sum / unique_longest
    else:
        rate = None
        edge = None
    return BankStats(
        n,
        n_options_mean,
        tuple(shares),
        spread,
        unique_longest,
        rate,
        edge,
        duplicate_items,
        duplicate_items / n,
    )


def _validate_record(record, where):
    """Build an Item from one raw record, or raise ValueError.

    The error names the record position, given by the caller in the
    where argument, so a bad file can be repaired by hand.
    """
    if not isinstance(record, dict):
        raise ValueError(f"{where}: record is not an object")
    for name in ("item_id", "stem", "options", "key"):
        if name not in record:
            raise ValueError(f"{where}: record is missing '{name}'")
    item_id = record["item_id"]
    stem = record["stem"]
    options = record["options"]
    key = record["key"]
    if not isinstance(item_id, str) or not item_id:
        raise ValueError(f"{where}: item_id is not a non empty string")
    if not isinstance(stem, str) or not stem.strip():
        raise ValueError(f"{where}: stem is empty")
    if not isinstance(options, (list, tuple)) or not all(
        isinstance(o, str) for o in options
    ):
        raise ValueError(f"{where}: options is not a list of strings")
    if len(options) < 2:
        raise ValueError(f"{where}: fewer than 2 options")
    if len(options) > 6:
        raise ValueError(f"{where}: more than 6 options")
    if not isinstance(key, int) or isinstance(key, bool):
        raise ValueError(f"{where}: key is not an integer")
    if key < 0 or key >= len(options):
        raise ValueError(f"{where}: key out of range")
    return Item(item_id, stem, tuple(options), key)


def _load_json(path):
    """Load items from a JSON file holding a list of records."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("top level of a JSON file must be a list of records")
    return [
        _validate_record(record, f"record {i}")
        for i, record in enumerate(data, 1)
    ]


def _load_jsonl(path):
    """Load items from a JSONL file, one record per line."""
    items = []
    with open(path, encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {lineno}: malformed line") from exc
            items.append(_validate_record(record, f"line {lineno}"))
    return items


def _load_csv(path):
    """Load a CSV file under the stated column mapping.

    The header row names the columns item_id, stem, key, and one
    column per option named option_1 through option_6. An empty
    option cell is dropped wherever it sits in the row; the
    remaining option cells, in column order, are the options of
    the item.
    """
    items = []
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("row 1: the CSV file has no header row")
        for name in ("item_id", "stem", "key"):
            if name not in reader.fieldnames:
                raise ValueError(f"row 1: missing column '{name}'")
        for row in reader:
            where = f"row {reader.line_num}"
            options = []
            for col in range(1, 7):
                cell = row.get(f"option_{col}")
                if cell is not None and cell != "":
                    options.append(cell)
            try:
                key = int(row["key"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{where}: key is not an integer") from exc
            record = {
                "item_id": row["item_id"],
                "stem": row["stem"],
                "options": options,
                "key": key,
            }
            items.append(_validate_record(record, where))
    return items


_LOADERS = {"json": _load_json, "jsonl": _load_jsonl, "csv": _load_csv}


def load_items(path, format=None):
    """Load items from a JSON, JSONL, or CSV file.

    The format is inferred from the file suffix when format is
    None. Each record carries an item id, a stem, 2 to 6 options,
    and the key as the integer position of the correct option. A
    record that fails validation raises ValueError naming where
    the record sits in its file: the record number in a JSON
    list, the line number in a JSONL file (blank lines count
    toward the line number), or the row number in a CSV file.
    """
    if format is None:
        name = str(path).lower()
        for suffix in (".jsonl", ".json", ".csv"):
            if name.endswith(suffix):
                format = suffix[1:]
                break
        else:
            raise ValueError(f"cannot infer a format from the name: {path}")
    if format not in _LOADERS:
        raise ValueError(f"unknown format: {format}")
    return _LOADERS[format](path)
