import pytest

def test_get_countries(client, sample_data):
    response = client.get("/filter/countries")
    # This is expected to be 200 based on the route definition, 
    # but might fail with 500 if the database schema doesn't match the query.
    assert response.status_code == 200

def test_get_providers(client, sample_data):
    response = client.get("/filter/providers")
    assert response.status_code == 200
