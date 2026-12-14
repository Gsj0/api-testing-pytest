"""Shared fixtures for the DummyJSON contract suite."""
import json
import os
from pathlib import Path

import jsonschema
import pytest
import requests
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

BASE_URL = os.environ.get("BASE_URL", "https://dummyjson.com").rstrip("/")
SCHEMA_DIR = Path(__file__).parent / "schemas"
TIMEOUT = 20

# Public demo credentials DummyJSON documents on its own site.
DEMO_USER = {"username": "emilys", "password": "emilyspass"}


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def api():
    """One session for the whole run."""
    session = requests.Session()
    session.headers.update(
        {"User-Agent": "pytest-contract-suite/1.0", "Accept": "application/json"}
    )
    yield session
    session.close()


def _registry():
    """Every schema in ./schemas, addressable by file name so $ref works across files."""
    pairs = []
    for path in sorted(SCHEMA_DIR.glob("*.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        pairs.append((path.name, Resource.from_contents(schema, default_specification=DRAFT7)))
    return Registry().with_resources(pairs)


@pytest.fixture(scope="session")
def validate():
    """Validate a payload against one of the schemas in ./schemas by name."""
    cache = {}

    def _validate(payload, name):
        if name not in cache:
            cache[name] = json.loads((SCHEMA_DIR / f"{name}.json").read_text(encoding="utf-8"))
        jsonschema.validate(instance=payload, schema=cache[name], registry=_registry())

    return _validate


@pytest.fixture(scope="session")
def auth_token(api, base_url):
    response = api.post(f"{base_url}/auth/login", json=DEMO_USER, timeout=TIMEOUT)
    assert response.status_code == 200, response.text
    return response.json()["accessToken"]
