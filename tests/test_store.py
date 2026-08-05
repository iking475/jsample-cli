import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from store import drop_samples, label_counts, open_store, pick_label, write_samples


class PickLabelTest(unittest.TestCase):
    def test_default_key_order(self):
        self.assertEqual(pick_label({"target": 1, "class": "b"}), "1")

    def test_falls_back_to_unlabeled(self):
        self.assertEqual(pick_label({"text": "hi"}), "unlabeled")

    def test_custom_key_missing(self):
        self.assertEqual(pick_label({"label": "a"}, "category"), "unlabeled")


class StoreTest(unittest.TestCase):
    def test_roundtrip_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open_store(Path(tmp) / "s.db") as conn:
                written = write_samples(conn, "data.jsonl", [
                    {"label": "a"}, {"label": "a"}, {"label": "b"},
                ])
                self.assertEqual(written, 3)
                self.assertEqual(label_counts(conn), {"a": 2, "b": 1})

    def test_drop_by_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open_store(Path(tmp) / "s.db") as conn:
                write_samples(conn, "one.jsonl", [{"label": "a"}])
                write_samples(conn, "two.jsonl", [{"label": "b"}])
                drop_samples(conn, "one.jsonl")
                self.assertEqual(label_counts(conn), {"b": 1})
                drop_samples(conn)
                self.assertEqual(label_counts(conn), {})
