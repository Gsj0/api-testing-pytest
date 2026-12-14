"""Search and category filters: the result set, not just the status code."""
from conftest import TIMEOUT


def test_search_results_all_match_the_query_somewhere(api, base_url):
    body = api.get(f"{base_url}/products/search", params={"q": "phone", "limit": 100}, timeout=TIMEOUT).json()

    assert body["products"], "search for a common word returned nothing"
    assert body["total"] >= len(body["products"])
    for product in body["products"]:
        haystack = f"{product['title']} {product['description']} {product['category']}".lower()
        assert "phone" in haystack, f"{product['id']} {product['title']} does not mention the query"


def test_search_with_no_matches_returns_an_empty_list(api, base_url):
    body = api.get(f"{base_url}/products/search", params={"q": "zzzzqqqq"}, timeout=TIMEOUT).json()
    assert body["products"] == []
    assert body["total"] == 0


def test_category_filter_returns_only_that_category(api, base_url):
    body = api.get(f"{base_url}/products/category/beauty", params={"limit": 100}, timeout=TIMEOUT).json()

    assert body["products"], "category returned nothing"
    categories = {product["category"] for product in body["products"]}
    assert categories == {"beauty"}, f"other categories leaked in: {categories}"


def test_category_filter_honours_the_limit(api, base_url):
    body = api.get(f"{base_url}/products/category/beauty", params={"limit": 2}, timeout=TIMEOUT).json()
    assert len(body["products"]) == 2
    assert body["limit"] == 2
    assert body["total"] > 2, "this assertion assumes the category has more than two products"
