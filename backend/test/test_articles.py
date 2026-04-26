import pytest

def test_list_articles(client, sample_data):
    response = client.get("/articles")
    assert response.status_code == 200
    data = response.get_json()
    assert "results" in data
    assert len(data["results"]) > 0
    assert data["results"][0]["title"] == "Test Article"

def test_fetch_article_success(client, sample_data):
    article_id = sample_data["article_id"]
    response = client.get(f"/articles/{article_id}")
    assert response.status_code == 200
    assert response.get_json()["title"] == "Test Article"

def test_fetch_article_not_found(client):
    response = client.get("/articles/999")
    assert response.status_code == 404

def test_bookmark_unauthorized(client, sample_data):
    article_id = sample_data["article_id"]
    response = client.put(f"/articles/{article_id}/bookmark?on=true")
    assert response.status_code == 401
