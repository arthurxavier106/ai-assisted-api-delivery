import json
from pathlib import Path

import pytest

from aiad.gateway import TargetGateway
from aiad.governance import load_contract
from aiad.knowledge import StandardsIndex
from aiad.toolkit import Toolkit

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "examples" / "source-exports"


def load_export(name: str) -> dict:
    return json.loads((EXPORTS / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture
def orders_export() -> dict:
    return load_export("orders-api")


@pytest.fixture
def invoices_export() -> dict:
    return load_export("invoices-api")


@pytest.fixture
def shipments_export() -> dict:
    return load_export("shipments-api")


@pytest.fixture(scope="session")
def standards_index() -> StandardsIndex:
    return StandardsIndex.from_directory(ROOT / "docs" / "standards")


@pytest.fixture
def toolkit(standards_index: StandardsIndex) -> Toolkit:
    return Toolkit(index=standards_index, gateway=TargetGateway(), contract=load_contract())
