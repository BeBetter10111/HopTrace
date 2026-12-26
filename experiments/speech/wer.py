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


def prepare_reference(segments: list[Segment]) -> tuple[list[str], list[tuple[float, float]]]:
    reference = []
    excluded = []
    for segment in segments:
        if segment.text.casefold() == '[không rõ]':
            if excluded and segment.start <= excluded[-1][1]:
                start, end = excluded[-1]
                excluded[-1] = (start, max(end, segment.end))
            else:
                excluded.append((segment.start, segment.end))
        elif '[không rõ]' in segment.text.casefold():
            raise ValueError('Put each unclear interval on its own timed row before scoring.')
        else:
            reference.extend(words(segment.text))
    if not reference:
        raise ValueError('The reference contains no scorable words.')
    for segment in segments:
        if segment.text.casefold() != '[không rõ]' and any(
            segment.start < end and segment.end > start for start, end in excluded
        ):
            raise ValueError('An unclear interval overlaps a scored row. Split the rows first.')
    return reference, excluded


def hypothesis_text(transcript: dict, excluded: list[tuple[float, float]]) -> str:
    if not isinstance(transcript.get('text'), str) or not isinstance(transcript.get('tokens'), list):
        raise ValueError('Expected a Soniox transcript containing text and tokens.')
    if not excluded:
        return transcript['text']
    pieces = []
    for token in transcript['tokens']:
        text = token['text']
        if not text.strip():
            pieces.append(text)
            continue
        midpoint = (token['start_ms'] + token['end_ms']) / 2000
        if any(start <= midpoint < end for start, end in excluded):
            pieces.append(' ')
        else:
            pieces.append(text)
    return ''.join(pieces)


def score(segments: list[Segment], transcript: dict) -> dict:
    reference, excluded = prepare_reference(segments)
    hypothesis = words(hypothesis_text(transcript, excluded))
    errors = distance(reference, hypothesis)
    return {
        'reference_words': len(reference),
        'hypothesis_words': len(hypothesis),
        'edit_count': errors,
        'wer_percent': round(100 * errors / len(reference), 4),
        'excluded_seconds': round(sum(end - start for start, end in excluded), 3),
        'wer_at_most_20_percent': errors * 5 <= len(reference),
    }
