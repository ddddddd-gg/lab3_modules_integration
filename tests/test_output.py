import pytest
from main import save_initial_matrix
from matrix_output import get_n_m, max_length, format_matrix_text, get_matrix_for_web
from matrix_app.models import MatrixRecord


# тест 1: определение размерности и максимальной длины элемента
def test_dimensions_and_max_length():
    matrix = [[1, 2, 555], [4, 5, 6]]
    assert get_n_m(matrix) == (2, 3)
    assert max_length(2, 3, matrix) == 3


# тест 2: форматирование многострочной матрицы в текст
def test_format_matrix_text():
    matrix = [[1.0, 4.0], [2.0, 5.0]]
    text = format_matrix_text(matrix)
    assert "| 1.0  4.0  |" in text
    assert "| 2.0  5.0  |" in text


# тест 3: динамические отступы для однострочной матрицы (n == 1)
def test_format_single_row_matrix():
    text = format_matrix_text([[1, 2, 55]])
    assert text == "| 1 2 55 |"


# тест 4: обработка пустой матрицы при выводе
def test_format_empty_matrix():
    assert format_matrix_text([]) == ""


# тест 5: чтение матрицы из базы данных для веб-интерфейса
@pytest.mark.django_db
def test_get_matrix_for_web():
    rec_id = save_initial_matrix([[1.0, 2.0], [3.0, 4.0]], 2, 2)
    record = MatrixRecord.objects.get(id=rec_id)

    grid = get_matrix_for_web(record, is_transposed=False)
    assert grid == [[1.0, 2.0], [3.0, 4.0]]
    assert get_matrix_for_web(record, is_transposed=True) is None
