import pytest
from main import size_validate, elements_validate, validate_and_parse_matrix, save_initial_matrix
from matrix_app.models import MatrixRecord, MatrixElement


# тест 1: проверка корректной размерности матрицы
def test_valid_size_validate():
    assert size_validate("4") == 4
    assert size_validate(3.6) == 4


# тест 2: проверка некорректной размерности (строка, ноль, отрицательное число)
def test_invalid_size_validate():
    with pytest.raises(ValueError, match="Недопустимый ввод размерности"):
        size_validate("abc")

    with pytest.raises(ValueError, match="Размерность должна быть больше 0"):
        size_validate(-1)

    with pytest.raises(ValueError, match="Размерность должна быть больше 0"):
        size_validate(0)


# тест 3: проверка валидации элементов матрицы
def test_elements_validate():
    assert elements_validate("5.5") == 5.5
    with pytest.raises(ValueError, match="Все элементы должны быть вещественными числами"):
        elements_validate("abc")


# тест 4: полная сборка и проверка матрицы
def test_validate_and_parse_matrix():
    raw = [["1", "2.5"], ["3", "4"]]
    parsed = validate_and_parse_matrix("2", "2", raw)
    assert parsed == [[1.0, 2.5], [3.0, 4.0]]


# тест 5: сохранение исходной матрицы в базу данных Django
@pytest.mark.django_db
def test_save_initial_matrix():
    matrix = [[1.0, 2.0], [3.0, 4.0]]
    rec_id = save_initial_matrix(matrix, 2, 2, name="Тестовая матрица")

    record = MatrixRecord.objects.get(id=rec_id)
    assert record.name == "Тестовая матрица"
    assert record.rows == 2
    assert record.cols == 2
    assert MatrixElement.objects.filter(matrix=record, is_transposed=False).count() == 4
