from aiad.agent import STANDARDS_QUERIES
from aiad.knowledge import Passage, chunk_markdown
from aiad.policies import map_policies, parse_mapping_table


def test_markdown_is_chunked_by_section():
    passages = chunk_markdown("# Title\nintro\n## One\nfirst\n## Two\nsecond\n", source="doc.md")

    assert [p.heading for p in passages] == ["Title", "Title > One", "Title > Two"]


def test_search_finds_the_policy_mapping_table_first(standards_index):
    top = standards_index.search("policy mapping source policy target policy", k=1)[0]

    assert top.source == "policy-mapping.md"
    assert top.heading.endswith("Policy mapping table")


def test_search_finds_the_error_standard(standards_index):
    results = standards_index.search("error responses shared error schema", k=2)

    assert any("Error responses" in passage.heading for passage in results)


def test_search_ignores_unknown_terms(standards_index):
    assert standards_index.search("zzzz qqqq") == []


def test_mapping_comes_from_the_documented_table(standards_index, orders_export):
    passages = standards_index.search(STANDARDS_QUERIES[0], k=2)

    result = map_policies(orders_export["policies"], passages)

    assert result.complete
    assert result.mapped == [
        {"type": "api-key-validation", "header": "X-API-Key"},
        {"type": "rate-limiting", "requests": 100, "per": "minute"},
        {"type": "cors", "origins": ["https://shop.example.com"]},
    ]
    assert result.references == ["policy-mapping.md > Policy mapping > Policy mapping table"]


def test_policy_without_a_documented_mapping_is_left_for_a_human(standards_index, shipments_export):
    passages = standards_index.search(STANDARDS_QUERIES[0], k=2)

    result = map_policies(shipments_export["policies"], passages)

    assert not result.complete
    assert result.unmapped == [{"type": "customScript", "script": "legacy-header-rewrite.js"}]


def test_changing_the_documentation_changes_the_mapping():
    edited = Passage(
        source="policy-mapping.md",
        heading="Policy mapping > Policy mapping table",
        text="| Source | Target | Parameters |\n|---|---|---|\n| `apiKey` | `key-auth` | `header` |",
    )

    assert parse_mapping_table([edited])["apiKey"].target == "key-auth"
