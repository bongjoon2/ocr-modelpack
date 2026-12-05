#!/usr/bin/env python3
"""Verify an ocr_models folder from the Korean OCR Model Pack.

Checks, in order:
  1. Both files exist and are non-empty.
  2. The dictionary parses: one character per line, no duplicates,
     no blank lines inside the file.
  3. The ONNX model parses and its output class count matches the
     dictionary (dict entries + CTC blank + space token).
  4. If onnxruntime is installed, a dummy inference runs end to end.

Usage:
    python verify_modelpack.py [path-to-ocr_models]

Exit code 0 means every check passed.
"""
import os
import sys

EXPECTED_FILES = ("korean_rec.onnx", "korean_dict.txt")


def fail(msg):
    print(f"FAIL: {msg}")
    return False


def check_files(folder):
    ok = True
    for name in EXPECTED_FILES:
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            ok = fail(f"missing file: {name}")
        elif os.path.getsize(path) == 0:
            ok = fail(f"empty file: {name}")
        else:
            print(f"OK: {name} ({os.path.getsize(path):,} bytes)")
    return ok


def load_dict(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    chars = []
    seen = set()
    problems = []
    for i, line in enumerate(lines, 1):
        if line == "":
            problems.append(f"blank line at {i}")
            continue
        if line in seen:
            problems.append(f"duplicate entry {line!r} at line {i}")
        seen.add(line)
        chars.append(line)
    return chars, problems


def check_model(folder, dict_count):
    path = os.path.join(folder, "korean_rec.onnx")
    try:
        import onnx
    except ImportError:
        print("SKIP: 'onnx' package not installed - graph check skipped "
              "(pip install onnx onnxruntime for full verification)")
        return True
    model = onnx.load(path)
    onnx.checker.check_model(model)
    out = model.graph.output[0]
    dims = [d.dim_value for d in out.type.tensor_type.shape.dim]
    print(f"OK: ONNX graph valid, output shape {dims}")
    # CTC recognition head: last dim = classes.
    # PaddleOCR convention: classes = dict chars + blank + space.
    if dims and dims[-1]:
        expected = dict_count + 2
        if dims[-1] == expected:
            print(f"OK: class count {dims[-1]} == dict {dict_count} + blank + space")
        else:
            return fail(f"class count {dims[-1]} != dict {dict_count} + 2 "
                        f"(expected {expected}) - model and dictionary do not match")
    return True


def check_inference(folder):
    try:
        import onnxruntime as ort
        import numpy as np
    except ImportError:
        print("SKIP: onnxruntime/numpy not installed - inference check skipped")
        return True
    sess = ort.InferenceSession(os.path.join(folder, "korean_rec.onnx"),
                                providers=["CPUExecutionProvider"])
    inp = sess.get_inputs()[0]
    print(f"OK: session created, input {inp.name} {inp.shape} {inp.type}")
    # PP-OCR rec input is dynamic (batch, 3, 48, width); fix a test width.
    shape = [1 if (d is None or isinstance(d, str)) else d for d in inp.shape]
    if len(shape) == 4:
        shape[3] = 320
    x = np.zeros(shape, dtype=np.float32)
    out = sess.run(None, {inp.name: x})[0]
    print(f"OK: dummy inference ran, output shape {out.shape}")
    return True


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "ocr_models"
    if not os.path.isdir(folder):
        print(f"FAIL: folder not found: {folder}")
        return 1
    print(f"Verifying model pack in: {folder}")
    ok = check_files(folder)
    chars, problems = load_dict(os.path.join(folder, "korean_dict.txt"))
    for p in problems:
        ok = fail(f"dictionary: {p}")
    if not problems:
        print(f"OK: dictionary parses, {len(chars)} characters, no duplicates")
    ok = check_model(folder, len(chars)) and ok
    ok = check_inference(folder) and ok
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
