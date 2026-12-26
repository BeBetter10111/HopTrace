"""Session 4 Google Meet bot check. No browser credentials or meeting data in logs."""

import http.client
import json
import re
import time
from pathlib import Path


HOST = 'api.cloud.vexa.ai'
BOT_NAME = 'HopTrace Recorder'
TERMINAL = {'completed', 'failed'}


def meet_code(url):
    match = re.fullmatch(r'https://meet\.google\.com/([a-z]{3}-[a-z]{4}-[a-z]{3})/?(?:\?[^#\s]*)?', url.strip())
    if not match:
        raise ValueError('Use a Google Meet link in the form https://meet.google.com/abc-defg-hij.')
    return match[1]


class Vexa:
    def __init__(self, key):
        self.key = key

    def request(self, method, path, body=None):
        connection = http.client.HTTPSConnection(HOST, timeout=20)
        headers = {'X-API-Key': self.key, 'Content-Type': 'application/json'}
        try:
            connection.request(method, path, json.dumps(body) if body else None, headers)
            response = connection.getresponse()
            if not 200 <= response.status < 300:
                raise RuntimeError(f'Vexa {method} returned HTTP {response.status}.')
            if path.startswith('/recordings/') and '/raw' in path:
                return response.read()
            data = response.read()
            return json.loads(data) if data else {}
        finally:
            connection.close()

    def join(self, code):
        return self.request('POST', '/bots', {
            'platform': 'google_meet',
            'native_meeting_id': code,
            'bot_name': BOT_NAME,
            'transcribe_enabled': True,
            'recording_enabled': True,
        })

    def leave(self, code):
        self.request('DELETE', f'/bots/google_meet/{code}')

    def transcript(self, code, meeting_id=None):
        path = f'/transcripts/by-id/{meeting_id}' if meeting_id else f'/transcripts/google_meet/{code}'
        data = self.request('GET', path)
        if data.get('native_meeting_id') != code or data.get('platform') != 'google_meet':
            raise ValueError('Vexa returned a different meeting.')
        if meeting_id and str(data.get('id')) != str(meeting_id):
            raise ValueError('Vexa returned an unexpected meeting ID.')
        return data

    def recording(self, meeting_id):
        # Use the internal meeting ID, not the room code or the newest recording.
        records = self.request('GET', '/recordings')['recordings']
        matches = [item for item in records if str(item.get('meeting_id')) == str(meeting_id)]
        if not matches or any(item['status'] != 'completed' for item in matches):
            return None
        if len(matches) != 1:
            raise ValueError('Multiple recordings for this meeting. Check Vexa before downloading.')
        recording = matches[0]
        identifier = str(recording['id'])
        if not identifier.isdecimal():
            raise ValueError('Invalid recording ID.')
        master = self.request('GET', f'/recordings/{identifier}/master?type=audio')
        raw = master['raw_url']
        if not re.fullmatch(rf'/recordings/{identifier}/media/\d+/raw(?:\?type=audio)?', raw):
            raise ValueError('Unexpected recording download path.')
        data = self.request('GET', raw)
        if data.startswith(b'\x1a\x45\xdf\xa3'):
            extension = 'webm'
        elif data[:4] == b'RIFF' and data[8:12] == b'WAVE':
            extension = 'wav'
        else:
            raise ValueError('Vexa did not return WebM or WAV audio.')
        for item in recording.get('media_files', []):
            if str(item['id']) == str(master.get('media_file_id')) and item.get('file_size_bytes'):
                if len(data) != item['file_size_bytes']:
                    raise ValueError('Incomplete recording download.')
        return extension, data, master.get('duration_seconds')


def watch(client, code):
    """Count live segments once. A draft and its confirmation share a segment ID."""
    active = None
    meeting_id = None
    seen = set()
    terminal = False
    attached = client.join(code)
    started = time.monotonic()
    try:
        identifier = attached.get('meeting_id') or attached.get('id') or attached.get('meeting', {}).get('id')
        if identifier is not None and str(identifier).isdecimal():
            meeting_id = str(identifier)
        print('Cho phép HopTrace Recorder vào phòng. Nhấn Ctrl+C để bot rời phòng.', flush=True)
        previous = None
        while True:
            snapshot = client.transcript(code, meeting_id)
            status = snapshot['status']
            if not meeting_id and str(snapshot.get('id')).isdecimal():
                meeting_id = str(snapshot['id'])
            if status in TERMINAL:
                terminal = True
                if status == 'failed':
                    raise RuntimeError('Vexa báo cuộc họp thất bại.')
                break
            if status == 'active':
                if active is None:
                    active = time.monotonic()
                for segment in snapshot['segments']:
                    if segment.get('text', '').strip():
                        seen.add(segment.get('segment_id') or (segment.get('speaker'), segment.get('start')))
            progress = (status, len(seen))
            if progress != previous:
                print(f'Vexa {status} | Đoạn nhận trực tiếp: {len(seen)}', flush=True)
                previous = progress
            if active is not None and time.monotonic() - active >= 1800:
                break
            if active is None and time.monotonic() - started >= 180:
                raise RuntimeError('Bot chưa vào phòng sau 3 phút.')
            time.sleep(2)
    except KeyboardInterrupt:
        print('Đang dừng bot…')
    finally:
        if not terminal:
            client.leave(code)
    if not meeting_id:
        raise RuntimeError('Thiếu mã cuộc họp Vexa. Kiểm tra trên Vexa trước khi thử lại.')
    return meeting_id, len(seen)


def download(client, meeting_id, output: Path):
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        recording = client.recording(meeting_id)
        if recording:
            extension, data, duration = recording
            target = output / f'vexa-{meeting_id}.{extension}'
            with target.open('xb') as file:
                file.write(data)
            return {'recording': target.name, 'bytes': len(data), 'duration_seconds': duration}
        time.sleep(3)
    raise RuntimeError('Chưa có bản ghi hoàn tất. Dùng lệnh download với mã Vexa, không cần gọi bot lại.')
