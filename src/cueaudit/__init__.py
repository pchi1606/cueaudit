"""cueaudit: a deterministic audit of multiple choice items.

The package reads multiple choice benchmark items (a stem, the
options, and the key) and flags item writing flaws under nine
mechanical rules drawn from the published item writing flaw
taxonomy. It never runs a model and never judges whether a key is
correct. Bank level cue statistics sit alongside the per item
flags.

The statistics are cue measurements, not item quality judgments,
and a flagged item can still be a good item.
"""

from ._core import (
    RULE_IDS,
    AuditReport,
    BankStats,
    FlawFlag,
    Item,
    ItemResult,
    audit_items,
    bank_statistics,
    load_items,
    normalise,
)

__version__ = "0.1.3"

__all__ = [
    "RULE_IDS",
    "AuditReport",
    "BankStats",
    "FlawFlag",
    "Item",
    "ItemResult",
    "audit_items",
    "bank_statistics",
    "load_items",
    "normalise",
]
