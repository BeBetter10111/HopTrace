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


def reserve_result(path: Path, digest: str, retry: bool, split=False):
    state = {'status': 'pending', 'sample_sha256': digest}
    if split:
        state['parts'] = []
    if retry:
        if path.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
            raise ValueError('Choose an output path outside the repository.')
        previous = json.loads(path.read_text(encoding='utf-8-sig'))
        if previous.get('status') not in ('pending', 'failed') or 'tokens' in previous or 'text' in previous:
            raise ValueError('Retry requires an incomplete result. Existing transcripts are protected.')
        if previous.get('sample_sha256') != digest:
            raise ValueError('The input audio differs from the previous run.')
        if path.with_name(path.name + '.tmp').exists():
            raise ValueError('Check the temporary output before retrying.')
        if 'parts' in previous or previous.get('resume'):
            if split != ('parts' in previous):
                raise ValueError('Retry with the same single-file or split mode as the previous run.')
            return previous
        archive = path.with_name(f'{path.stem}-{previous["status"]}-{uuid.uuid4().hex[:8]}.json')
        path.rename(archive)
    write_private(path, state)
    return state


def finish_result(path: Path, result: dict):
    temporary = path.with_name(path.name + '.tmp')
    write_private(temporary, result)
    temporary.replace(path)


def local_draft(args):
    """Reuse the local Whisper draft without an API call or another inference run."""
    segments = read_reference(args.draft)
    if any(segment.reviewed for segment in segments):
        raise ValueError('Use the original, unreviewed Whisper TSV for the local draft.')
    tokens = []
    for segment in segments:
        token = {
            'text': segment.text,
            'start_ms': round(segment.start * 1000),
            'end_ms': round(segment.end * 1000),
        }
        if segment.speaker:
            token['speaker'] = segment.speaker
        tokens.append(token)
    result = {
        'model': 'openai/whisper-small',
        'source': 'local_whisper_draft',
        'source_sha256': hashlib.sha256(args.draft.read_bytes()).hexdigest(),
        'audio_duration_ms': round(segments[-1].end * 1000),
        'text': '\n'.join(segment.text for segment in segments),
        'tokens': tokens,
    }
    write_private(args.output, result)
    return {'model': result['model'], 'segments': len(tokens), 'saved': True}


def transcribe_parts(client, wav, output, state):
    completed = state['parts']
    count = SAMPLE_SECONDS // PART_SECONDS
    if len(completed) > count:
        raise ValueError('Invalid saved part count.')
    for index, part in enumerate(parts(wav)):
        if index < len(completed):
            continue
        minutes = PART_SECONDS // 60
        print(f'Part {index + 1}/{count} ({index * minutes:02d}-{(index + 1) * minutes:02d} min)', flush=True)
        resume = state.get('resume')
        result = client.transcribe(b'' if resume else upload_audio(part), resume)
        if abs(result['audio_duration_ms'] - PART_SECONDS * 1000) > 1000:
            raise ValueError('Soniox reported an unexpected part duration. Check the job before retrying.')
        completed.append(result)
        state.pop('resume', None)
        finish_result(output, state)
    if len(completed) != count:
        raise ValueError('Incomplete one-hour sample.')
    return merge_parts(completed)


def project_key(value: str) -> str:
    # Copying a key from a shell example can include an assignment or an auth header.
    key = value.translate(str.maketrans('', '', '\ufeff\u200b\u200c\u200d\u2060')).strip()
    key = re.sub(r'^(?:\$env:)?SONIOX_API_KEY\s*=\s*', '', key, flags=re.I)
    key = re.sub(r'^Authorization\s*:\s*', '', key, flags=re.I)
    key = key.strip(' \'"')
    key = re.sub(r'^Bearer\s+', '', key, flags=re.I).strip(' \'"')
    if not key:
        raise ValueError('No project API key was entered.')
    if not key.isascii():
        raise ValueError('The pasted value contains non-ASCII characters. Copy the full key from API keys.')
    if any(char.isspace() for char in key):
        raise ValueError('The pasted value contains spaces or line breaks. Copy only the project API key.')
    if not key.isprintable() or any(char in key for char in '"\'<>*'):
        raise ValueError('The key contains unexpected symbols. Use the full key, not a masked value.')
    return key


def soniox_client():
    return Soniox(project_key(os.environ.get('SONIOX_API_KEY', '')))


def diagnose(args):
    return soniox_client().check_upload()


def transcribe(args):
    client = soniox_client()
    client.check_access()
    wav = sample(args.audio)
    # Reserve the output before submitting a billable request.
    digest = hashlib.sha256(wav).hexdigest()
    state = reserve_result(args.output, digest, args.retry, args.split)
    try:
        if args.split:
            result = transcribe_parts(client, wav, args.output, state)
        else:
            resume = state.get('resume')
            result = client.transcribe(b'' if resume else upload_audio(wav), resume)
    except ConnectionFailure as exc:
        state.update(status='pending', stage=exc.stage, network_error=exc.code, resume=exc.resume)
        finish_result(args.output, state)
        raise
    except SonioxError as exc:
        state.update(status='failed', error_type=exc.code, resume=None)
        finish_result(args.output, state)
        raise
    result['sample_sha256'] = digest
    finish_result(args.output, result)
    return {'model': result['model'], 'tokens': len(result['tokens']), 'saved': True}


