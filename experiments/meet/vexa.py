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
