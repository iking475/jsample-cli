import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import jsample


def write_rows(path, rows):
    with Path(path).open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


class ReadJsonlTest(unittest.TestCase):
    def test_skips_blank_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.jsonl"
            write_rows(path, [{"label": "a"}, {"label": "b"}])
            with path.open("a", encoding="utf-8") as handle:
                handle.write("\n")
            self.assertEqual(len(jsample.read_jsonl(path)), 2)

    def test_reports_bad_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text("{not json}\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                jsample.read_jsonl(path)


class SampleRowsTest(unittest.TestCase):
    def test_same_seed_same_rows(self):
        rows = [{"i": i} for i in range(50)]
        self.assertEqual(
            jsample.sample_rows(rows, 10, 42),
            jsample.sample_rows(rows, 10, 42),
        )

    def test_different_seed_differs(self):
        rows = [{"i": i} for i in range(80)]
        self.assertNotEqual(
            jsample.sample_rows(rows, 12, 1),
            jsample.sample_rows(rows, 12, 2),
        )

    def test_oversized_request_keeps_everything(self):
        rows = [{"i": i} for i in range(5)]
        self.assertEqual(jsample.sample_rows(rows, 99, 7), rows)


class BalanceTest(unittest.TestCase):
    def test_counts_labels(self):
        rows = [{"label": "a"}, {"label": "b"}, {"label": "a"}]
        self.assertEqual(jsample.balance(rows), {"a": 2, "b": 1})

    def test_custom_key(self):
        rows = [{"target": 0}, {"target": 1}, {"target": 0}]
        self.assertEqual(jsample.balance(rows, "target"), {"0": 2, "1": 1})


class MainTest(unittest.TestCase):
    def test_writes_sample_and_db(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data.jsonl"
            out = Path(tmp) / "sample.jsonl"
            db = Path(tmp) / "samples.db"
            write_rows(source, [{"label": "x", "i": i} for i in range(20)])
            code = jsample.main([
                str(source), "--n", "5", "--seed", "3",
                "--out", str(out), "--db", str(db), "--quiet",
            ])
            self.assertEqual(code, 0)
            self.assertEqual(len(out.read_text(encoding="utf-8").splitlines()), 5)
            self.assertTrue(db.exists())

    def test_missing_file_exits_one(self):
        self.assertEqual(jsample.main(["/nope/missing.jsonl", "--quiet"]), 1)

    def test_negative_n_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data.jsonl"
            write_rows(source, [{"label": "a"}])
            self.assertEqual(jsample.main([str(source), "--n", "-1"]), 2)
