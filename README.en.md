# Korean OCR Model Pack

[한국어](README.md) · English

Korean OCR model pack for File Converter Studio. The models run fully
on-device — no document is sent to a server.

## Download

[ocr model pack zip (22 MB)](https://github.com/bongjoon2/ocr-modelpack/releases/download/v1.0/ocr_.zip)

## Install

1. Download the zip from the link above.
2. Extract it.
3. Place the `ocr_models` folder next to the application executable
   (`FileConverter.exe`).

Inside the archive, `ocr_models` is nested under a top-level folder. The
install tool below picks out just the two model files and puts them in
`ocr_models/` under a folder you choose (standard library only, no network
access).

```
python tools/install_modelpack.py ocr_.zip --target <folder containing the executable>
```

- `--dry-run`: show where files would be written, without writing anything
- `--force`: replace an existing `ocr_models/` install (without it, an
  existing install is left untouched)
- `--expected-sha256 <value>`: abort before extracting if the downloaded
  file's SHA-256 does not match

SHA-256 of the v1.0 asset (`ocr_.zip`, 22,355,380 bytes):

```
992948a5d3cbf48cc1724a02347727bee559e21254aba24dcc0112e537bbb07f
```

```
FileConverter.exe
ocr_models/
  ├── korean_rec.onnx
  └── korean_dict.txt
```

## Contents

| File | Description |
|---|---|
| `korean_rec.onnx` | Korean text recognition model |
| `korean_dict.txt` | Character dictionary for recognition |

## License

- Model: PaddleOCR PP-OCRv4 (Apache 2.0)
- Redistribution is permitted under the Apache 2.0 license — see the
  [LICENSE](LICENSE) file for the full text

## Maintenance

This repository is actively maintained. Model replacements and dictionary
updates are announced as releases.

## Verification tool

You can check that the model file and dictionary match each other:

```
pip install onnx onnxruntime numpy
python tools/verify_modelpack.py ocr_models
```

It checks that both files exist, that the dictionary has no duplicates or
blank lines, that the ONNX graph is valid, that the output class count
matches the dictionary, and that a dummy inference runs end to end, then
reports `RESULT: PASS` or the failures it found.

## Evaluation

See [docs/evaluation.en.md](docs/evaluation.en.md) for the SROIE
field-extraction evaluation harness and measured results
([한국어](docs/evaluation.md)).

```bash
python tools/evaluate_sroie.py predictions.jsonl /path/to/sroie/key
```

Measured results (v5.46, development set 000–499): company 90.0% ·
date 83.8% · total 75.6%, field-average accuracy 83.1%, review rate 18.1%.

## Tool tests

Regression tests for the public tools in `tools/` (install, verify, SROIE
evaluation) run on the standard library only. They build synthetic
archives and folders in a temporary directory, so no real model files are
needed.

```bash
python -m unittest discover -s tests -v
```
