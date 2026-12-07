"""GET /suppliers and its view-all toggle (?all=true).

SUP-001 and SUP-002 are in both Finishers' chains, SUP-004 in FIN-002's only,
SUP-003 in neither (tests/fixtures/README.md).
"""

import pytest


def suppliers(client, headers, **params) -> dict[str, bool]:
    response = client.get("/suppliers", headers=headers, params=params)
    assert response.status_code == 200
    return {s["supplier_id"]: s["in_my_chain"] for s in response.json()}


def test_default_lists_only_own_chain(client, finisher_headers):
    assert suppliers(client, finisher_headers["FIN-001"]) == {
        "SUP-001": True,
        "SUP-002": True,
    }
    assert suppliers(client, finisher_headers["FIN-002"]) == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-004": True,
    }


def test_view_all_lists_every_supplier_marked_for_the_caller(client, finisher_headers):
    assert suppliers(client, finisher_headers["FIN-001"], all="true") == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-003": False,
        "SUP-004": False,
    }
    assert suppliers(client, finisher_headers["FIN-002"], all="true") == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-003": False,
        "SUP-004": True,
    }


def test_all_false_is_the_default(client, finisher_headers):
    headers = finisher_headers["FIN-001"]
    assert suppliers(client, headers, all="false") == suppliers(client, headers)


def test_supplier_fields(client, finisher_headers):
    response = client.get("/suppliers", headers=finisher_headers["FIN-001"])

    assert response.json()[0] == {
        "supplier_id": "SUP-001",
        "name": "Orient Components",
        "hq_country": "Poland",
        "in_my_chain": True,
    }


@pytest.mark.parametrize("params", [{}, {"all": "true"}])
def test_suppliers_require_a_token(client, params):
    response = client.get("/suppliers", params=params)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