def evaluate(args):
    segments = read_reference(args.reference)
    unreviewed = sum(not segment.reviewed for segment in segments)
    if unreviewed:
        raise ValueError(f'{unreviewed} segments still need review. Use the checked Session 2 export.')
    transcript = json.loads(args.transcript.read_text(encoding='utf-8-sig'))
    if transcript.get('source') == 'local_whisper_draft':
        raise ValueError('The local draft is for workflow checks only. Use independent material for WER.')
    if transcript.get('corrected'):
        raise ValueError('Use the original transcript for WER.')
    if abs(transcript['audio_duration_ms'] - SAMPLE_SECONDS * 1000) > 1000:
        raise ValueError('Expected a one-hour Soniox transcript.')
    result = score(segments, transcript)
    if 'part_count' in transcript:
        result['part_count'] = transcript['part_count']
    result['model'] = transcript['model']
    result['reference_sha256'] = hashlib.sha256(args.reference.read_bytes()).hexdigest()
    return result


def correct(args):
    original = json.loads(args.transcript.read_text(encoding='utf-8-sig'))
    edits = json.loads(args.edits.read_text(encoding='utf-8-sig'))
    speakers = edits.get('speakers', {})
    names = edits.get('names', {})
    if not speakers and not names:
        raise ValueError('Provide at least one speaker label or name correction.')
    if any(not value.strip() for value in [*speakers.values(), *names.values()]):
        raise ValueError('Corrected names must be nonempty.')
    labels = {str(token['speaker']) for token in original['tokens'] if token.get('speaker') is not None}
    if not speakers.keys() <= labels:
        raise ValueError('Unknown speaker label.')
    text = original['text']
    if names:
        if any(not old.strip() or old not in text for old in names):
            raise ValueError('A name to correct was not found in the transcript.')
        # Match whole names in the original once, without cascading replacements.
        pattern = '|'.join(re.escape(name) for name in sorted(names, key=len, reverse=True))
        text = re.sub(r'(?<!\w)(?:' + pattern + r')(?!\w)', lambda match: names[match[0]], text)
        if text == original['text']:
            raise ValueError('No matching full name was changed.')
    # Keep raw tokens intact. The corrected copy stores display labels and edited prose.
    write_private(args.output, {
        'corrected': True,
        'source_sha256': hashlib.sha256(args.transcript.read_bytes()).hexdigest(),
        'text': text,
        'speaker_names': speakers,
    })
    return {'speaker_labels_renamed': len(speakers), 'name_corrections': len(names)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    inspect = commands.add_parser('check', help='Inspect the local WAV and reference without uploading.')
    inspect.add_argument('audio', type=Path)
    inspect.add_argument('reference', type=Path)
    inspect.set_defaults(run=check)
    local = commands.add_parser('local-draft', help='Convert the existing Whisper TSV offline for workflow checks.')
    local.add_argument('draft', type=Path)
    local.add_argument('output', type=Path)
    local.set_defaults(run=local_draft)
    probe = commands.add_parser('diagnose', help='Check access with a one-second silent WAV and no transcription.')
    probe.set_defaults(run=diagnose)
    send = commands.add_parser('transcribe', help='Submit the first hour to Soniox.')
    send.add_argument('audio', type=Path)
    send.add_argument('output', type=Path)
    send.add_argument('--retry', action='store_true', help='Archive an incomplete result for the same audio.')
    send.add_argument('--split', action='store_true', help='Use twelve five-minute requests and save progress.')
    send.add_argument('--confirm-soniox', action='store_true', required=True,
                      help='Confirm participant permission for Soniox processing and paid access.')
    send.set_defaults(run=transcribe)
    measure = commands.add_parser('score', help='Measure WER against a reviewed TSV.')
    measure.add_argument('reference', type=Path)
    measure.add_argument('transcript', type=Path)
    measure.set_defaults(run=evaluate)
    edit = commands.add_parser('correct', help='Apply local name and speaker corrections to a copy.')
    edit.add_argument('transcript', type=Path)
    edit.add_argument('edits', type=Path)
    edit.add_argument('output', type=Path)
    edit.set_defaults(run=correct)
    args = parser.parse_args()
    try:
        print(json.dumps(args.run(args), indent=2))
    except (KeyError, TypeError, AttributeError, json.JSONDecodeError, csv.Error, wave.Error, EOFError):
        parser.exit(1, 'Invalid or incomplete input or provider response.\n')
    except (OSError, RuntimeError, ValueError, http.client.HTTPException) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
