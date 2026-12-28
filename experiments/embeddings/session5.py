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


def measure(model, draft, wsl):
    import psutil

    process = psutil.Process()
    cores = process.cpu_affinity()[:3]
    if len(cores) != 3:
        raise ValueError('Three CPU slots for Windows and one for Qdrant are required.')
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    os.environ['OMP_NUM_THREADS'] = '1'
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    import numpy as np
    from encoder import Encoder, chunks, read_draft
    from traffic import Traffic

    rows = read_draft(draft)
    index = Index(wsl)
    try:
        process.cpu_affinity(cores)
        index.call('reset', dimension=1024 if model == 'bge' else 384, hybrid=model == 'bge')
        encoder = Encoder(model, len(cores))
        check = encoder.query(QUESTIONS[0])
        if len(check['dense']) != encoder.dimension or not np.isclose(np.linalg.norm(check['dense']), 1):
            raise ValueError('Invalid dense vector.')
        if model == 'bge' and not check['sparse']:
            raise ValueError('Missing BGE-M3 lexical weights.')
        print(f'{model}: ready, {len(rows)} segments, {encoder.dimension} dimensions', flush=True)

        def query(question):
            start = time.perf_counter()
            hits = index.call('query', vector=encoder.query(question), workspace='benchmark')
            elapsed = (time.perf_counter() - start) * 1000
            if len(hits) != 8 or len(set(hits)) != 8:
                raise ValueError('Invalid top-eight results.')
            return elapsed

        results = []
        with ThreadPoolExecutor(max_workers=5) as pool:
            for run in range(4):
                with Traffic() as traffic:
                    index.call('reset', dimension=encoder.dimension, hybrid=model == 'bge')
                    start = time.perf_counter()
                    blocks = chunks(rows, encoder.tokenizer, model)
                    points = []
                    for number, (ids, indices) in enumerate(blocks):
                        if psutil.virtual_memory().available < 300_000_000:
                            raise MemoryError('Insufficient free host memory. Stop and retry when RAM is available.')
                        points.append({'id': number, 'segments': indices, 'vector': encoder.encode(ids)})
                    if index.call('store', rows=points) != len(blocks):
                        raise ValueError('Incomplete index.')
                    seconds = time.perf_counter() - start
                    if index.call('query', vector=check, workspace='unrelated'):
                        raise ValueError('Workspace isolation failed.')
                    delays = []
                    for group in range(20 if run else 1):
                        questions = [f'{QUESTIONS[(group * 5 + n) % 10]} Mục {group * 5 + n + 1}' for n in range(5)]
                        delays.extend(pool.map(query, questions))
                peak = process.memory_info().peak_wset + index.peak
                result = {
                    'run': run, 'index_seconds': round(seconds, 3), 'chunks': len(blocks),
                    'tokens': sum(len(ids) for ids, _ in blocks), 'queries': len(delays),
                    'median_ms': round(float(np.median(delays)), 2),
                    'p95_ms': round(float(np.percentile(delays, 95)), 2),
                    'max_ms': round(max(delays), 2), 'peak_bytes': peak,
                    'frames': traffic.frames, 'received': traffic.received,
                    'viewer_messages': traffic.delivered, 'connections': traffic.connections,
                    'pass': seconds <= 120 and max(delays) < 500 and peak < 2_000_000_000,
                }
                print(json.dumps(result), flush=True)
                if run:
                    results.append(result)
        return results
    finally:
        index.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('prepare')
    benchmark = commands.add_parser('benchmark')
    benchmark.add_argument('--model', choices=['bge', 'e5'], default='bge')
    benchmark.add_argument('--draft', type=Path, default=DEFAULT_DRAFT)
    benchmark.add_argument('--wsl-index', action='store_true')
    args = parser.parse_args()
    if args.action == 'prepare':
        for model in ('bge', 'e5'):
            prepare(model)
        return
    results = measure(args.model, args.draft, args.wsl_index)
    print(f'{args.model}: {sum(row["pass"] for row in results)}/3 passed', flush=True)


if __name__ == '__main__':
    main()
