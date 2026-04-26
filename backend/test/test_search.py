import pytest

def test_search_basic(client, sample_data):
    response = client.get("/search?q=Test")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] >= 1
    assert data["results"][0]["title"] == "Test Article"

def test_search_no_results(client, sample_data):
    response = client.get("/search?q=NonExistent")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] == 0

def test_search_with_filters(client, sample_data):
    # Test filtering by country and provider
    response = client.get("/search?country[]=TestCountry&nProvider[]=Test News")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] >= 1
