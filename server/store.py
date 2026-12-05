"""In-memory store for uploaded tables (recent files only)."""
from __future__ import annotations

import uuid
from collections import OrderedDict
from dataclasses import dataclass

import pandas as pd

from materialfit.notes import InputError

MAX_ENTRIES = 60  # two full sets of 30 specimens


@dataclass
class Entry:
    df: pd.DataFrame
    name: str
    is_sample: bool


_entries: "OrderedDict[str, Entry]" = OrderedDict()


def put(df: pd.DataFrame, name: str, is_sample: bool) -> str:
    file_id = uuid.uuid4().hex
    _entries[file_id] = Entry(df, name, is_sample)
    while len(_entries) > MAX_ENTRIES:
        _entries.popitem(last=False)
    return file_id


def get(file_id: str) -> Entry:
    try:
        _entries.move_to_end(file_id)  # in use: evict others first
        return _entries[file_id]
    except KeyError:
        raise InputError("Dosya bulunamadı, tekrar yükle.", "file") from None
