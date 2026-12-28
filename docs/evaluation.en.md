# SROIE Evaluation

[한국어](evaluation.md) · English

Results measured with the evaluation harness in this repository
(`tools/evaluate_sroie.py`). The harness takes a predictions file and the
SROIE ground-truth key files and computes per-field accuracy, review
rate, and silent-error rate. The scoring rules (how company, date, and
total are judged) are documented at the top of the harness file.

## Using the harness

```bash
python tools/evaluate_sroie.py predictions.jsonl /path/to/sroie/key
python tools/evaluate_sroie.py predictions.jsonl /path/to/sroie/key --json-out summary.json
```

- `predictions.jsonl`: one row per receipt image, in the format
  `{"n": 0, "company": "...", "date": "...", "total": "...",
  "review": {"company": false, ...}}`.
- The SROIE ground-truth key files (`<n:03d>.json`) are not included in
  this repository. Obtain the SROIE dataset from its official source and
  point the harness at its key folder.
- No extractor or model is included in this repository. The harness
  scores a predictions file from any OCR + field-extraction pipeline.

## Measured results

Measurement conditions: internal pipeline v5.46, SROIE development set
images 000–499, PP-OCRv6 OCR line input. Images whose ground-truth field
is empty are excluded from that field (which is why the total field has
n=499).

| field | n | correct | accuracy | review | review rate | silent errors | silent rate |
|---|---|---|---|---|---|---|---|
| company | 500 | 450 | 90.0% | 101 | 20.2% | 13 | 2.6% |
| date | 500 | 419 | 83.8% | 63 | 12.6% | 18 | 3.6% |
| total | 499 | 377 | 75.6% | 107 | 21.4% | 64 | 12.8% |
| **field average** | 1499 | 1246 | 83.1% | 271 | 18.1% | 95 | 6.3% |
| **all three correct** | 499 | 281 | 56.3% | | | | |

- Targets: 90% field accuracy and a review rate of 15% or below. So far
  only the company field meets its accuracy target; the date and total
  fields and the review rate do not yet meet theirs.
- Silent errors (wrong, but not flagged for review either) are most
  frequent in the total field (64 cases, 12.8%).
- This table contains only values actually measured under the conditions
  above. Values for conditions that were not measured are left blank,
  not filled in with estimates.

## Reproducing

The table above can be reproduced with `tools/evaluate_sroie.py`: the
same predictions file and ground-truth files produce the same summary.
