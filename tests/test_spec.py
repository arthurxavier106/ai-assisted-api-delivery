from aiad.spec import generate_openapi, validate_openapi


def test_orders_export_becomes_a_valid_openapi_document(orders_export):
    spec = generate_openapi(orders_export)

    assert validate_openapi(spec) == []
    assert spec["openapi"] == "3.1.0"
    assert spec["servers"] == [{"url": "https://api.example.com/orders/v1"}]
    assert spec["info"]["contact"] == {"email": "orders-team@example.com"}
    assert set(spec["paths"]) == {"/orders", "/orders/{orderId}"}


def test_path_and_query_parameters_are_declared(orders_export):
    spec = generate_openapi(orders_export)

    get_order = spec["paths"]["/orders/{orderId}"]["get"]
    assert {"name": "orderId", "in": "path", "required": True, "schema": {"type": "string"}} in get_order[
        "parameters"
    ]
    list_orders = spec["paths"]["/orders"]["get"]
    assert list_orders["parameters"][0]["name"] == "status"
    assert list_orders["parameters"][0]["required"] is False


def test_api_key_policy_becomes_a_security_scheme(orders_export):
    spec = generate_openapi(orders_export)

    assert spec["components"]["securitySchemes"]["apiKeyAuth"] == {
        "type": "apiKey",
        "in": "header",
        "name": "X-API-Key",
    }
    assert spec["security"] == [{"apiKeyAuth": []}]


def test_standard_error_responses_use_the_shared_error_schema(orders_export):
    responses = generate_openapi(orders_export)["paths"]["/orders"]["post"]["responses"]

    for status in ("400", "401", "429", "500"):
        schema = responses[status]["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/Error"}


def test_short_refs_in_the_export_become_component_refs(orders_export):
    schemas = generate_openapi(orders_export)["components"]["schemas"]

    assert schemas["OrderList"]["items"] == {"$ref": "#/components/schemas/Order"}
    assert "Error" in schemas


def test_validation_reports_every_structural_error():
    errors = validate_openapi({"openapi": "3.1.0", "info": {"title": "x"}, "paths": {}})

    assert any("version" in error for error in errors)
