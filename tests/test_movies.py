import pytest
from fastapi.testclient import TestClient

from app.database import engine
from app.main import app
from app.models import Base

client = TestClient(app)

INTERSTELLAR = {
    "title": "Interstellar",
    "year": 2014,
    "genre": "sci-fi",
    "rating": 9.0,
    "watched": True,
}


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_movies_empty():
    response = client.get("/api/movies")
    assert response.status_code == 200
    assert response.json() == []


def test_create_movie():
    response = client.post("/api/movies", json=INTERSTELLAR)
    assert response.status_code == 201
    assert response.json() == {"id": 1, **INTERSTELLAR}


def test_create_movie_defaults():
    response = client.post("/api/movies", json={"title": "Dune", "year": 2021})
    assert response.status_code == 201
    body = response.json()
    assert body["watched"] is False
    assert body["rating"] is None


def test_create_movie_invalid_rating():
    response = client.post("/api/movies", json={"title": "Dune", "year": 2021, "rating": 11})
    assert response.status_code == 422


def test_get_movie():
    client.post("/api/movies", json=INTERSTELLAR)
    response = client.get("/api/movies/1")
    assert response.status_code == 200
    assert response.json()["title"] == "Interstellar"


def test_get_movie_not_found():
    response = client.get("/api/movies/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Movie not found"}


def test_update_movie():
    client.post("/api/movies", json=INTERSTELLAR)
    updated = {**INTERSTELLAR, "rating": 10.0}
    response = client.put("/api/movies/1", json=updated)
    assert response.status_code == 200
    assert response.json() == {"id": 1, **updated}


def test_update_movie_not_found():
    response = client.put("/api/movies/999", json=INTERSTELLAR)
    assert response.status_code == 404


def test_delete_movie():
    client.post("/api/movies", json=INTERSTELLAR)
    response = client.delete("/api/movies/1")
    assert response.status_code == 204
    assert client.get("/api/movies/1").status_code == 404


def test_delete_movie_not_found():
    response = client.delete("/api/movies/999")
    assert response.status_code == 404