import copy

from aiad.governance import check_governance
from aiad.spec import generate_openapi


def rules(report) -> set[str]:
    return {violation.rule for violation in report.violations}


def test_clean_export_passes_the_contract(orders_export):
    report = check_governance(generate_openapi(orders_export))

    assert report.passed
    assert report.violations == []


def test_legacy_invoices_export_is_blocked_for_the_right_reasons(invoices_export):
    report = check_governance(generate_openapi(invoices_export))

    assert not report.passed
    assert {"INFO-001", "INFO-002", "PATH-001", "PATH-002", "OP-001", "OP-002"} <= rules(report)


def test_missing_summary_is_only_a_warning(orders_export):
    spec = generate_openapi(orders_export)
    del spec["paths"]["/orders"]["get"]["summary"]

    report = check_governance(spec)

    assert report.passed
    assert [(v.rule, v.severity) for v in report.violations] == [("OP-002", "warning")]


def test_unsecured_operation_fails_unless_marked_public(orders_export):
    spec = generate_openapi(orders_export)
    del spec["security"]
    public = copy.deepcopy(spec)
    for item in public["paths"].values():
        for operation in item.values():
            operation["x-public"] = True

    assert "SEC-001" in rules(check_governance(spec))
    assert "SEC-001" not in rules(check_governance(public))


def test_error_response_without_shared_schema_is_flagged(orders_export):
    spec = generate_openapi(orders_export)
    spec["paths"]["/orders"]["get"]["responses"]["400"]["content"]["application/json"]["schema"] = {
        "type": "string"
    }

    assert "ERR-001" in rules(check_governance(spec))


def test_server_url_must_be_https_and_versioned(orders_export):
    spec = generate_openapi(orders_export, target_base_url="http://api.example.com")

    assert "SRV-001" in rules(check_governance(spec))


def test_report_serialises_counts(invoices_export):
    data = check_governance(generate_openapi(invoices_export)).to_dict()

    assert data["passed"] is False
    assert data["errors"] >= 5
    assert data["contract"] == "api-governance"
