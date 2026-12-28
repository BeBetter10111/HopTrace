"""CPU inference over the local one-hour Whisper draft."""

import json
import zipfile

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from models import verified_folder


def read_draft(path):
    draft = json.loads(path.read_text(encoding='utf-8-sig'))
    if draft.get('audio_duration_ms') != 3600000 or draft.get('source') != 'local_whisper_draft':
        raise ValueError('Expected the one-hour local Whisper draft.')
    rows = draft['tokens']
    if len(rows) != 849:
        raise ValueError('Expected 849 segments for this benchmark.')
    previous = -1
    for row in rows:
        if not previous <= row['start_ms'] < row['end_ms'] <= 3600000 or not row['text'].strip():
            raise ValueError('Invalid text or timestamps in the draft.')
        previous = row['start_ms']
    return rows
