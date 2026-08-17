# jsample-cli

Pull a reproducible sample out of a jsonl dataset, dump it to a new file, and
keep the sampled rows in sqlite so the balance can be re-queried later.

## quick start

```sh
python jsample.py data.jsonl --n 500 --seed 42 --out sample.jsonl --db samples.db
```

sample output:

```
sampled 500 of 8120 rows (seed 42)
positive            263   52.6%
negative            221   44.2%
unlabeled            16    3.2%
```

## flags

| flag | default | what it does |
| --- | --- | --- |
| `source` | required | input jsonl file |
| `--n` | `500` | rows to keep; larger than the file keeps everything |
| `--seed` | `42` | seed for `random.Random`; same seed, same rows |
| `--label-key` | auto | field to group by, otherwise `label`, `target`, `class`, `category` |
| `--out` | off | write the sampled rows back out as jsonl |
| `--db` | off | sqlite file holding the sample store |
| `--quiet` | off | skip the balance report |

## exit codes

| code | meaning |
| --- | --- |
| `0` | sample written, report printed |
| `1` | unreadable file or a line that is not a json object |
| `2` | `--n` below zero |

## the sqlite store

`--db` creates one table, `samples(id, source, label, payload)`, with an index
on `label`. the payload column keeps the row as json text so nothing is lost
on the way in. re-running against the same file appends a new sample set;
`store.drop_samples(conn, source)` clears one source at a time.

## tests

```sh
python -m unittest discover -s tests -v
```
