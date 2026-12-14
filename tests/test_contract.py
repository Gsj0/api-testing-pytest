"""Contract checks that apply to every endpoint: content type, schema, latency."""
import pytest

from conftest import TIMEOUT

CASES = [
    ("/products?limit=5", "product_list"),
    ("/products/1", "product"),
    ("/products/search?q=phone&limit=10", "product_list"),
    ("/products/category/beauty?limit=10", "product_list"),
    ("/carts/1", "cart"),
]


@pytest.mark.contract
@pytest.mark.parametrize("path,schema_name", CASES)
def test_payload_matches_its_schema(api, base_url, validate, path, schema_name):
    response = api.get(f"{base_url}{path}", timeout=TIMEOUT)
    assert response.status_code == 200, f"{path} returned {response.status_code}"
    assert response.headers["content-type"].startswith("application/json")
    validate(response.json(), schema_name)


@pytest.mark.contract
def test_health_endpoint_answers(api, base_url):
    response = api.get(f"{base_url}/test", timeout=TIMEOUT)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["method"] == "GET"


def test_reads_stay_under_two_seconds(api, base_url):
    """A crude latency gate: the slowest of five reads on one product, not an average."""
    timings = []
    for _ in range(5):
        response = api.get(f"{base_url}/products/1", timeout=TIMEOUT)
        assert response.status_code == 200
        timings.append(response.elapsed.total_seconds())

    worst = max(timings)
    assert worst < 2.0, f"slowest read took {worst:.2f}s: {timings}"
