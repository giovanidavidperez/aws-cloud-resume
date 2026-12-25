"""Unit tests for backend/app.py (no AWS account or network needed)."""

import json
import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

# Make "backend/" importable when running from the repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# If boto3 isn't installed, stub it so the tests still run
try:
    import boto3  # noqa: F401
except ImportError:  # pragma: no cover
    sys.modules["boto3"] = MagicMock()

os.environ.setdefault("TABLE_NAME", "TestVisitorTable")

import app  # noqa: E402


def http_event(method):
    """Minimal API Gateway HTTP API (payload format 2.0) event."""
    return {"requestContext": {"http": {"method": method, "path": "/visitors"}}}


class VisitorCountTests(unittest.TestCase):
    def setUp(self):
        self.table = MagicMock()
        patcher = patch.object(app.dynamodb, "Table", return_value=self.table)
        self.mock_table_factory = patcher.start()
        self.addCleanup(patcher.stop)

    def test_post_increments_count_atomically(self):
        self.table.update_item.return_value = {"Attributes": {"count": Decimal("42")}}

        response = app.lambda_handler(http_event("POST"), None)

        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"]), {"count": 42})
        self.mock_table_factory.assert_called_with(app.TABLE_NAME)

        kwargs = self.table.update_item.call_args.kwargs
        self.assertEqual(kwargs["Key"], {"id": app.COUNTER_ID})
        self.assertTrue(kwargs["UpdateExpression"].startswith("ADD"))
        self.assertEqual(kwargs["ExpressionAttributeValues"], {":inc": 1})
        self.assertEqual(kwargs["ReturnValues"], "UPDATED_NEW")

    def test_response_has_json_and_cors_headers(self):
        self.table.update_item.return_value = {"Attributes": {"count": Decimal("1")}}

        response = app.lambda_handler(http_event("POST"), None)
        headers = response["headers"]

        self.assertEqual(headers["Content-Type"], "application/json")
        self.assertEqual(headers["Access-Control-Allow-Origin"], "*")
        self.assertIn("POST", headers["Access-Control-Allow-Methods"])
        self.assertIsInstance(response["body"], str)

    def test_get_reads_count_without_incrementing(self):
        self.table.get_item.return_value = {"Item": {"id": "visitors", "count": Decimal("7")}}

        response = app.lambda_handler(http_event("GET"), None)

        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"]), {"count": 7})
        self.table.update_item.assert_not_called()

    def test_get_returns_zero_when_no_visits_yet(self):
        self.table.get_item.return_value = {}

        response = app.lambda_handler(http_event("GET"), None)

        self.assertEqual(json.loads(response["body"]), {"count": 0})

    def test_options_preflight_returns_cors_headers(self):
        response = app.lambda_handler(http_event("OPTIONS"), None)

        self.assertEqual(response["statusCode"], 200)
        self.assertIn("Access-Control-Allow-Origin", response["headers"])
        self.table.update_item.assert_not_called()

    def test_error_returns_500_with_friendly_message(self):
        self.table.update_item.side_effect = Exception("DynamoDB unavailable")

        with self.assertLogs(level="ERROR"):
            response = app.lambda_handler(http_event("POST"), None)

        self.assertEqual(response["statusCode"], 500)
        self.assertEqual(
            json.loads(response["body"]),
            {"error": "Could not load the visitor count"},
        )
        self.assertEqual(response["headers"]["Access-Control-Allow-Origin"], "*")

    def test_rest_api_style_event_is_supported(self):
        self.table.get_item.return_value = {"Item": {"count": Decimal("3")}}

        response = app.lambda_handler({"httpMethod": "GET"}, None)

        self.assertEqual(json.loads(response["body"]), {"count": 3})


if __name__ == "__main__":
    unittest.main()
