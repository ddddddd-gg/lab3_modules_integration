import pytest


@pytest.mark.django_db
def test_full_rest_api_pipeline(api_client):
    # шаг 1: создание матрицы через REST API
    create_resp = api_client.post(
        "/api/matrices/",
        {
            "name": "Интеграционный тест",
            "matrix_data": [[1.5, 2.5, 3.5], [4.5, 5.5, 6.5]],
        },
        format="json",
    )
    assert create_resp.status_code == 201
    matrix_id = create_resp.json()["id"]

    # шаг 2: анализ созданной матрицы экспертной системой
    es_resp = api_client.post(
        f"/api/matrices/{matrix_id}/expert_analyze/", format="json"
    )
    assert es_resp.status_code == 200
    es_data = es_resp.json()
    assert "Установлен факт: is_square = False" in es_data["recommendations"]
    assert "Рекомендация: round(x, 2)" in es_data["recommendations"]

    # шаг 3: транспонирование матрицы
    tr_resp = api_client.post(f"/api/matrices/{matrix_id}/transpose/", format="json")
    assert tr_resp.status_code == 200
    assert tr_resp.json()["transposed_matrix"] == [[1.5, 4.5], [2.5, 5.5], [3.5, 6.5]]
