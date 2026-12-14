"""Carts: the money has to add up, not just parse."""
from datetime import datetime

import pytest

from conftest import TIMEOUT


def test_cart_matches_the_schema(api, base_url, validate):
    response = api.get(f"{base_url}/carts/1", timeout=TIMEOUT)
    assert response.status_code == 200
    validate(response.json(), "cart")


def test_each_line_total_is_price_times_quantity(api, base_url):
    cart = api.get(f"{base_url}/carts/2", timeout=TIMEOUT).json()
    assert cart["products"], "cart has no lines to check"

    for line in cart["products"]:
        expected = line["price"] * line["quantity"]
        assert line["total"] == pytest.approx(expected, abs=0.01), (
            f"line {line['id']}: {line['price']} x {line['quantity']} != {line['total']}"
        )


def test_cart_total_is_the_sum_of_its_lines(api, base_url):
    cart = api.get(f"{base_url}/carts/2", timeout=TIMEOUT).json()
    line_sum = sum(line["total"] for line in cart["products"])
    assert cart["total"] == pytest.approx(line_sum, abs=0.01)


def test_cart_counts_agree_with_the_lines(api, base_url):
    cart = api.get(f"{base_url}/carts/2", timeout=TIMEOUT).json()
    assert cart["totalProducts"] == len(cart["products"])
    assert cart["totalQuantity"] == sum(line["quantity"] for line in cart["products"])


def test_creating_a_cart_echoes_what_was_sent_and_prices_it(api, base_url, validate):
    payload = {"userId": 1, "products": [{"id": 1, "quantity": 2}, {"id": 2, "quantity": 1}]}
    response = api.post(f"{base_url}/carts/add", json=payload, timeout=TIMEOUT)
    assert response.status_code in (200, 201)

    cart = response.json()
    validate(cart, "cart")
    assert cart["userId"] == 1
    assert [(line["id"], line["quantity"]) for line in cart["products"]] == [(1, 2), (2, 1)]
    assert cart["totalProducts"] == 2
    assert cart["totalQuantity"] == 3
    assert cart["total"] == pytest.approx(sum(line["total"] for line in cart["products"]), abs=0.01)


def test_deleting_a_cart_marks_it_deleted_with_a_timestamp(api, base_url):
    response = api.delete(f"{base_url}/carts/1", timeout=TIMEOUT)
    assert response.status_code == 200

    body = response.json()
    assert body["isDeleted"] is True
    assert body["deletedOn"], "no deletion timestamp"
    datetime.fromisoformat(body["deletedOn"].replace("Z", "+00:00"))


@pytest.mark.xfail(
    reason="known: line totals are raw float products, not rounded to cents (19.99 x 5 = 99.94999999999999)",
    strict=True,
)
def test_line_totals_are_rounded_to_cents(api, base_url):
    cart = api.get(f"{base_url}/carts/2", timeout=TIMEOUT).json()
    for line in cart["products"]:
        assert line["total"] == round(line["total"], 2), f"line {line['id']} total {line['total']}"
