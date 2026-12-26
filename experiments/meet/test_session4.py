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
