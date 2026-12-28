"""CPU inference over the local one-hour Whisper draft."""

import json
import zipfile

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from models import verified_folder


def read_draft(path):
    draft = json.loads(path.read_text(encoding='utf-8-sig'))
    if draft.get('audio_duration_ms') != 3600000 or draft.get('source') != 'local_whisper_draft':
        raise ValueError('Expected the one-hour local Whisper draft.')
    rows = draft['tokens']
    if len(rows) != 849:
        raise ValueError('Expected 849 segments for this benchmark.')
    previous = -1
    for row in rows:
        if not previous <= row['start_ms'] < row['end_ms'] <= 3600000 or not row['text'].strip():
            raise ValueError('Invalid text or timestamps in the draft.')
        previous = row['start_ms']
    return rows


def chunks(rows, tokenizer, model='bge'):
    prefix = 'Mẫu HT-01 | 2026-12-26 | Người nói chưa xác định\n'
    if model == 'e5':
        prefix = 'passage: ' + prefix
    header = tokenizer.encode(prefix, add_special_tokens=False).ids
    segments = [item.ids for item in tokenizer.encode_batch(
        [row['text'] for row in rows], add_special_tokens=False
    )]
    blocks = []
    start = 0
    while start < len(rows):
        ids = header.copy()
        end = start
        while end < len(rows) and len(ids) + len(segments[end]) + 2 <= 400:
            ids.extend(segments[end])
            end += 1
        if end <= start + 1 and end < len(rows):
            raise ValueError('Cannot overlap consecutive segments within the token limit.')
        if len(ids) + 2 < 200 and blocks:
            # Rebalance a short tail by moving the preceding boundary earlier.
            previous_ids, previous_rows = blocks.pop()
            while len(ids) + 2 < 200 and len(previous_rows) > 2:
                start -= 1
                ids[len(header):len(header)] = segments[start]
                previous_ids = previous_ids[:-(len(segments[previous_rows[-1]]) + 1)] + [2]
                previous_rows.pop()
            if len(previous_ids) < 200:
                raise ValueError('Unable to balance the last two blocks.')
            blocks.append((previous_ids, previous_rows))
        blocks.append(([0, *ids, 2], list(range(start, end))))
        if end == len(rows):
            break
        start = end - 1
    covered = []
    for index, (ids, indices) in enumerate(blocks):
        if not 200 <= len(ids) <= 400 or (index and indices[0] != covered[-1]):
            raise ValueError('Invalid block boundaries.')
        covered.extend(indices[1:] if index else indices)
    if covered != list(range(len(rows))):
        raise ValueError('The blocks do not cover the draft in order.')
    return blocks


def sparse_weights(ids, weights):
    values = {}
    for token_id, weight in zip(ids, weights):
        if token_id > 3 and weight > 0:
            values[token_id] = max(values.get(token_id, 0), float(weight))
    return values


class Encoder:
    def __init__(self, model, threads):
        self.model = model
        folder = verified_folder(model)
        self.tokenizer = Tokenizer.from_file(str(folder / 'tokenizer.json'))
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')
        self.session = ort.InferenceSession(str(folder / 'model_int8.onnx'), options,
                                            providers=['CPUExecutionProvider'])
        self.dimension = 1024 if model == 'bge' else 384
        if model == 'bge':
            # The verified BAAI archive contains two little-endian FP16 tensors.
            # Read only the tensor bytes, without executing the pickle metadata.
            with zipfile.ZipFile(folder / 'sparse_linear.pt') as archive:
                self.weight = np.frombuffer(archive.read('sparse_linear/data/0'), '<f2').astype('f4')
                self.bias = np.frombuffer(archive.read('sparse_linear/data/1'), '<f2').astype('f4')
            if self.weight.shape != (1024,) or self.bias.shape != (1,):
                raise ValueError('Unexpected BGE-M3 sparse head.')

    def encode(self, ids):
        input_ids = np.asarray([ids], dtype=np.int64)
        inputs = {'input_ids': input_ids, 'attention_mask': np.ones_like(input_ids)}
        if self.model == 'e5':
            inputs['token_type_ids'] = np.zeros_like(input_ids)
        hidden = self.session.run(['last_hidden_state'], inputs)[0][0]
        if hidden.shape != (len(ids), self.dimension) or not np.isfinite(hidden).all():
            raise ValueError('Invalid ONNX output.')
        if self.model == 'bge':
            dense = hidden[0]
            sparse = sparse_weights(ids, hidden @ self.weight + self.bias)
        else:
            dense = hidden.mean(axis=0)
            sparse = {}
        norm = np.linalg.norm(dense)
        if not norm or not np.isfinite(norm):
            raise ValueError('Invalid vector norm.')
        return {'dense': (dense / norm).tolist(), 'sparse': sparse}

    def query(self, question):
        prefix = 'query: ' if self.model == 'e5' else ''
        return self.encode(self.tokenizer.encode(prefix + question).ids)
