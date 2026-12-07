#!/usr/bin/env python3
"""SROIE receipt field-extraction evaluation harness.

Scores a predictions file against SROIE ground-truth key files and prints
a Markdown results table. Standard library only.

This harness scores predictions; it does not contain any extractor or model.
Bring your own predictions file (see the input format below) produced by
whatever OCR + field-extraction pipeline you want to measure.

Usage:
    python tools/evaluate_sroie.py predictions.jsonl /path/to/sroie/key [--json-out summary.json]

Predictions format (JSONL, one row per receipt image):
    {"n": 0, "company": "ACME STORE", "date": "12/03/2018", "total": "149.00",
     "review": {"company": false, "date": false, "total": true}}

    - "n" is the image index; the ground-truth file is "<n:03d>.json" in the
      key directory, with "company", "date" and "total" fields.
    - "review" flags are optional (default false). A field flagged for review
      means the pipeline itself was unsure about that prediction.
    - A missing or empty prediction counts as incorrect (unless the
      ground-truth field is also empty, in which case the field is excluded
      from that image's scoring). A prediction whose ground-truth file is
      missing entirely is skipped with a warning.

Scoring rules (the benchmark definition used for the results in
docs/evaluation.md):
    - company: case- and punctuation-insensitive match; otherwise correct
      when the edit distance is at most 15% of the ground-truth length.
    - date: equal after normalizing to DD/MM/YYYY. Text months
      ("05 MAR 2018") are recognized, 2-digit years become 20xx, and
      MM/DD is swapped to DD/MM when the month value exceeds 12.
    - total: equal as a number within 0.005, after stripping commas/spaces
      and mapping common OCR confusions (I/l/| -> 1, O/o -> 0, S -> 5,
      B -> 8, G -> 6, Z -> 2).

Reported metrics, per field and as a field average:
    - accuracy: correct / scored images
    - review rate: predictions flagged for human review / scored images
    - silent-error rate: incorrect AND not flagged for review / scored images
      (the dangerous case: a wrong value that nobody is asked to check)

SROIE ground-truth key files are NOT included in this repository; obtain the
SROIE dataset from its official source and point --key-dir at its key folder.
"""

import argparse
import json
import os
import re
import sys

FIELDS = ("company", "date", "total")

MONTHS = {"jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05",
          "jun": "06", "jul": "07", "aug": "08", "sep": "09", "oct": "10",
          "nov": "11", "dec": "12"}

# Letters that OCR commonly confuses with digits (number context only).
NUMBER_CONFUSIONS = {"I": "1", "l": "1", "|": "1",
                     "O": "0", "o": "0",
                     "S": "5", "s": "5",
                     "B": "8", "b": "8",
                     "G": "6", "g": "6",
                     "Z": "2", "z": "2"}


