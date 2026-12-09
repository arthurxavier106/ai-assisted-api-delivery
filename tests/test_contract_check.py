import pytest

from aiad.contract_check import validate_response
from aiad.spec import generate_openapi


@pytest.fixture
def spec(orders_export):
    return generate_openapi(orders_export)


def test_matching_body_has_no_violations(spec):
    body = {"id": "ord-1", "status": "PAID", "total": 42.5}

    assert validate_response(spec, "/orders/{orderId}", "GET", 200, body) == []


def test_missing_required_field_and_wrong_enum_are_reported(spec):
    errors = validate_response(spec, "/orders/{orderId}", "GET", 200, {"status": "LOST"})

    assert any("'id' is a required property" in error for error in errors)
    assert any("status" in error and "LOST" in error for error in errors)


def test_lists_are_checked_item_by_item(spec):
    errors = validate_response(spec, "/orders", "GET", 200, [{"id": "a", "status": "NEW"}, {"id": "b"}])

    assert errors == ["1: 'status' is a required property"]


def test_error_bodies_must_follow_the_shared_error_schema(spec):
    assert (
        validate_response(spec, "/orders", "POST", 400, {"code": "INVALID", "message": "items is empty"})
        == []
    )
    assert validate_response(spec, "/orders", "POST", 400, {"error": "bad"}) != []


def test_undeclared_status_is_a_violation(spec):
    assert validate_response(spec, "/orders", "GET", 418, {}) == [
        "GET /orders does not declare a 418 response"
    ]
