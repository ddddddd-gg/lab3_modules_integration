import pytest
from main import save_initial_matrix
from matrix_es import rules_checker, get_type, analyze_db_matrix
from matrix_app.models import OperationLog


# тест 1: квадратная маленькая целочисленная матрица (правила R1, R2, R6)
def test_square_small_int():
    matrix = [["1", "2"], ["3", "4"]]
    recs, applied = rules_checker(2, 2, matrix)
    assert "Установлен факт: is_square = True" in recs
    assert "Установлен факт: size = small" in recs
    assert any(step.startswith("R6:") for step in applied)


# тест 2: прямоугольная средняя вещественная матрица (правила R3, R5, R7)
def test_rect_mid_float():
    matrix = [["1.5" for _ in range(6)] for _ in range(5)]
    recs, applied = rules_checker(5, 6, matrix)
    assert "Установлен факт: is_square = False" in recs
    assert "Установлен факт: size = mid" in recs
    assert "Рекомендация: round(x, 2)" in recs


# тест 3: большая матрица (правило R4)
def test_big_matrix():
    matrix = [["1" for _ in range(11)] for _ in range(11)]
    recs, _ = rules_checker(11, 11, matrix)
    assert "Установлен факт: size = big" in recs


# тест 4: некорректный тип данных (правило R8)
def test_invalid_type():
    matrix = [["1", "abc"], ["3", "4"]]
    assert get_type(matrix, 2, 2) == "none"
    recs, _ = rules_checker(2, 2, matrix)
    assert "Рекомендация: error: invalid type" in recs


# тест 5: интеграционный тест REST API (/api/expert/analyze/)
def test_expert_api_endpoint(api_client):
    response = api_client.post(
        "/api/expert/analyze/",
        {"matrix": [["1.25", "2.5"], ["3.75", "4.0"]]},
        format="json",
    )
    assert response.status_code == 200
    data = response.json()
    assert data["rows"] == 2
    assert "Рекомендация: round(x, 2)" in data["recommendations"]


# тест 6: анализ матрицы из БД и запись в OperationLog
@pytest.mark.django_db
def test_analyze_db_matrix():
    rec_id = save_initial_matrix([[1.5, 2.5], [3.5, 4.5]], 2, 2)
    result = analyze_db_matrix(rec_id)
    assert result["matrix_id"] == rec_id
    assert "Рекомендация: round(x, 2)" in result["recommendations"]
    assert OperationLog.objects.filter(matrix_id=rec_id, action_type="EXPERT_ANALYZE").exists()
