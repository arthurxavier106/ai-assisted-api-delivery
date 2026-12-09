"""A stand-in for the target gateway's management API.

Real platforms (Sensedia, Axway, Azure API Management, Kong, Apigee) expose management APIs to
create an API, attach policies and deploy to an environment. This registry keeps the same
contract in memory or in a JSON file so the reference runs without any vendor account.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any


def api_id_for(spec: dict[str, Any]) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", spec["info"]["title"].lower()).strip("-")
    major = str(spec["info"]["version"]).split(".")[0]
    return f"{slug}-v{major}"


class TargetGateway:
    def __init__(self, registry_file: str | Path | None = None) -> None:
        self._file = Path(registry_file) if registry_file else None
        self._apis: dict[str, dict[str, Any]] = {}
        if self._file and self._file.exists():
            self._apis = json.loads(self._file.read_text(encoding="utf-8"))

    def publish(
        self, spec: dict[str, Any], policies: list[dict[str, Any]], environment: str
    ) -> dict[str, Any]:
        api_id = api_id_for(spec)
        revision = self._apis.get(api_id, {}).get("revision", 0) + 1
        self._apis[api_id] = {
            "api_id": api_id,
            "environment": environment,
            "revision": revision,
            "version": spec["info"]["version"],
            "policies": copy.deepcopy(policies),
            "spec": copy.deepcopy(spec),
        }
        self._save()
        return {"api_id": api_id, "environment": environment, "revision": revision, "status": "published"}

    def get(self, api_id: str) -> dict[str, Any] | None:
        api = self._apis.get(api_id)
        return copy.deepcopy(api) if api else None

    def _save(self) -> None:
        if self._file:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._apis, indent=2), encoding="utf-8")
