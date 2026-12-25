"""Visitor counter Lambda handler for the AWS Cloud Resume project.

Routes (API Gateway HTTP API):
  POST /visitors  -> atomically increments the visitor count and returns it
  GET  /visitors  -> returns the current visitor count without changing it

The count is stored as a single DynamoDB item:
  { "id": "visitors", "count": <number> }
"""

import json
import logging
import os
from decimal import Decimal

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Configuration comes from environment variables set in template.yaml
TABLE_NAME = os.environ.get("TABLE_NAME", "VisitorCount")
COUNTER_ID = os.environ.get("COUNTER_ID", "visitors")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")

# Created once per Lambda container and reused across warm invocations
# AWS_REGION is always set inside Lambda; the fallback keeps local runs and tests working
dynamodb = boto3.resource("dynamodb", region_name=os.environ.get("AWS_REGION", "us-east-1"))


def _response(status_code, body):
    """Build an API Gateway-compatible JSON response with CORS headers."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body),
    }


def _get_method(event):
    """Read the HTTP method from an HTTP API (v2) or REST API (v1) event."""
    event = event or {}
    http = (event.get("requestContext") or {}).get("http") or {}
    return (http.get("method") or event.get("httpMethod") or "POST").upper()


def _to_int(value):
    """DynamoDB numbers come back as Decimal; convert them to a plain int."""
    if isinstance(value, Decimal):
        return int(value)
    return int(value or 0)


def increment_count(table):
    """Atomically add 1 to the counter (creates the item if it doesn't exist)."""
    result = table.update_item(
        Key={"id": COUNTER_ID},
        UpdateExpression="ADD #count :inc",
        ExpressionAttributeNames={"#count": "count"},
        ExpressionAttributeValues={":inc": 1},
        ReturnValues="UPDATED_NEW",
    )
    return _to_int(result["Attributes"]["count"])


def read_count(table):
    """Return the current counter value (0 if nobody has visited yet)."""
    result = table.get_item(Key={"id": COUNTER_ID})
    return _to_int(result.get("Item", {}).get("count", 0))


def lambda_handler(event, context):
    """Entry point called by AWS Lambda."""
    method = _get_method(event)

    # Browsers send a CORS preflight request before POST; answer it quickly
    if method == "OPTIONS":
        return _response(200, {"ok": True})

    try:
        table = dynamodb.Table(TABLE_NAME)
        if method == "GET":
            count = read_count(table)
        else:
            count = increment_count(table)
        logger.info("Visitor count (%s): %s", method, count)
        return _response(200, {"count": count})
    except Exception:  # noqa: BLE001 - never leak internal errors to the browser
        logger.exception("Failed to read or update the visitor count")
        return _response(500, {"error": "Could not load the visitor count"})
