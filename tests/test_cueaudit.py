"""Test suite for the cueaudit package.

The suite covers one firing and one quiet case per rule, the
degenerate cases named in the build plan, every loader branch, and
the clean control of 50 hand verified clean items shipped as a
fixture, on which the audit must raise no flag at all.
"""

import json
from pathlib import Path

import pytest

from cueaudit import (
    Item,
    audit_items,
    bank_statistics,
    load_items,
)

FIXTURES = Path(__file__).parent / "fixtures"


def flags_of(item, rules=None):
    report = audit_items([item], rules=rules)
    return [flag.rule_id for flag in report.results[0].flags]


# ------------------------------------------------------------------
# One firing and one quiet case per rule.
# ------------------------------------------------------------------


def test_r1_fires_and_quiet():
    loud = Item("t", "What is the capital of France?",
                ("The city of Paris, seat of the national government "
                 "of the whole land", "A port city", "A hill town",
                 "A border city"), 0)
    assert "R1" in flags_of(loud)
    quiet = Item("t", "What is the capital of France?",
                 ("Paris", "London", "Berlin", "Madrid"), 0)
    assert "R1" not in flags_of(quiet)


def test_r2_fires_and_quiet():
    loud = Item("t", "Pick a colour.", ("Red", "Blue", " red ", "Green"), 0)
    assert "R2" in flags_of(loud)
    quiet = Item("t", "Pick a colour.", ("Red", "Blue", "Green"), 0)
    assert "R2" not in flags_of(quiet)


def test_r3_fires_and_touching_is_quiet():
    loud = Item("t", "Which band overlaps another?",
                ("10–30", "20–40", "50–60", "85.5"), 1)
    assert "R3" in flags_of(loud)
    quiet = Item("t", "Which band is the third?",
                 ("10–20", "20–30", "30–40", "60.5"), 2)
    assert "R3" not in flags_of(quiet)


def test_r4_fires_and_quiet():
    loud = Item("t", "Which of these is a metal?",
                ("Iron", "Wood", "All of the above", "Glass"), 0)
    assert "R4" in flags_of(loud)
    quiet = Item("t", "Which of these is a metal?",
                 ("Iron", "Wood", "Stone", "Glass"), 0)
    assert "R4" not in flags_of(quiet)


def test_r5_fires_and_quiet():
    loud = Item("t", "Which of the following is not a fruit?",
                ("A carrot", "An apple", "A grape", "A peach"), 0)
    assert "R5" in flags_of(loud)
    quiet = Item("t", "Which of the following is a fruit?",
                 ("An apple", "A carrot", "A grape", "A peach"), 0)
    assert "R5" not in flags_of(quiet)


def test_r6_fires_and_quiet():
    loud = Item("t", "Which statement about sound is correct?",
                ("Sound travels through air as a wave",
                 "Sound always travels in a straight line",
                 "Sound moves through water"), 0)
    assert "R6" in flags_of(loud)
    key_holds = Item("t", "Which statement is correct?",
                     ("Sound always travels as a wave",
                      "Sound never moves through water",
                      "Sound moves through air"), 0)
    assert "R6" not in flags_of(key_holds)


def test_r7_fires_and_quiet():
    loud = Item("t", "A cartographer draws maps of coastlines. "
                     "What does a cartographer produce?",
                ("Maps drawn by a trained cartographer",
                 "Charts of ocean temperatures at depth",
                 "Lists of mountain heights in the alps"), 0)
    assert "R7" in flags_of(loud)
    quiet = Item("t", "What does a cartographer produce?",
                 ("Maps of coastlines", "Charts of oceans",
                  "Lists of mountains"), 0)
    assert "R7" not in flags_of(quiet)


def test_r8_fires_and_quiet():
    loud = Item("t", "Which animal lives in the sea?",
                ("Cod", "A very large whale shark specimen",
                 "A small coastal crab"), 1)
    assert "R8" in flags_of(loud)
    quiet = Item("t", "Which animal lives in the sea?",
                 ("Trout", "Haddock", "Plaice"), 0)
    assert "R8" not in flags_of(quiet)


