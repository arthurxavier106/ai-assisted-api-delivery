"""Map source gateway policies to target gateway policies, following the written standards.

The mapping is not hard-coded: the agent retrieves the "Policy mapping" section of the team's
standards and applies the table it finds there. Changing the standard changes the migration,
and a policy with no row in the table stops the ticket for a human to decide.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from aiad.knowledge import Passage

_CELL_CODE = re.compile(r"`([^`]+)`")


@dataclass(frozen=True)
class MappingRule:
    source: str
    target: str
    parameters: tuple[str, ...]
    reference: str


@dataclass
class MappingResult:
    mapped: list[dict[str, Any]] = field(default_factory=list)
    unmapped: list[dict[str, Any]] = field(default_factory=list)
    references: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not self.unmapped


def parse_mapping_table(passages: list[Passage]) -> dict[str, MappingRule]:
    """Read Markdown table rows shaped like: | `source` | `target` | `param`, `param` | notes |."""
    rules: dict[str, MappingRule] = {}
    for passage in passages:
        for line in passage.text.splitlines():
            line = line.strip()
            if not line.startswith("|") or set(line) <= {"|", "-", " ", ":"}:
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) < 3:
                continue
            source, target = _CELL_CODE.findall(cells[0]), _CELL_CODE.findall(cells[1])
            if not source or not target:
                continue  # header row or free text
            parameters = tuple(_CELL_CODE.findall(cells[2]))
            rules[source[0]] = MappingRule(
                source[0], target[0], parameters, f"{passage.source} > {passage.heading}"
            )
    return rules


def map_policies(policies: list[dict[str, Any]], passages: list[Passage]) -> MappingResult:
    rules = parse_mapping_table(passages)
    result = MappingResult()
    for policy in policies:
        rule = rules.get(policy.get("type", ""))
        if rule is None:
            result.unmapped.append(policy)
            continue
        target: dict[str, Any] = {"type": rule.target}
        target.update({name: policy[name] for name in rule.parameters if name in policy})
        result.mapped.append(target)
        if rule.reference not in result.references:
            result.references.append(rule.reference)
    return result
