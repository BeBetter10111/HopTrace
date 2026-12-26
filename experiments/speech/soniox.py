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


def parts(wav: bytes):
    """Yield contiguous, independently playable WAVs without resampling."""
    with wave.open(io.BytesIO(wav), 'rb') as source:
        frame_count = PART_SECONDS * source.getframerate()
        while pcm := source.readframes(frame_count):
            buffer = io.BytesIO()
            with wave.open(buffer, 'wb') as target:
                target.setparams(source.getparams())
                target.writeframes(pcm)
            yield buffer.getvalue()


def merge_parts(results: list[dict]) -> dict:
    """Convert provider-relative offsets and speaker IDs to a single timeline."""
    tokens = []
    for index, result in enumerate(results):
        offset = index * PART_SECONDS * 1000
        for original in result['tokens']:
            token = original.copy()
            for field in ('start_ms', 'end_ms'):
                if token.get(field) is not None:
                    token[field] += offset
            if token.get('speaker') is not None:
                token['speaker'] = f'{index + 1:02d}:{token["speaker"]}'
            tokens.append(token)
    return {
        'model': results[0]['model'],
        'audio_duration_ms': SAMPLE_SECONDS * 1000,
        'part_seconds': PART_SECONDS,
        'part_count': len(results),
        'text': '\n'.join(result['text'] for result in results),
        'tokens': tokens,
    }


def upload_audio(wav: bytes) -> bytes:
    """Use lossless FLAC when FFmpeg is installed, including the ShareX bundled copy."""
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg and os.name == 'nt':
        bundled = Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'ShareX' / 'ffmpeg.exe'
        if bundled.is_file():
            ffmpeg = str(bundled)
    if not ffmpeg:
        return wav
    command = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-f', 'wav', '-i', 'pipe:0',
               '-c:a', 'flac', '-compression_level', '5', '-f', 'flac', 'pipe:1']
    result = subprocess.run(command, input=wav, capture_output=True, timeout=120)
    if result.returncode or not result.stdout.startswith(b'fLaC'):
        raise RuntimeError('FFmpeg could not encode the sample as FLAC.')
    return result.stdout
