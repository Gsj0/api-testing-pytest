"""Product catalogue: paging, single lookups, and the shapes that must not drift."""
import pytest

from conftest import TIMEOUT


def test_list_returns_the_requested_page(api, base_url, validate):
    response = api.get(f"{base_url}/products", params={"limit": 5}, timeout=TIMEOUT)
    assert response.status_code == 200

    body = response.json()
    validate(body, "product_list")
    assert body["limit"] == 5
    assert body["skip"] == 0
    assert len(body["products"]) == 5
    assert body["total"] >= len(body["products"])


def test_consecutive_pages_do_not_repeat_products(api, base_url):
    first = api.get(f"{base_url}/products", params={"limit": 10, "skip": 0}, timeout=TIMEOUT).json()
    second = api.get(f"{base_url}/products", params={"limit": 10, "skip": 10}, timeout=TIMEOUT).json()

    assert second["skip"] == 10
    first_ids = {p["id"] for p in first["products"]}
    second_ids = {p["id"] for p in second["products"]}
    assert len(first_ids) == 10
    assert len(second_ids) == 10
    assert first_ids.isdisjoint(second_ids), "page 2 repeated a product from page 1"
    assert second["total"] == first["total"], "total changed between two pages of the same collection"


def test_single_product_returns_the_id_that_was_asked_for(api, base_url, validate):
    response = api.get(f"{base_url}/products/1", timeout=TIMEOUT)
    assert response.status_code == 200

    product = response.json()
    validate(product, "product")
    assert product["id"] == 1


def test_product_values_are_inside_their_documented_ranges(api, base_url):
    products = api.get(f"{base_url}/products", params={"limit": 30}, timeout=TIMEOUT).json()["products"]
    assert products, "the catalogue returned no products"

    for product in products:
        assert product["price"] > 0, product["id"]
        assert 0 <= product["rating"] <= 5, product["id"]
        assert product["stock"] >= 0, product["id"]
        assert product["title"].strip(), product["id"]
        assert all(image.startswith("https://") for image in product["images"]), product["id"]


def test_unknown_product_id_returns_404_that_names_the_id(api, base_url):
    response = api.get(f"{base_url}/products/999999", timeout=TIMEOUT)
    assert response.status_code == 404

    body = response.json()
    assert "999999" in body["message"]
    assert "not found" in body["message"].lower()


def test_non_numeric_product_id_returns_404_not_500(api, base_url):
    response = api.get(f"{base_url}/products/abc", timeout=TIMEOUT)
    assert response.status_code == 404
    assert "abc" in response.json()["message"]


def test_limit_larger_than_the_catalogue_returns_everything(api, base_url):
    """Documents the current behaviour: limit is not capped, it is clamped to the data."""
    body = api.get(f"{base_url}/products", params={"limit": 500}, timeout=TIMEOUT).json()
    assert len(body["products"]) == body["total"]
    assert body["limit"] == body["total"]


def test_skip_past_the_end_returns_an_empty_page_with_the_real_total(api, base_url):
    body = api.get(f"{base_url}/products", params={"skip": 10000, "limit": 5}, timeout=TIMEOUT).json()
    assert body["products"] == []
    assert body["total"] > 0, "total should still describe the collection, not the page"
    assert body["skip"] == 10000
