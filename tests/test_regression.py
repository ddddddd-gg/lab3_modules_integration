import pytest
from main import size_validate


# тест 1: проверка возврата 400 при пустом запросе к REST API
@pytest.mark.django_db
def test_empty_payload_api(api_client):
    r1 = api_client.post("/api/matrices/", {}, format="json")
    r2 = api_client.post("/api/expert/analyze/", {}, format="json")
    assert r1.status_code == 400
    assert r2.status_code == 400


# тест 2: проверка валидации граничных значений размерности
def test_size_validate_boundary():
    for bad_val in ["0", "-5", "0.4"]:
        with pytest.raises(ValueError):
            size_validate(bad_val)
    assert size_validate("3") == 3
