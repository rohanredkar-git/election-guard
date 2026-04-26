import pytest

def test_list_outlets(client, sample_data):
    response = client.get("/outlets")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) > 0
    assert data[0]["id"] == "test-outlet"
