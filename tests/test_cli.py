import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from heatguard.cli import main, run_batch


def run_cli(argv):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class TestAssessCommand(unittest.TestCase):
    def test_assess_text_output(self):
        code, out, _ = run_cli(
            ["assess", "--temp-c", "35", "--humidity", "60",
             "--activity", "moderate"]
        )
        self.assertEqual(code, 0)
        self.assertIn("Heat index", out)
        self.assertIn("Danger", out)
        self.assertIn("not medical advice", out)
        self.assertIn("Emergency symptoms", out)

    def test_assess_json_output(self):
        code, out, _ = run_cli(
            ["assess", "--temp-c", "30", "--humidity", "70",
             "--activity", "heavy", "--no-acclimatized", "--json"]
        )
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["activity"], "heavy")
        self.assertFalse(data["acclimatized"])
        self.assertAlmostEqual(data["heat_index_c"], 35.0, delta=0.5)
        self.assertEqual(data["category"], "extreme_caution")
        self.assertIn("emergency_symptoms", data)
        self.assertIn("disclaimer", data)

    def test_assess_acclimatized_flag(self):
        code, out, _ = run_cli(
            ["assess", "--temp-c", "30", "--humidity", "70",
             "--acclimatized", "--json"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["acclimatized"])

    def test_assess_invalid_input_returns_error_code(self):
        code, _, err = run_cli(
            ["assess", "--temp-c", "99", "--humidity", "50"]
        )
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_assess_invalid_humidity_returns_error_code(self):
        code, _, err = run_cli(
            ["assess", "--temp-c", "30", "--humidity", "150"]
        )
        self.assertEqual(code, 2)
        self.assertIn("humidity", err)


class TestBatchCommand(unittest.TestCase):
    def _write_csv(self, content):
        handle = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        )
        handle.write(content)
        handle.close()
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return handle.name

    def test_batch_processes_valid_rows(self):
        path = self._write_csv(
            "temp_c,humidity,activity,acclimatized\n"
            "30,70,moderate,true\n"
            "35,60,heavy,false\n"
            "25,50,light,yes\n"
        )
        summary = run_batch(path)
        self.assertEqual(summary["rows_processed"], 3)
        self.assertEqual(summary["rows_skipped"], 0)
        self.assertEqual(summary["highest_category"], "danger")
        self.assertEqual(sum(summary["category_counts"].values()), 3)

    def test_batch_skips_and_reports_bad_rows(self):
        path = self._write_csv(
            "temp_c,humidity,activity,acclimatized\n"
            "30,70,moderate,true\n"
            "hot,70,moderate,true\n"
            "30,150,moderate,true\n"
            "30,70,sprinting,true\n"
            ",70,moderate,true\n"
        )
        summary = run_batch(path)
        self.assertEqual(summary["rows_processed"], 1)
        self.assertEqual(summary["rows_skipped"], 4)
        self.assertEqual(len(summary["errors"]), 4)
        self.assertTrue(all("line" in error for error in summary["errors"]))

    def test_batch_optional_columns_default(self):
        path = self._write_csv("temp_c,humidity\n30,70\n")
        summary = run_batch(path)
        self.assertEqual(summary["rows_processed"], 1)
        self.assertEqual(summary["results"][0]["activity"], "moderate")
        self.assertTrue(summary["results"][0]["acclimatized"])

    def test_batch_missing_required_column(self):
        path = self._write_csv("temp_c,activity\n30,light\n")
        with self.assertRaises(ValueError):
            run_batch(path)

    def test_batch_cli_json(self):
        path = self._write_csv(
            "temp_c,humidity\n30,70\nbad,row\n"
        )
        code, out, _ = run_cli(["batch", path, "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["rows_processed"], 1)
        self.assertEqual(data["rows_skipped"], 1)

    def test_batch_cli_text(self):
        path = self._write_csv("temp_c,humidity\n35,60\n")
        code, out, _ = run_cli(["batch", path])
        self.assertEqual(code, 0)
        self.assertIn("batch summary", out)
        self.assertIn("Rows processed : 1", out)

    def test_batch_all_rows_bad_returns_nonzero(self):
        path = self._write_csv("temp_c,humidity\nbad,row\n")
        code, out, _ = run_cli(["batch", path])
        self.assertEqual(code, 1)
        self.assertIn("Rows skipped   : 1", out)

    def test_batch_missing_file_returns_error_code(self):
        code, _, err = run_cli(["batch", "/nonexistent/readings.csv"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
