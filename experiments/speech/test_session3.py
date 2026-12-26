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


if __name__ == '__main__':
    unittest.main()
