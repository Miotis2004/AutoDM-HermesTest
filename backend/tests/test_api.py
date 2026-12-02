"""API integration tests for character creation and gameplay."""
from __future__ import annotations


def _create_fighter(client, name="Test Fighter"):
    body = {
        "name": name,
        "race": "human",
        "klass": "fighter",
        "level": 1,
        "scores": {"str": 15, "con": 14, "wis": 13, "dex": 12, "int": 10, "cha": 8},
        "scoring_method": "standard_array",
    }
    return client.post("/api/v1/characters", json=body)


def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_character_and_fetch(client):
    r = _create_fighter(client)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["status"] == "created"
    ch = data["character"]
    assert ch["name"] == "Test Fighter"
    assert ch["ac"] >= 10
    assert ch["max_hp"] >= 10
    assert ch["proficiency_bonus"] == 2

    r2 = client.get("/api/v1/characters")
    assert r2.status_code == 200
    names = [c["name"] for c in r2.json()["characters"]]
    assert "Test Fighter" in names


def test_create_character_rejects_bad_scores(client):
    r = client.post("/api/v1/characters", json={
        "name": "Bad", "race": "human", "klass": "fighter", "level": 1,
        "scores": {"str": 25, "con": 14, "wis": 13, "dex": 12, "int": 10, "cha": 8},
        "scoring_method": "standard_array",
    })
    assert r.status_code == 422


def test_create_character_rejects_unknown_race(client):
    r = client.post("/api/v1/characters", json={
        "name": "BadRace", "race": "dragon", "klass": "fighter", "level": 1,
        "scores": {"str": 15, "con": 14, "wis": 13, "dex": 12, "int": 10, "cha": 8},
        "scoring_method": "standard_array",
    })
    assert r.status_code == 422


def test_character_list_redacts_no_secrets(client):
    _create_fighter(client)
    r = client.get("/api/v1/characters")
    assert r.status_code == 200
    body = r.json()
    assert "characters" in body
    for c in body["characters"]:
        assert "seed" not in c  # no internal seed leaked
