# API contract testing with pytest: DummyJSON

A pytest suite that tests a public REST API the way a tester would defend it in a release meeting: not "did it return 200" but "does the payload still match the contract, does the money add up, and do the negative cases fail for the right reason".

The target is [DummyJSON](https://dummyjson.com), a free practice API with products, carts and token auth. It is a public practice-data API rather than the official sandbox of a product, and it is used here because it needs no credentials and returns realistic commerce data. It is live, so the suite tests the API as it behaves today rather than a fixture that can never disagree with me.

**Last local run: 31 passed, 1 xfailed, 6.84s** on 14 December 2026, Python 3.10, pytest 9.2.0, jsonschema 4.26.0.

## What is covered

| File | Tests | What they check |
| --- | --- | --- |
| `tests/test_products.py` | 8 | Page size, skip offset, and that page 2 does not repeat page 1. Single product by id. Value ranges: price above zero, rating between 0 and 5, stock not negative, images over https. Unknown id and a non-numeric id both return 404 with the id in the message, not a 500. Two documented edge behaviours: a limit larger than the catalogue is clamped to the data, and a skip past the end returns an empty page while `total` still describes the collection. |
| `tests/test_search.py` | 4 | Every search result actually matches the query somewhere (title, description or category), not just that the call returned 200. A query with no matches returns an empty list and `total: 0`. Category filtering returns only that category and still honours `limit`. |
| `tests/test_auth.py` | 6 | Login returns a token and the identity it belongs to, validated against a schema. The token unlocks the profile. A wrong password is refused with a message that does not leak a token. A client that never signed in is refused. A made-up token is refused. Login also sets cookies, and the profile answers on the cookie alone, which matters before assuming a 200 proves the header was checked. |
| `tests/test_carts.py` | 6 | Each cart line total equals price times quantity, the cart total equals the sum of its lines, and the product and quantity counters agree with the lines. Creating a cart echoes what was sent and prices it. Deleting marks the cart deleted with a parseable timestamp. One test is expected to fail: line totals are not rounded to cents (see below). |
| `tests/test_contract.py` | 7 | Five endpoints validated against their JSON schemas, the health endpoint, and a latency gate: the slowest of five reads must stay under two seconds. |

## JSON schema validation

`schemas/` holds four draft-07 schemas: `product.json`, `product_list.json`, `cart.json`, `login.json`. They are separate files and `product_list.json` references `product.json` with `$ref`, resolved through a schema registry in `conftest.py`.

The schemas assert types, required fields, and the ranges that matter: `price` above zero, `rating` between 0 and 5, `stock` not negative, `discountPercentage` between 0 and 100, at least one image per product, and the fields a cart line cannot live without. A field that disappears or changes type fails the run before anyone reads the diff.

## What the suite found

These are observations about a practice API, written as tests rather than complaints:

- **Line totals are raw float products, not money.** One cart line shows `99.94999999999999` for 19.99 x 5. The cart total is rounded, the lines are not. `test_line_totals_are_rounded_to_cents` is marked `xfail(strict=True)`, so the day it is fixed the suite reports it.
- **The token is accepted as a cookie as well as a header.** Login sets `accessToken` and `refreshToken` cookies (HttpOnly, Secure). A session that logged in once reads `/auth/me` with no Authorization header. An authentication test that reuses a session can therefore pass for the wrong reason, which is why the "no token" case uses a fresh session.
- **`limit` is not capped.** Asking for 500 products returns all 194 and echoes `limit: 194`. Asking for `limit=0` returns the whole catalogue.
- **`PATCH /products/1` returns 200.** The API accepts an update method it does not document, and reports success without persisting anything. Not asserted as a pass; noted here.

## How to run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Point it at another environment with `BASE_URL`:

```bash
BASE_URL=https://staging.example.com pytest
```

Useful subsets:

```bash
pytest tests/test_carts.py -v
pytest -m contract
pytest -k "auth or cart"
```

## CI

`.github/workflows/pytest.yml` runs the suite on every push to `main`, on pull requests, nightly, and on demand. It installs the pinned requirements, runs pytest, writes a JUnit XML report, and uploads it as a build artifact.

## Design notes

- **One session for the run, a fresh one where the difference matters.** The shared `api` fixture keeps the run fast; the tests about missing credentials build their own session so cookies from an earlier login cannot make them pass.
- **Assertions are on values.** Totals are recomputed, pages are compared by id sets, search results are checked against the query. A 200 is the start of a test, not the end of one.
- **Money is compared with a tolerance.** Line totals come back as unrounded floats, so the arithmetic checks use `pytest.approx(..., abs=0.01)` instead of `==`. That tolerance is a decision, not sloppiness, and the rounding test above records it.
- **Schemas live in files, not inline.** They are readable on their own, reusable across tests, and reviewable in a diff.

## Limits

- Public demo API, no real user data, and no write path that persists: cart creation and deletion are simulated by the service.
- One environment at a time; there is no fixture that spins up a local copy.
- No load, security or UI testing here. Those are separate projects in this portfolio.

## Links

- X post: https://x.com/usifZcs/status/2132809191878451234
- Write-up: https://dev.to/usifz/the-money-did-not-add-up-what-a-pytest-contract-suite-caught-on-a-practice-api-1knm
- Repository: https://github.com/Gsj0/api-testing-pytest
- Tags: #QA #API #Pytest #Python
