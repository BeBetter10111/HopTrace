"""Run the Session 3 experiment without storing private data in the repository."""

import argparse
import csv
import hashlib
import http.client
import json
import os
import re
import uuid
import wave
from pathlib import Path

from soniox import (MODEL, PART_SECONDS, ConnectionFailure, Soniox, SonioxError,
                    merge_parts, parts, sample, upload_audio)
from wer import SAMPLE_SECONDS, read_reference, score


def check(args):
    segments = read_reference(args.reference)
    wav = sample(args.audio)
    audio = upload_audio(wav)
    reviewed = sum(row.reviewed for row in segments)
    return {
        'sample_seconds': SAMPLE_SECONDS,
        'upload_format': 'flac' if audio.startswith(b'fLaC') else 'wav',
        'upload_bytes': len(audio),
        'sample_sha256': hashlib.sha256(wav).hexdigest(),
        'segments': len(segments),
        'reviewed': reviewed,
        'speaker_labels_present': sum(bool(row.speaker) for row in segments),
        'reference_review_complete': reviewed == len(segments),
        'model': MODEL,
        'key_configured': bool(os.environ.get('SONIOX_API_KEY', '').strip()),
    }


def write_private(path: Path, data: dict):
    if path.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Choose an output path outside the repository.')
    with path.open('x', encoding='utf-8') as target:
        json.dump(data, target, ensure_ascii=False, indent=2)
        target.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    inspect = commands.add_parser('check', help='Inspect the local WAV and reference without uploading.')
    inspect.add_argument('audio', type=Path)
    inspect.add_argument('reference', type=Path)
    inspect.set_defaults(run=check)
    args = parser.parse_args()
    try:
        print(json.dumps(args.run(args), indent=2))
    except (KeyError, TypeError, AttributeError, json.JSONDecodeError, csv.Error, wave.Error, EOFError):
        parser.exit(1, 'Invalid or incomplete input or provider response.\n')
    except (OSError, RuntimeError, ValueError, http.client.HTTPException) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