def test_r9_fires_and_quiet():
    loud = Item("t", "Which of these values is the largest?",
                ("1,200", "1,500", "twelve", "9,900"), 3)
    assert "R9" in flags_of(loud)
    symbol_only = Item("t", "Which sign means addition?",
                       ("42", "+", "17"), 0)
    assert "R9" not in flags_of(symbol_only)


# ------------------------------------------------------------------
# Degenerate cases.
# ------------------------------------------------------------------


def test_two_option_item():
    item = Item("t", "Is the sky blue?", ("Yes it is", "No it is not"), 0)
    report = audit_items([item])
    assert report.n_items == 1


def test_equal_length_options_raise_no_length_flags():
    item = Item("t", "Pick a city.", ("Oslo", "Lima", "Rome", "Bern"), 0)
    got = flags_of(item)
    assert "R1" not in got and "R8" not in got


def test_empty_audit():
    report = audit_items([])
    assert report.n_items == 0
    assert report.results == ()
    assert report.counts == {}


def test_bank_stats_on_one_equal_length_item():
    item = Item("t", "Pick a city.", ("Oslo", "Lima", "Rome", "Bern"), 0)
    stats = bank_statistics([item])
    assert stats.n_items == 1
    assert stats.key_position_spread is None
    assert stats.longest_option_key_rate is None
    assert stats.longest_option_edge is None


def test_bank_stats_empty():
    stats = bank_statistics([])
    assert stats.n_items == 0
    assert stats.key_position_shares == ()
    assert stats.duplicate_option_share == 0.0


def test_unknown_rule_id_raises():
    item = Item("t", "A stem?", ("One", "Two"), 0)
    with pytest.raises(ValueError):
        audit_items([item], rules=["R99"])


def test_rule_subset_runs():
    item = Item("t", "Which is not a fruit?",
                ("A carrot", "An apple", "A grape", "A peach"), 0)
    assert flags_of(item, rules=["R5"]) == ["R5"]
    assert flags_of(item, rules=["R1"]) == []


# ------------------------------------------------------------------
# The option count bound at direct construction.
# ------------------------------------------------------------------


def test_item_construction_rejects_fewer_than_two_options():
    with pytest.raises(ValueError) as excinfo:
        Item("t", "A stem?", ("Only one",), 0)
    assert "2 to 6 options" in str(excinfo.value)
    with pytest.raises(ValueError):
        Item("t", "A stem?", (), 0)


def test_item_construction_rejects_more_than_six_options():
    options = ("One", "Two", "Three", "Four", "Five", "Six", "Seven")
    with pytest.raises(ValueError) as excinfo:
        Item("t", "A stem?", options, 0)
    assert "2 to 6 options" in str(excinfo.value)


def test_item_construction_accepts_the_bound_edges():
    two = Item("t", "A stem?", ("One", "Two"), 1)
    assert len(two.options) == 2
    six = Item("t", "A stem?", ("1", "2", "3", "4", "5", "6"), 5)
    assert len(six.options) == 6


def test_audit_path_raises_the_named_error_not_a_crash():
    # Building the item list for an audit is itself the step that
    # raises, with the error naming the bound, so an out of bound
    # item never reaches a rule.
    with pytest.raises(ValueError) as excinfo:
        audit_items([Item("t", "A stem?", ("Only one",), 0)])
    assert "2 to 6 options" in str(excinfo.value)
    with pytest.raises(ValueError):
        bank_statistics([Item("t", "A stem?", (), 0)])


# ------------------------------------------------------------------
# Loader branches.
# ------------------------------------------------------------------


def test_load_json_with_suffix_inference():
    items = load_items(FIXTURES / "items.json")
    assert [it.item_id for it in items] == ["ex-1", "ex-2"]
    assert items[0].options == ("Paris", "London", "Berlin", "Madrid")


