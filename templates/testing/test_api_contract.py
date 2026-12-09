"""Contract test template for dev and staging.

Hand-written and AI-generated cases share one rule: the test decides the request, the approved
contract decides whether the response is right. A generated case is just another entry in CASES.

    CONTRACT_BASE_URL=https://dev.api.example.com/orders/v1 \
    CONTRACT_PATH=openapi/openapi.json pytest -q templates/testing
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from aiad.contract_check import validate_response

BASE_URL = os.environ.get("CONTRACT_BASE_URL", "")
CONTRACT_PATH = Path(os.environ.get("CONTRACT_PATH", "openapi/openapi.json"))
API_KEY = os.environ.get("CONTRACT_API_KEY", "")

# (method, contract path, concrete path, JSON body or None, expected status)
CASES = [
    ("GET", "/orders", "/orders?status=NEW", None, 200),
    ("GET", "/orders/{orderId}", "/orders/does-not-exist", None, 404),
    ("POST", "/orders", "/orders", {"items": []}, 400),
]

pytestmark = pytest.mark.skipif(not BASE_URL, reason="set CONTRACT_BASE_URL to run contract tests")


def call(method: str, path: str, body: object | None) -> tuple[int, object]:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE_URL.rstrip("/") + path, data=data, method=method)
    request.add_header("Content-Type", "application/json")
    if API_KEY:
        request.add_header("X-API-Key", API_KEY)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"null")


@pytest.mark.parametrize(("method", "contract_path", "path", "body", "expected"), CASES)
def test_response_matches_the_contract(method, contract_path, path, body, expected):
    spec = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))

    status, payload = call(method, path, body)

    assert status == expected
    assert validate_response(spec, contract_path, method, status, payload) == []