def squash(text):
    """Aggressive normalization for company matching: lowercase alphanumerics only."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1,
                         prev[j - 1] + (0 if a[i - 1] == b[j - 1] else 1))
        prev = cur
    return prev[len(b)]


def field_correct(pred, gt, field):
    """True when a prediction matches the ground truth under the rules above."""
    pred = (pred or "").strip()
    gt = (gt or "").strip()
    if not gt:
        return None  # empty ground truth: excluded from scoring
    if field == "company":
        p, g = squash(pred), squash(gt)
        if not g:
            return False
        if p == g:
            return True
        return edit_distance(p, g) / max(len(g), 1) <= 0.15
    if field == "date":
        return norm_date(pred) == norm_date(gt)
    if field == "total":
        try:
            return abs(float(norm_num(pred) or 0) - float(norm_num(gt) or 0)) < 0.005
        except ValueError:
            return False
    return False


def norm_num(text):
    text = "".join(NUMBER_CONFUSIONS.get(ch, ch) for ch in (text or ""))
    text = text.replace(",", "").replace(" ", "")
    m = re.search(r"\d+\.?\d*", text)
    return m.group(0) if m else ""


def norm_date(text):
    s = (text or "").strip().replace("-", "/").replace(".", "/")
    m = re.match(r"(\d{1,2})\s*([a-z]{3,9})\s*(\d{2,4})", s, re.I)
    if m:
        d, mon, y = m.groups()
        mon = MONTHS.get(mon[:3].lower(), "00")
        if len(y) == 2:
            y = "20" + y
        return f"{d.zfill(2)}/{mon}/{y}"
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", s)
    if m:
        d, mo, y = m.groups()
        if len(y) == 2:
            y = "20" + y
        if int(mo) > 12 and int(d) <= 12:  # MM/DD swap
            d, mo = mo, d
        return f"{d.zfill(2)}/{mo.zfill(2)}/{y}"
    return s


def summarize(rows):
    def per_field(field):
        scored = [r for r in rows if r[field + "_ok"] is not None]
        n = len(scored)
        ok = sum(r[field + "_ok"] for r in scored)
        review = sum(r["review_" + field] for r in scored)
        silent = sum((not r[field + "_ok"]) and (not r["review_" + field])
                     for r in scored)
        return {"n": n, "ok": ok, "acc": ok / n if n else 0.0,
                "review": review, "review_rate": review / n if n else 0.0,
                "silent": silent, "silent_rate": silent / n if n else 0.0}

    summary = {f: per_field(f) for f in FIELDS}
    total_n = sum(summary[f]["n"] for f in FIELDS)
    summary["field_avg_acc"] = (
        sum(summary[f]["ok"] for f in FIELDS) / total_n if total_n else 0.0)
    summary["review_rate_field_avg"] = (
        sum(summary[f]["review"] for f in FIELDS) / total_n if total_n else 0.0)
    summary["silent_rate_field_avg"] = (
        sum(summary[f]["silent"] for f in FIELDS) / total_n if total_n else 0.0)
    complete = [r for r in rows
                if all(r[f + "_ok"] is not None for f in FIELDS)]
    summary["all_three"] = {
        "n": len(complete),
        "ok": sum(1 for r in complete
                  if all(r[f + "_ok"] for f in FIELDS)),
    }
    summary["all_three"]["acc"] = (
        summary["all_three"]["ok"] / summary["all_three"]["n"]
        if summary["all_three"]["n"] else 0.0)
    return summary


def render_markdown(summary):
    lines = ["| field | n | correct | accuracy | review | review rate | silent errors | silent rate |",
             "|---|---|---|---|---|---|---|---|"]
    for f in FIELDS:
        s = summary[f]
        lines.append(f"| {f} | {s['n']} | {s['ok']} | {s['acc']:.1%} | "
                     f"{s['review']} | {s['review_rate']:.1%} | "
                     f"{s['silent']} | {s['silent_rate']:.1%} |")
    lines.append(f"| **field average** | {sum(summary[f]['n'] for f in FIELDS)} | "
                 f"{sum(summary[f]['ok'] for f in FIELDS)} | "
                 f"{summary['field_avg_acc']:.1%} | "
                 f"{sum(summary[f]['review'] for f in FIELDS)} | "
                 f"{summary['review_rate_field_avg']:.1%} | "
                 f"{sum(summary[f]['silent'] for f in FIELDS)} | "
                 f"{summary['silent_rate_field_avg']:.1%} |")
    a = summary["all_three"]
    lines.append(f"| **all three correct** | {a['n']} | {a['ok']} | {a['acc']:.1%} | "
                 f"| | | |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("predictions", help="predictions JSONL file")
    ap.add_argument("key_dir", help="directory of SROIE key JSON files (<n:03d>.json)")
    ap.add_argument("--json-out", help="also write the summary as JSON")
    args = ap.parse_args(argv)

    rows = []
    skipped = 0
    with open(args.predictions, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            pred = json.loads(line)
            n = pred["n"]
            key_path = os.path.join(args.key_dir, f"{n:03d}.json")
            if not os.path.exists(key_path):
                print(f"warning: no ground-truth file for image {n}, skipped",
                      file=sys.stderr)
                skipped += 1
                continue
            with open(key_path, encoding="utf-8") as kf:
                key = json.load(kf)
            row = {"n": n}
            review = pred.get("review") or {}
            for field in FIELDS:
                gt = (key.get(field, "") or "").strip()
                row[field + "_gt"] = gt
                row[field + "_pred"] = pred.get(field, "") or ""
                row["review_" + field] = bool(review.get(field, False))
                row[field + "_ok"] = (
                    None if not gt
                    else bool(field_correct(row[field + "_pred"], gt, field)))
            rows.append(row)

    summary = summarize(rows)
    if skipped:
        print(f"skipped {skipped} prediction(s) with no ground-truth file",
              file=sys.stderr)
    print(render_markdown(summary))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=1)
        print(f"\nsummary written to {args.json_out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