def test_load_jsonl_with_suffix_inference():
    items = load_items(FIXTURES / "items.jsonl")
    assert len(items) == 2 and items[1].key == 1


def test_load_csv_with_suffix_inference():
    items = load_items(FIXTURES / "items.csv")
    assert len(items) == 2
    assert items[0].options == ("Paris", "London", "Berlin", "Madrid")
    assert items[1].options == ("3", "4", "5")


def test_load_with_explicit_format(tmp_path):
    target = tmp_path / "items.data"
    target.write_bytes((FIXTURES / "items.jsonl").read_bytes())
    items = load_items(target, format="jsonl")
    assert len(items) == 2


def test_load_unknown_suffix_raises(tmp_path):
    target = tmp_path / "items.data"
    target.write_text("[]")
    with pytest.raises(ValueError):
        load_items(target)


@pytest.mark.parametrize(
    "name", ["bad_few.json", "bad_many.json", "bad_key.json", "bad_stem.json"]
)
def test_load_validation_failures_name_the_record(name):
    with pytest.raises(ValueError) as excinfo:
        load_items(FIXTURES / name)
    assert "record 1" in str(excinfo.value)


def test_load_malformed_line_names_the_line():
    with pytest.raises(ValueError) as excinfo:
        load_items(FIXTURES / "bad_line.jsonl")
    assert "line 2" in str(excinfo.value)


# ------------------------------------------------------------------
# The worked example shipped with the package.
# ------------------------------------------------------------------


def render_worked_example(items):
    """Render an audit and its bank statistics in the plain text
    form the README prints for the worked example."""
    report = audit_items(items)
    lines = []
    for result in report.results:
        if not result.flags:
            lines.append(f"{result.item_id}: no flags")
        for flag in result.flags:
            lines.append(
                f"{result.item_id}: {flag.rule_id} ({flag.severity}) "
                f"{flag.detail}"
            )
    counts = ", ".join(
        f"{rule} {report.counts[rule]}" for rule in sorted(report.counts)
    )
    lines.append(f"Counts: {counts}")
    for stratum in sorted(report.stratum_counts):
        inner = ", ".join(
            f"{rule} {report.stratum_counts[stratum][rule]}"
            for rule in sorted(report.stratum_counts[stratum])
        )
        lines.append(f"Stratum {stratum}: {inner}")
    stats = bank_statistics(items)
    lines.append(f"Bank items: {stats.n_items}")
    lines.append(f"Mean options per item: {stats.n_options_mean}")
    shares = ", ".join(str(s) for s in stats.key_position_shares)
    lines.append(f"Key position shares: {shares}")
    lines.append(f"Key position spread: {stats.key_position_spread}")
    lines.append(f"Unique longest items: {stats.unique_longest_items}")
    lines.append(f"Longest option key rate: {stats.longest_option_key_rate}")
    lines.append(f"Longest option edge: {stats.longest_option_edge}")
    lines.append(f"Duplicate option items: {stats.duplicate_option_items}")
    lines.append(f"Duplicate option share: {stats.duplicate_option_share}")
    return "\n".join(lines) + "\n"


def test_worked_example_output_is_reproduced():
    items = load_items(FIXTURES / "worked_example.json")
    expected = (FIXTURES / "worked_example_expected.txt").read_text()
    assert render_worked_example(items) == expected


def test_worked_example_output_is_printed_in_the_readme():
    items = load_items(FIXTURES / "worked_example.json")
    readme = (FIXTURES.parent.parent / "README.md").read_text()
    assert render_worked_example(items) in readme


# ------------------------------------------------------------------
# The clean control.
# ------------------------------------------------------------------


def test_clean_control_has_zero_flags():
    raw = json.loads((FIXTURES / "clean50.json").read_text())
    items = [
        Item(r["item_id"], r["stem"], tuple(r["options"]), r["key"])
        for r in raw
    ]
    assert len(items) == 50
    report = audit_items(items)
    assert report.counts == {}
