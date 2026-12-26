"""Offline evaluation of the Session 2 TSV against a Soniox transcript."""

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


SAMPLE_SECONDS = 3600
HEADER = [
    'Bắt đầu (giây)', 'Kết thúc (giây)', 'Người nói', 'Lời nói', 'Ghi chú', 'Đã kiểm tra',
]


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    speaker: str
    text: str
    reviewed: bool


def read_reference(path: Path) -> list[Segment]:
    segments = []
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.reader(source, delimiter='\t')
        if next(reader, None) != HEADER:
            raise ValueError('Expected the Session 2 TSV export.')
        for line, row in enumerate(reader, 2):
            if len(row) != len(HEADER):
                raise ValueError(f'Invalid column count on line {line}.')
            start, end = map(float, row[:2])
            if not 0 <= start < end <= SAMPLE_SECONDS:
                raise ValueError(f'Invalid time range on line {line}.')
            if segments and start < segments[-1].start:
                raise ValueError(f'Out-of-order segment on line {line}.')
            if row[5] not in ('Có', 'Chưa') or not row[3].strip():
                raise ValueError(f'Check the text and review status on line {line}.')
            # Session 2 exports protect spreadsheet cells that start with a formula sign.
            text = re.sub(r"^'(?=\s*[=+@-])", '', row[3].strip())
            segments.append(Segment(start, end, row[2].strip(), text, row[5] == 'Có'))
    if not segments:
        raise ValueError('The reference is empty.')
    return segments


def words(text: str) -> list[str]:
    normalized = unicodedata.normalize('NFC', text.casefold())
    return re.findall(r'[^\W_]+', normalized)


def distance(reference: list[str], hypothesis: list[str]) -> int:
    """Exact Levenshtein distance with one row of working memory."""
    if reference == hypothesis:
        return 0
    if len(hypothesis) > len(reference):
        reference, hypothesis = hypothesis, reference
    previous = list(range(len(hypothesis) + 1))
    for i, expected in enumerate(reference, 1):
        current = [i]
        for j, actual in enumerate(hypothesis, 1):
            if expected == actual:
                current.append(previous[j - 1])
            else:
                current.append(1 + min(previous[j - 1], previous[j], current[-1]))
        previous = current
    return previous[-1]
