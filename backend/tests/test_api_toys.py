"""GET /toys: each Finisher sees only its own toy records (fixtures README)."""

from app.config import settings


def toys(client, headers) -> list[tuple[str, str]]:
    response = client.get("/toys", headers=headers)
    assert response.status_code == 200
    return [(toy["toy_code"], toy["name"]) for toy in response.json()]


def test_each_finisher_gets_only_its_own_toys(client, finisher_headers):
    assert toys(client, finisher_headers["FIN-001"]) == [("TOY-0001", "Comet Fort")]
    assert toys(client, finisher_headers["FIN-002"]) == [
        ("TOY-0001", "Comet Fort"),
        ("TOY-0002", "Pixel Camp"),
    ]


def test_shared_toy_code_returns_each_finishers_own_record(client, finisher_headers):
    # TOY-0001 is two records (Q1); each Finisher gets its own id and price.
    fin1 = client.get("/toys", headers=finisher_headers["FIN-001"]).json()[0]
    fin2 = client.get("/toys", headers=finisher_headers["FIN-002"]).json()[0]

    assert fin1["id"] != fin2["id"]
    assert (fin1["retail_price_cents"], fin2["retail_price_cents"]) == (1227, 1236)


def test_toy_fields(client, finisher_headers):
    toy = client.get("/toys", headers=finisher_headers["FIN-001"]).json()[0]

    assert set(toy) == {
        "id",
        "toy_code",
        "name",
        "retail_price_cents",
        "units_per_year",
    }
    assert toy["units_per_year"] == 1000


def test_toys_require_a_token(client):
    response = client.get("/toys")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_cors_preflight_allows_login_post(client):
    response = client.options(
        "/auth/login",
        headers={
            "Origin": settings.cors_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )

    assert response.status_code == 200
    assert "POST" in response.headers["access-control-allow-methods"]
