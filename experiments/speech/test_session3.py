import io
import json
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import session3
import soniox
from wer import HEADER, Segment, distance, score, words


class EvaluationTest(unittest.TestCase):
    def test_local_draft_preserves_timing_and_is_not_a_wer_result(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = Path(folder) / 'draft.tsv'
            output = Path(folder) / 'local.json'
            draft.write_text('\t'.join(HEADER) + '\n0\t1.25\t\tChốt lịch\t\tChưa\n', encoding='utf-8')
            with patch('session3.Soniox') as client:
                session3.local_draft(SimpleNamespace(draft=draft, output=output))
                client.assert_not_called()
            result = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(result['tokens'], [{'text': 'Chốt lịch', 'start_ms': 0, 'end_ms': 1250}])
            draft.write_text(draft.read_text(encoding='utf-8').replace('Chưa', 'Có'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'independent'):
                session3.evaluate(SimpleNamespace(reference=draft, transcript=output))

    def test_vietnamese_tones_and_english(self):
        self.assertEqual(words('ĐÃ chốt, API!'), words('đã chốt api'))
        self.assertNotEqual(words('đã'), words('đá'))
        self.assertEqual(distance(words('đã chốt API'), words('chốt API mới')), 2)
        reference = [Segment(0, 5, 'S1', 'Nhóm đã chọn API mới', True)]
        result = score(reference, {'text': 'Nhóm đã chọn API cũ', 'tokens': []})
        self.assertEqual(result['wer_percent'], 20)
        self.assertTrue(result['wer_at_most_20_percent'])

    def test_exclusion_applies_to_both_sides(self):
        reference = [
            Segment(0, 1, 'S1', 'Chốt', True),
            Segment(1, 2, '', '[không rõ]', True),
            Segment(2, 3, 'S2', 'ngày mai', True),
        ]
        transcript = {'text': 'Chốt hôm qua ngày mai', 'tokens': [
            {'text': 'Chốt', 'start_ms': 0, 'end_ms': 500},
            {'text': ' hôm qua', 'start_ms': 1100, 'end_ms': 1800},
            {'text': ' ngày mai', 'start_ms': 2100, 'end_ms': 2800},
        ]}
        result = score(reference, transcript)
        self.assertEqual(result['edit_count'], 0)
        self.assertEqual(result['excluded_seconds'], 1)

    def test_draft_is_rejected_and_corrected_copy_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            original = root / 'original.json'
            edits = root / 'edits.json'
            corrected = root / 'corrected.json'
            data = {'text': 'An và Anh', 'tokens': [{'speaker': '1'}]}
            original.write_text(json.dumps(data), encoding='utf-8')
            edits.write_text(json.dumps({'speakers': {'1': 'S1'}, 'names': {'An': 'Ân'}}), encoding='utf-8')
            session3.correct(SimpleNamespace(transcript=original, edits=edits, output=corrected))
            self.assertEqual(json.loads(original.read_text(encoding='utf-8')), data)
            copy = json.loads(corrected.read_text(encoding='utf-8'))
            self.assertEqual(copy['text'], 'Ân và Anh')
            self.assertEqual(copy['speaker_names'], {'1': 'S1'})
            with patch('session3.read_reference', return_value=[Segment(0, 1, '', 'An', False)]):
                with self.assertRaisesRegex(ValueError, 'need review'):
                    session3.evaluate(SimpleNamespace(reference=root / 'draft.tsv', transcript=original))


class SonioxTest(unittest.TestCase):
    def test_key_copy_formats_and_invalid_values(self):
        for value in ('example-key', 'Bearer example-key', 'Authorization: Bearer example-key',
                      '$env:SONIOX_API_KEY="example-key"', " 'example-key'\r\n", '\ufeffexample-key\u200b'):
            self.assertEqual(session3.project_key(value), 'example-key')
        for value in ('example key', 'example\nkey', 'khóa', '****', '<key>', ''):
            with self.assertRaises(ValueError) as error:
                session3.project_key(value)
            if value:
                self.assertNotIn(value, str(error.exception))

    def test_split_restart_keeps_prior_work_and_shifts_times(self):
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as audio:
            audio.setparams((1, 2, 1, 600, 'NONE', ''))
            audio.writeframes(bytes(1200))
        wav = buffer.getvalue()
        pieces = list(soniox.parts(wav))
        self.assertEqual(len(pieces), 2)
        self.assertEqual(b''.join(piece[44:] for piece in pieces), wav[44:])
        result = {'model': soniox.MODEL, 'text': 'Chốt', 'audio_duration_ms': 300000,
                  'tokens': [{'text': 'Chốt', 'start_ms': 500, 'end_ms': 900, 'speaker': '1'}]}
        failure = soniox.ConnectionFailure('file upload', ConnectionResetError(10054, 'test'))
        with tempfile.TemporaryDirectory() as folder, patch.object(soniox.Soniox, 'check_access'), \
             patch('session3.SAMPLE_SECONDS', 600), \
             patch('soniox.SAMPLE_SECONDS', 600), patch.dict('os.environ', SONIOX_API_KEY='test'), \
             patch('session3.sample', return_value=wav), patch('session3.upload_audio', side_effect=lambda b: b), \
             patch.object(soniox.Soniox, 'transcribe', side_effect=[result, failure, result]) as send:
            output = Path(folder) / 'result.json'
            args = SimpleNamespace(audio=None, output=output, retry=False, split=True)
            with self.assertRaises(soniox.ConnectionFailure):
                session3.transcribe(args)
            self.assertEqual(len(json.loads(output.read_text(encoding='utf-8'))['parts']), 1)
            args.retry = True
            session3.transcribe(args)
            self.assertEqual(send.call_count, 3)
            merged = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(merged['part_count'], 2)
            self.assertEqual(merged['tokens'][1]['start_ms'], 300500)
            self.assertEqual(merged['tokens'][1]['end_ms'], 300900)
            self.assertEqual([t['speaker'] for t in merged['tokens']], ['01:1', '02:1'])

    def test_retry_preserves_failed_attempt_and_protects_completed_result(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'result.json'
            session3.reserve_result(output, 'same-audio', False)
            with self.assertRaisesRegex(ValueError, 'differs'):
                session3.reserve_result(output, 'other-audio', True)
            session3.reserve_result(output, 'same-audio', True)
            self.assertEqual(len(list(output.parent.glob('result-pending-*.json'))), 1)
            session3.finish_result(output, {'text': 'Chốt', 'tokens': []})
            with self.assertRaisesRegex(ValueError, 'protected'):
                session3.reserve_result(output, 'same-audio', True)
            self.assertEqual(json.loads(output.read_text(encoding='utf-8'))['text'], 'Chốt')

    def test_provider_failure_records_code_only(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'result.json'
            args = SimpleNamespace(audio=None, output=output, retry=False, split=False)
            failure = soniox.SonioxError({
                'error_type': 'organization_balance_exhausted', 'error_message': 'private details',
            }, 'transcription failed')
            with patch.dict('os.environ', SONIOX_API_KEY='test'), patch.object(soniox.Soniox, 'check_access'), \
                 patch('session3.sample', return_value=b'fake'), \
                 patch('session3.upload_audio', return_value=b'fake'), \
                 patch.object(soniox.Soniox, 'transcribe', side_effect=failure):
                with self.assertRaisesRegex(soniox.SonioxError, 'organization_balance_exhausted'):
                    session3.transcribe(args)
            saved = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(saved['status'], 'failed')
            self.assertEqual(saved['error_type'], 'organization_balance_exhausted')
            self.assertNotIn('private details', str(saved))

    def test_wav_cut_preserves_first_frames(self):
        with tempfile.TemporaryDirectory() as folder, patch('soniox.FRAMES', 3):
            file = Path(folder) / 'sample.wav'
            with wave.open(str(file), 'wb') as output:
                output.setparams((1, 2, 16000, 4, 'NONE', ''))
                output.writeframes(b'12345678')
            with wave.open(io.BytesIO(soniox.sample(file)), 'rb') as audio:
                self.assertEqual(audio.getnframes(), 3)
                self.assertEqual(audio.readframes(3), b'123456')

    def test_interrupted_download_can_resume_without_new_upload(self):
        client = soniox.Soniox('test')
        client._request = Mock(side_effect=[
            {'id': 'file'}, {'id': 'task'},
            {'status': 'completed', 'model': soniox.MODEL, 'audio_duration_ms': 3600000},
            ConnectionResetError(10054, 'test'), ConnectionResetError(10054, 'test'),
            ConnectionResetError(10054, 'test'),
        ])
        with patch('soniox.time.sleep'), self.assertRaises(soniox.ConnectionFailure) as error:
            client.transcribe(b'fLaCsynthetic')
        self.assertEqual(error.exception.stage, 'transcript download')
        self.assertEqual(client._request.call_count, 6)
        self.assertIn(b'filename="sample.flac"', client._request.call_args_list[0].args[2])
        client._request = Mock(side_effect=[
            {'status': 'completed', 'model': soniox.MODEL, 'audio_duration_ms': 3600000},
            {'text': 'Chốt', 'tokens': []}, None, None,
        ])
        client.transcribe(b'', error.exception.resume)
        self.assertEqual([call.args[0] for call in client._request.call_args_list],
                         ['GET', 'GET', 'DELETE', 'DELETE'])

    def test_diagnostic_only_uploads_silence_and_deletes_it(self):
        client = soniox.Soniox('test')
        client.request = Mock(side_effect=[{}, {}, {'id': 'probe'}, None])
        with patch('soniox.uuid.uuid4', return_value=SimpleNamespace(hex='boundary')):
            client.check_upload()
        calls = client.request.call_args_list
        self.assertEqual([call.args[:2] for call in calls], [
            ('GET', 'files?limit=1'), ('GET', 'transcriptions?limit=1'),
            ('POST', 'files'), ('DELETE', 'files/probe'),
        ])
        body = calls[2].args[2].split(b'\r\n\r\n', 1)[1].split(b'\r\n--boundary--')[0]
        with wave.open(io.BytesIO(body), 'rb') as audio:
            self.assertEqual(audio.getnframes(), 16000)
            self.assertEqual(audio.readframes(16000), bytes(32000))

    def test_invalid_key_stops_before_reading_recording(self):
        error = soniox.SonioxError({'error_type': 'unauthenticated'}, 'GET HTTP 401')
        with patch.dict('os.environ', SONIOX_API_KEY='test'), \
             patch.object(soniox.Soniox, 'request', side_effect=error), patch('session3.sample') as read:
            with self.assertRaisesRegex(soniox.SonioxError, 'unauthenticated'):
                session3.transcribe(SimpleNamespace())
            read.assert_not_called()

    def test_success_and_failure_delete_both_resources(self):
        for status in ('completed', 'error', 'failed'):
            with self.subTest(status=status):
                client = soniox.Soniox('test')
                client.request = Mock(side_effect=[
                    {'id': 'file'}, {'id': 'task'},
                    {'status': status, 'model': soniox.MODEL, 'audio_duration_ms': 3600000,
                     'error_type': 'project_monthly_budget_exhausted'},
                    {'text': 'Chốt', 'tokens': []}, None, None,
                ])
                if status == 'completed':
                    self.assertEqual(client.transcribe(b'synthetic')['text'], 'Chốt')
                else:
                    with self.assertRaisesRegex(soniox.SonioxError, 'project_monthly_budget_exhausted'):
                        client.transcribe(b'synthetic')
                calls = client.request.call_args_list
                self.assertEqual(calls[0].args[:2], ('POST', 'files'))
                self.assertEqual(json.loads(calls[1].args[2])['language_hints'], ['vi', 'en'])
                self.assertEqual(calls[-2].args, ('DELETE', 'transcriptions/task'))
                self.assertEqual(calls[-1].args, ('DELETE', 'files/file'))


if __name__ == '__main__':
    unittest.main()
