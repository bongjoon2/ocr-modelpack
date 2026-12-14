#!/usr/bin/env python3
"""Install the Korean OCR Model Pack from a downloaded release zip.

The release archive nests the model files under a top-level folder
(``<folder>/ocr_models/korean_rec.onnx``), while the application expects
``ocr_models/`` next to its executable. This tool finds the two model
files anywhere inside the archive and extracts exactly those files to
``<target>/ocr_models/`` -- nothing else from the archive is written.

Standard library only; no network access. It never downloads anything:
pass the zip you already downloaded from the Releases page.

Usage:
    python tools/install_modelpack.py ocr_.zip [--target DIR]
                                      [--expected-sha256 HEX]
                                      [--force] [--dry-run]

    --target DIR          Folder that will contain ``ocr_models/``
                          (default: current directory). Point this at the
                          folder holding the application executable.
    --expected-sha256 HEX Fail before extracting if the archive's SHA-256
                          does not match. The v1.0 asset digest is listed
                          in README.md.
    --force               Replace an existing ``ocr_models/`` install.
                          Without it, an existing install is left alone.
    --dry-run             Report what would be written; write nothing.

Exit code 0 means the model files are in place (or, with --dry-run,
would be). After installing, verify with tools/verify_modelpack.py.
"""

import argparse
import hashlib
import os
import shutil
import sys
import zipfile

EXPECTED_FILES = ("korean_rec.onnx", "korean_dict.txt")


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_members(zf):
    """Locate the two model files inside the archive.

    Accepts any nesting depth (``ocr_models/korean_rec.onnx``,
    ``<top>/ocr_models/korean_rec.onnx``, or flat at the root) and both
    ``/`` and ``\\`` separators. Returns {filename: ZipInfo}; raises
    ValueError listing what is missing or ambiguous.
    """
    found = {}
    for info in zf.infolist():
        if info.is_dir():
            continue
        name = info.filename.replace("\\", "/").rstrip("/")
        base = name.rsplit("/", 1)[-1]
        if base not in EXPECTED_FILES:
            continue
        # Prefer the copy that actually sits in an ocr_models/ folder if
        # the archive somehow carries duplicates.
        in_models_dir = "/ocr_models/" in "/" + name
        previous = found.get(base)
        if previous is None:
            found[base] = (info, in_models_dir)
        elif in_models_dir and not previous[1]:
            found[base] = (info, in_models_dir)
        elif in_models_dir == previous[1]:
            raise ValueError(
                f"archive contains more than one {base}; refusing to guess")
    missing = [name for name in EXPECTED_FILES if name not in found]
    if missing:
        raise ValueError(
            "archive is missing " + ", ".join(missing) +
            " -- is this the model pack release zip?")
    return {name: info for name, (info, _) in found.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Install ocr_models/ from a model pack release zip.")
    parser.add_argument("archive", help="path to the downloaded release zip")
    parser.add_argument("--target", default=".",
                        help="folder to create ocr_models/ in (default: .)")
    parser.add_argument("--expected-sha256", metavar="HEX",
                        help="fail if the archive SHA-256 differs")
    parser.add_argument("--force", action="store_true",
                        help="replace an existing ocr_models/ install")
    parser.add_argument("--dry-run", action="store_true",
                        help="report what would be written; write nothing")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.archive):
        print(f"FAIL: archive not found: {args.archive}")
        return 1

    digest = sha256_of(args.archive)
    print(f"Archive: {args.archive}")
    print(f"SHA-256: {digest}")
    if args.expected_sha256:
        expected = args.expected_sha256.strip().lower().removeprefix("sha256:")
        if digest != expected:
            print(f"FAIL: SHA-256 mismatch, expected {expected}")
            print("The download may be incomplete or a different release; "
                  "nothing was extracted.")
            return 1
        print("OK: SHA-256 matches the expected digest")

    try:
        zf = zipfile.ZipFile(args.archive)
    except zipfile.BadZipFile:
        print("FAIL: not a readable zip archive (incomplete download?)")
        return 1

    with zf:
        try:
            members = find_members(zf)
        except ValueError as exc:
            print(f"FAIL: {exc}")
            return 1

        dest_dir = os.path.join(args.target, "ocr_models")
        existing = [name for name in EXPECTED_FILES
                    if os.path.isfile(os.path.join(dest_dir, name))]
        if existing and not args.force and not args.dry_run:
            print(f"FAIL: {dest_dir} already contains "
                  + ", ".join(existing)
                  + "; re-run with --force to replace it")
            return 1

        for name in EXPECTED_FILES:
            info = members[name]
            dest = os.path.join(dest_dir, name)
            print(f"{'Would write' if args.dry_run else 'Writing'}: "
                  f"{info.filename} -> {dest} ({info.file_size:,} bytes)")
            if args.dry_run:
                continue
            os.makedirs(dest_dir, exist_ok=True)
            # Extract via a temp file so an interrupted run cannot leave a
            # truncated model in place of a working one.
            tmp = dest + ".tmp"
            with zf.open(info) as src, open(tmp, "wb") as out:
                shutil.copyfileobj(src, out)
            if os.path.getsize(tmp) != info.file_size:
                os.remove(tmp)
                print(f"FAIL: extracted size mismatch for {name}; "
                      "archive may be corrupt")
                return 1
            os.replace(tmp, dest)

    if args.dry_run:
        print("RESULT: DRY RUN (nothing written)")
    else:
        print(f"RESULT: INSTALLED to {dest_dir}")
        print("Next: python tools/verify_modelpack.py "
              + dest_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
