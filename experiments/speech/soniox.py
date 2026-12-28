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


class ConnectionFailure(RuntimeError):
    def __init__(self, stage, cause):
        self.stage = stage
        self.code = getattr(cause, 'errno', None) or type(cause).__name__
        self.resume = None
        super().__init__(f'Soniox connection interrupted during {stage} ({self.code}).')


class Soniox:
    def __init__(self, key: str):
        self.key = key

    def check_access(self):
        # Reject an invalid key before sending a large body. Never print project data.
        for resource in ('files', 'transcriptions'):
            self.request('GET', resource + '?limit=1')
            print(f'Soniox {resource} access OK.', file=sys.stderr, flush=True)

    def check_upload(self):
        """Exercise file write and deletion without reading a recording or creating a job."""
        self.check_access()
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as silence:
            silence.setparams((1, 2, RATE, RATE, 'NONE', ''))
            silence.writeframes(bytes(RATE * 2))
        file_id = self.upload(buffer.getvalue())
        print('Synthetic WAV upload OK.', file=sys.stderr, flush=True)
        self.request('DELETE', f'files/{file_id}')
        return {'synthetic_file_deleted': True, 'transcription_submitted': False}

    def request(self, method: str, path: str, body=None, content_type='application/json'):
        if method == 'GET':
            if '?limit=1' in path:
                stage = 'access check'
            else:
                stage = 'transcript download' if path.endswith('/transcript') else 'status check'
        elif method == 'DELETE':
            stage = 'cleanup'
        else:
            stage = 'file upload' if path == 'files' else 'job creation'
        # Reads are safe to repeat. Never automatically submit another billable POST.
        for attempt in range(3 if method == 'GET' else 1):
            try:
                return self._request(method, path, body, content_type)
            except (OSError, http.client.HTTPException) as exc:
                if method != 'GET' or attempt == 2:
                    raise ConnectionFailure(stage, exc) from exc
                time.sleep(2 ** attempt)

    def _request(self, method, path, body, content_type):
        connection = http.client.HTTPSConnection('api.soniox.com', timeout=120)
        headers = {'Authorization': f'Bearer {self.key}', 'Content-Type': content_type}
        try:
            try:
                connection.request(method, '/v1/' + path, body, headers)
            except (ConnectionResetError, BrokenPipeError):
                # A server may reject the request before the client finishes sending it.
                # Read any HTTP response already buffered so that 401/403 remain visible.
                if method != 'POST':
                    raise
            response = connection.getresponse()
            if method == 'DELETE' and response.status == 404:
                return
            if not 200 <= response.status < 300:
                try:
                    details = json.load(response)
                except (ValueError, UnicodeError):
                    details = {}
                raise SonioxError(details, f'{method} HTTP {response.status}')
            if method != 'DELETE':
                return json.load(response)
        finally:
            connection.close()

    def upload(self, audio: bytes) -> str:
        extension = 'flac' if audio.startswith(b'fLaC') else 'wav'
        print(f'Uploading {extension.upper()} ({len(audio) / 1_000_000:.1f} MB)...', file=sys.stderr, flush=True)
        boundary = uuid.uuid4().hex
        prefix = (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="file"; filename="sample.{extension}"\r\n'
            f'Content-Type: audio/{extension}\r\n\r\n'
        ).encode()
        body = prefix + audio + f'\r\n--{boundary}--\r\n'.encode()
        file = self.request('POST', 'files', body, f'multipart/form-data; boundary={boundary}')
        return file['id']

    def transcribe(self, audio: bytes, resume=None) -> dict:
        file_id = resume['file_id'] if resume else self.upload(audio)
        job_id = resume['job_id'] if resume else None
        cleanup = True
        try:
            if not job_id:
                print('Creating Soniox transcription job...', file=sys.stderr, flush=True)
                settings = {
                    'file_id': file_id,
                    'model': MODEL,
                    'language_hints': ['vi', 'en'],
                    'enable_language_identification': True,
                    'enable_speaker_diarization': True,
                }
                job_id = self.request('POST', 'transcriptions', json.dumps(settings).encode())['id']
            path = f'transcriptions/{job_id}'
            print('Waiting for Soniox transcription...', file=sys.stderr, flush=True)
            deadline = time.monotonic() + 1800
            while time.monotonic() < deadline:
                job = self.request('GET', path)
                if job['status'] == 'completed':
                    print('Downloading transcript...', file=sys.stderr, flush=True)
                    result = self.request('GET', path + '/transcript')
                    return {'model': job['model'], 'audio_duration_ms': job['audio_duration_ms'], **result}
                if job['status'] in ('failed', 'error'):
                    raise SonioxError(job, 'transcription failed')
                if job['status'] not in ('queued', 'processing'):
                    raise RuntimeError('Unexpected Soniox job status. Check the project before retrying.')
                time.sleep(5)
            raise ConnectionFailure('status check', TimeoutError())
        except ConnectionFailure as exc:
            if job_id:
                exc.resume = {'file_id': file_id, 'job_id': job_id}
                cleanup = False
            raise
        finally:
            if cleanup:
                self.cleanup(file_id, job_id)

    def cleanup(self, file_id, job_id):
        resources = [f'files/{file_id}']
        if job_id:
            resources.insert(0, f'transcriptions/{job_id}')
        failed = []
        for resource in resources:
            try:
                self.request('DELETE', resource)
            except (OSError, RuntimeError, http.client.HTTPException):
                failed.append(resource)
        if failed:
            print('Check deletion in the Soniox Console for ' + ', '.join(failed), file=sys.stderr)
