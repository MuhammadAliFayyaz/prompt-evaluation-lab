"""Standard-library tests; every test is offline."""
import csv
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluate import (
    BASE_DIR, MOCK_OUTPUTS, evaluate, load_tickets, main, parse_response,
    spreadsheet_value, summarize, write_csv,
)


class TestParsing(unittest.TestCase):
    def test_valid_schema(self):
        self.assertEqual(parse_response('{"category":"billing"}'), (True, True, "billing", ""))

    def test_invalid_json(self):
        self.assertEqual(parse_response("billing")[:2], (False, False))

    def test_nonstandard_json_constant_fails(self):
        self.assertEqual(parse_response('{"category":NaN}')[:2], (False, False))

    def test_spreadsheet_safety(self):
        self.assertEqual(spreadsheet_value("=1+1"), "'=1+1")
        self.assertEqual(spreadsheet_value("billing"), "billing")

    def test_json_valid_but_wrong_schema(self):
        for text in ('["billing"]', '{"label":"billing"}',
                     '{"category":"billing","extra":true}', '{"category":[]}',
                     '{"category":"Billing"}', '{"category":"refund"}'):
            with self.subTest(text=text):
                self.assertEqual(parse_response(text)[:2], (True, False))


class TestEvaluation(unittest.TestCase):
    def setUp(self):
        self.tickets = load_tickets(BASE_DIR / "tickets.json")
        self.rows = evaluate(
            self.tickets,
            lambda name, _prompt, ticket: MOCK_OUTPUTS[name][ticket["id"]],
            "mock",
        )

    def test_mock_metrics(self):
        result = summarize(self.rows)
        self.assertEqual(len(self.rows), 16)
        self.assertEqual(result["basic"]["json_rate"], 6 / 8)
        self.assertEqual(result["basic"]["schema_rate"], 5 / 8)
        self.assertEqual(result["basic"]["accuracy"], 4 / 8)
        self.assertEqual(result["structured"]["accuracy"], 7 / 8)
        self.assertEqual(result["structured"]["schema_rate"], 1.0)

    def test_error_is_counted_not_dropped(self):
        def fail(*_args):
            raise RuntimeError("Test failure")
        rows = evaluate(self.tickets[:1], fail, "mock")
        result = summarize(rows)
        self.assertEqual(result["basic"]["request_errors"], 1)
        self.assertEqual(result["basic"]["accuracy"], 0.0)
        self.assertEqual(rows[0]["status"], "request error")

    def test_csv_saved_with_all_attempts(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "results.csv"
            write_csv(self.rows, output)
            with output.open(encoding="utf-8", newline="") as file:
                records = list(csv.DictReader(file))
            self.assertEqual(len(records), 16)
            self.assertEqual(records[0]["expected"], "billing")
            self.assertIn("raw_output", records[0])

    def test_live_rejects_paid_model_without_network(self):
        settings = {"OPENROUTER_API_KEY": "fake-key-for-test",
                    "OPENROUTER_MODEL": "vendor/paid-model"}
        with patch.dict(os.environ, settings):
            with patch("evaluate.call_openrouter", side_effect=AssertionError("no network")):
                with patch("sys.stderr"):
                    with self.assertRaises(SystemExit) as result:
                        main(["--live"])
                    self.assertEqual(result.exception.code, 2)

    def test_cli_default_never_requests_api(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("evaluate.call_openrouter", side_effect=AssertionError("no network")):
                with patch("builtins.print"):
                    self.assertEqual(main(["--output", str(Path(folder) / "report.csv")]), 0)


if __name__ == "__main__":
    unittest.main()
