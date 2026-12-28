import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from vexa import Vexa, download, meet_code, watch


class MeetCheck(unittest.TestCase):
    def test_meet_links(self):
        self.assertEqual(meet_code('https://meet.google.com/abc-defg-hij?authuser=0'), 'abc-defg-hij')
        for url in ('https://meet.google.com.example.org/abc-defg-hij',
                    'https://zoom.us/j/123456', 'https://meet.google.com/abc-defg-hij/extra'):
            with self.assertRaises(ValueError):
                meet_code(url)

    def test_live_segments_and_recording(self):
        client = Vexa('test')
        code = 'abc-defg-hij'
        active = {'id': 42, 'platform': 'google_meet', 'native_meeting_id': code, 'status': 'active'}
        draft = {'segment_id': 'a', 'text': 'Chốt', 'completed': False}
        confirmed = {**draft, 'text': 'Chốt ngày mai', 'completed': True}
        raw = '/recordings/7/media/99/raw?type=audio'
        audio = b'\x1a\x45\xdf\xa3sample'
        client.request = Mock(side_effect=[
            {'id': 42},
            {**active, 'segments': [draft]},
            {**active, 'segments': [confirmed]},
            KeyboardInterrupt(), {},
            {'recordings': [{'id': 5, 'meeting_id': 41, 'status': 'completed'},
                            {'id': 7, 'meeting_id': 42, 'status': 'in_progress'}]},
            {'recordings': [{'id': 7, 'meeting_id': 42, 'status': 'completed'}]},
            {'raw_url': raw, 'duration_seconds': 1800},
            audio,
        ])
        with patch('vexa.time.sleep'), tempfile.TemporaryDirectory() as directory:
            meeting_id, count = watch(client, code)
            result = download(client, meeting_id, Path(directory))
            self.assertEqual(count, 1)
            self.assertEqual((Path(directory) / result['recording']).read_bytes(), audio)
        calls = client.request.call_args_list
        self.assertTrue(calls[0].args[2]['recording_enabled'])
        self.assertTrue(calls[0].args[2]['transcribe_enabled'])
        self.assertEqual(calls[1].args, ('GET', '/transcripts/by-id/42'))
        self.assertEqual(calls[4].args, ('DELETE', '/bots/google_meet/abc-defg-hij'))
        self.assertEqual(calls[-1].args, ('GET', raw))

    def test_wrong_recording_path_rejected(self):
        client = Vexa('test')
        client.request = Mock(side_effect=[
            {'recordings': [{'id': 7, 'meeting_id': 42, 'status': 'completed'}]},
            {'raw_url': '/recordings/8/media/99/raw?type=audio'},
        ])
        with self.assertRaises(ValueError):
            client.recording(42)
        self.assertEqual(client.request.call_count, 2)

    def test_poll_failure_stops_the_bot(self):
        client = Vexa('test')
        client.request = Mock(side_effect=[{'id': 42}, OSError('network'), {}])
        with self.assertRaises(OSError):
            watch(client, 'abc-defg-hij')
        self.assertEqual(client.request.call_args.args, ('DELETE', '/bots/google_meet/abc-defg-hij'))
