#!/usr/bin/env python3
"""Regression tests for the public tools in tools/.

Standard library only. Run from the repository root:

    python -m unittest discover -s tests -v

The install/verify tests build tiny synthetic archives and folders in a
temporary directory; they do not contain or require the real model files.
"""

import hashlib
import importlib.util
import os
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_tool(name):
    path = os.path.join(ROOT, "tools", name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


evaluate = load_tool("evaluate_sroie")
install = load_tool("install_modelpack")
verify = load_tool("verify_modelpack")


class EvaluateSroieTest(unittest.TestCase):
    def test_company_ignores_case_and_punctuation(self):
        self.assertTrue(
            evaluate.field_correct("acme-store!", "ACME STORE", "company"))

    def test_company_allows_small_edit_distance(self):
        # One wrong character in a long name is within the 15% allowance.
        self.assertTrue(evaluate.field_correct(
            "ACME SUPERMARKET", "ACME SUPERMARKFT", "company"))
        self.assertFalse(evaluate.field_correct(
            "OTHER SHOP", "ACME SUPERMARKET", "company"))

    def test_date_text_month_and_two_digit_year(self):
        self.assertEqual(evaluate.norm_date("05 MAR 18"), "05/03/2018")
        self.assertTrue(
            evaluate.field_correct("05 MAR 2018", "05/03/2018", "date"))

    def test_date_mm_dd_swap_only_when_month_exceeds_12(self):
        self.assertEqual(evaluate.norm_date("03/15/2018"), "15/03/2018")
        self.assertEqual(evaluate.norm_date("05/03/2018"), "05/03/2018")

    def test_total_ocr_confusions_and_separators(self):
        self.assertTrue(
            evaluate.field_correct("1,49O.00", "1490.00", "total"))
        self.assertFalse(
            evaluate.field_correct("149.50", "149.00", "total"))

    def test_empty_ground_truth_is_excluded(self):
        self.assertIsNone(evaluate.field_correct("anything", "", "company"))

    def test_summarize_review_and_silent_errors(self):
        rows = [
            {"company_ok": True, "date_ok": True, "total_ok": False,
             "review_company": False, "review_date": False,
             "review_total": True},
            {"company_ok": False, "date_ok": None, "total_ok": True,
             "review_company": False, "review_date": False,
             "review_total": False},
        ]
        summary = evaluate.summarize(rows)
        self.assertEqual(summary["company"]["n"], 2)
        self.assertEqual(summary["date"]["n"], 1)  # empty GT excluded
        self.assertEqual(summary["total"]["review"], 1)
        # The wrong company was not flagged: exactly one silent error.
        self.assertEqual(summary["company"]["silent"], 1)
        self.assertEqual(summary["all_three"]["n"], 1)
        self.assertIn("field average", evaluate.render_markdown(summary))


def make_archive(path, members):
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)


class InstallModelpackTest(unittest.TestCase):
    def test_install_nested_archive_extracts_only_model_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(tmp, "pack.zip")
            make_archive(archive, {
                "top/ocr_models/korean_rec.onnx": b"synthetic-model",
                "top/ocr_models/korean_dict.txt": "a\nb\n",
                "top/README.txt": "not extracted",
            })
            target = os.path.join(tmp, "app")
            self.assertEqual(
                install.main([archive, "--target", target]), 0)
            with open(os.path.join(target, "ocr_models",
                                   "korean_rec.onnx"), "rb") as f:
                self.assertEqual(f.read(), b"synthetic-model")
            self.assertFalse(os.path.exists(
                os.path.join(target, "ocr_models", "README.txt")))

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(tmp, "pack.zip")
            make_archive(archive, {
                "ocr_models/korean_rec.onnx": b"m",
                "ocr_models/korean_dict.txt": "a\n",
            })
            target = os.path.join(tmp, "app")
            self.assertEqual(install.main(
                [archive, "--target", target, "--dry-run"]), 0)
            self.assertFalse(os.path.exists(target))

    def test_refuses_overwrite_without_force_and_sha_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(tmp, "pack.zip")
            make_archive(archive, {
                "ocr_models/korean_rec.onnx": b"m",
                "ocr_models/korean_dict.txt": "a\n",
            })
            target = os.path.join(tmp, "app")
            self.assertEqual(
                install.main([archive, "--target", target]), 0)
            self.assertEqual(
                install.main([archive, "--target", target]), 1)
            self.assertEqual(install.main(
                [archive, "--target", target, "--force"]), 0)
            with open(archive, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            self.assertEqual(install.main(
                [archive, "--target", target, "--force",
                 "--expected-sha256", digest]), 0)
            self.assertEqual(install.main(
                [archive, "--target", target, "--force",
                 "--expected-sha256", "0" * 64]), 1)

    def test_missing_and_ambiguous_members_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(tmp, "pack.zip")
            make_archive(archive, {"ocr_models/korean_rec.onnx": b"m"})
            with zipfile.ZipFile(archive) as zf:
                with self.assertRaises(ValueError):
                    install.find_members(zf)

            make_archive(archive, {
                "a/ocr_models/korean_rec.onnx": b"m1",
                "b/ocr_models/korean_rec.onnx": b"m2",
                "a/ocr_models/korean_dict.txt": "a\n",
            })
            with zipfile.ZipFile(archive) as zf:
                with self.assertRaises(ValueError):
                    install.find_members(zf)


class VerifyModelpackTest(unittest.TestCase):
    def test_load_dict_reports_blank_and_duplicate_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "korean_dict.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("a\n\nb\na\n")
            chars, problems = verify.load_dict(path)
            self.assertEqual(chars, ["a", "b", "a"])
            self.assertEqual(len(problems), 2)

    def test_check_files_missing_and_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(verify.check_files(tmp))
            for name in verify.EXPECTED_FILES:
                with open(os.path.join(tmp, name), "wb") as f:
                    f.write(b"x")
            self.assertTrue(verify.check_files(tmp))
            with open(os.path.join(tmp, "korean_dict.txt"), "wb"):
                pass
            self.assertFalse(verify.check_files(tmp))


if __name__ == "__main__":
    unittest.main()
