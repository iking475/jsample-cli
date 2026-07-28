"""Sample jsonl rows with a fixed seed and report label balance."""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from store import open_store, pick_label, write_samples


def read_jsonl(path):
    """Read a jsonl file into a list of objects, skipping blank lines."""
    rows = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {number}: {exc.msg}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"line {number}: expected a json object")
            rows.append(row)
    return rows


def sample_rows(rows, n, seed):
    """Pick n rows with a seeded rng, keeping the original order."""
    if n >= len(rows):
        return list(rows)
    rng = random.Random(seed)
    picked = rng.sample(range(len(rows)), n)
    return [rows[i] for i in sorted(picked)]


def balance(rows, key=None):
    """Count rows per label, sorted by label name."""
    counts = {}
    for row in rows:
        label = pick_label(row, key)
        counts[label] = counts.get(label, 0) + 1
    return dict(sorted(counts.items()))


def format_balance(counts, total):
    lines = []
    for label, count in counts.items():
        share = count / total if total else 0.0
        lines.append(f"{label:<16} {count:>6}  {share:6.1%}")
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(prog="jsample", description=__doc__)
    parser.add_argument("source", help="input jsonl file")
    parser.add_argument("--n", type=int, default=500, help="rows to sample")
    parser.add_argument("--seed", type=int, default=42, help="sampling seed")
    parser.add_argument("--label-key", default=None, help="field holding the label")
    parser.add_argument("--out", default=None, help="write sampled rows here")
    parser.add_argument("--db", default=None, help="sqlite file for the sample store")
    parser.add_argument("--quiet", action="store_true", help="skip the balance report")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.n < 0:
        print("jsample: --n must be zero or greater", file=sys.stderr)
        return 2
    try:
        rows = read_jsonl(args.source)
    except (OSError, ValueError) as exc:
        print(f"jsample: {exc}", file=sys.stderr)
        return 1
    picked = sample_rows(rows, args.n, args.seed)
    if args.out:
        with Path(args.out).open("w", encoding="utf-8") as handle:
            for row in picked:
                handle.write(json.dumps(row, sort_keys=True) + "\n")
    if args.db:
        with open_store(args.db) as conn:
            write_samples(conn, args.source, picked, args.label_key)
    if not args.quiet:
        counts = balance(picked, args.label_key)
        print(f"sampled {len(picked)} of {len(rows)} rows (seed {args.seed})")
        print(format_balance(counts, len(picked)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
