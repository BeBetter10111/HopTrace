"""Prepare public model files or run the offline Session 5 benchmark."""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from models import prepare


DEFAULT_DRAFT = Path.home() / 'Documents/HopTrace-Private/Session2/Whisper-local-draft.json'
QUESTIONS = (
    'Nhóm đã quyết định gì?', 'Khi nào bắt đầu?', 'Ai phụ trách phần này?',
    'Có thay đổi kế hoạch không?', 'Lý do chọn phương án này là gì?',
    'Cần chuẩn bị tài liệu gì?', 'Hạn hoàn thành là ngày nào?', 'Có vấn đề nào chưa giải quyết?',
    'Kết quả thử nghiệm thế nào?', 'Các bước tiếp theo là gì?',
)


class Index:
    def __init__(self, wsl):
        path = Path(__file__).with_name('index.py').resolve()
        if wsl:
            linux_path = '/mnt/' + path.drive[0].lower() + path.as_posix()[2:]
            command = ['wsl.exe', '-d', 'Ubuntu', '--exec', 'python3', '-B', '-u', linux_path]
        else:
            command = [sys.executable, '-B', '-u', str(path)]
        self.worker = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       text=True, encoding='utf-8')
        self.lock = threading.Lock()
        self.peak = 0

    def call(self, action, **fields):
        with self.lock:
            self.worker.stdin.write(json.dumps({'action': action, **fields}) + '\n')
            self.worker.stdin.flush()
            response = self.worker.stdout.readline()
            if not response:
                raise RuntimeError('Qdrant worker stopped unexpectedly.')
            data = json.loads(response)
            self.peak = max(self.peak, data['peak'])
            return data['result']

    def close(self):
        self.worker.stdin.close()
        self.worker.wait(timeout=20)
        self.worker.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('prepare')
    args = parser.parse_args()
    if args.action == 'prepare':
        for model in ('bge', 'e5'):
            prepare(model)
        return


if __name__ == '__main__':
    main()
