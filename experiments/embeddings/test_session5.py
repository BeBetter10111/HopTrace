import unittest
from types import SimpleNamespace

from encoder import chunks, sparse_weights
from traffic import Traffic


class TokenizerStub:
    def encode(self, text, add_special_tokens=False):
        return SimpleNamespace(ids=[10] * int(text) if text.isdigit() else [100] * 10)

    def encode_batch(self, texts, add_special_tokens=False):
        return [self.encode(text) for text in texts]


class BenchmarkTests(unittest.TestCase):
    def test_short_tail_is_rebalanced_without_losing_segments(self):
        rows = [{'text': '40'}] * 11
        blocks = chunks(rows, TokenizerStub())
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0][1][-1], blocks[1][1][0])
        for ids, indices in blocks:
            self.assertEqual(len(ids), 12 + 40 * len(indices))
            self.assertEqual((ids[0], ids[-1]), (0, 2))
            self.assertTrue(200 <= len(ids) <= 400)

    def test_sparse_weights_keep_only_maximum_positive_term_weights(self):
        weights = sparse_weights([0, 1, 2, 3, 4, 4, 5], [1, 1, 1, 1, 0.2, 0.5, -1])
        self.assertEqual(weights, {4: 0.5})

    def test_loopback_traffic_accounts_for_every_frame(self):
        with Traffic() as traffic:
            self.assertEqual(traffic.connections, 30)
        self.assertGreaterEqual(traffic.frames, 10)
        self.assertEqual(traffic.frames, traffic.received)
        self.assertEqual(traffic.delivered, traffic.frames * 2)
