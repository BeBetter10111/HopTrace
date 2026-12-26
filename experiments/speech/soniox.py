"""Soniox file transcription for the one-hour Gate 0 experiment."""

import http.client
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
import wave
from pathlib import Path

from wer import SAMPLE_SECONDS


MODEL = 'stt-async-v6'
RATE = 16_000
FRAMES = RATE * SAMPLE_SECONDS
PART_SECONDS = 300


class SonioxError(RuntimeError):
    """A terminal provider error. Log only the code, never the response body."""

    def __init__(self, details, status):
        code = details.get('error_type')
        self.code = code if isinstance(code, str) and re.fullmatch(r'[a-z_]{1,80}', code) else 'unknown'
        hints = {
            'organization_balance_exhausted': 'Check the balance in Organization > Billing.',
            'organization_monthly_budget_exhausted': 'Check the organization spending limit.',
            'project_monthly_budget_exhausted': 'Check the project spending limit.',
            'permission_denied': 'Check Write access for Files and Speech-to-text, async.',
            'unauthenticated': 'Check the project key and region.',
            'model_not_available': f'Check availability of {MODEL} for this project.',
        }
        hint = hints.get(self.code, 'See https://docs.soniox.com/api-reference/errors')
        super().__init__(f'Soniox {status} ({self.code}). {hint}')


def sample(path: Path) -> bytes:
    """Copy the first hour into a new WAV in memory, leaving the source intact."""
    with wave.open(str(path), 'rb') as source:
        if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, RATE):
            raise ValueError('Expected mono, 16-bit PCM at 16 kHz.')
        if source.getnframes() < FRAMES:
            raise ValueError('The audio is shorter than one hour.')
        pcm = source.readframes(FRAMES)
    if len(pcm) != FRAMES * 2:
        raise ValueError('The WAV is truncated.')
    output = io.BytesIO()
    with wave.open(output, 'wb') as target:
        target.setparams((1, 2, RATE, FRAMES, 'NONE', ''))
        target.writeframes(pcm)
    return output.getvalue()
