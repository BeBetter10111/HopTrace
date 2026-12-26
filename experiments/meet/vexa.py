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
