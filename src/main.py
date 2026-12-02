try:
    import os
    import sys
    import django
except ImportError:
    print("Критическая ошибка при импорте модулей")
else:
    # подключение настроек django для работы с базой данных
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)
    sys.path.insert(0, os.path.dirname(current_dir))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix_site.settings")
    django.setup()

    from matrix_app.models import MatrixRecord, MatrixElement, OperationLog

    # создание пустой матрицы
    def e_matrix_create(n, m):

        e_matrix = []
        for i in range(n):
            e_matrix.append(list())
            for j in range(m):
                e_matrix[i].append(0)
        return e_matrix  # возвращем пустую (заполненную нулями) матрицу

    # проверка размерности из веб-формы
    def size_validate(raw_size):

        try:
            x = float(raw_size)
        except (ValueError, TypeError):
            raise ValueError("Недопустимый ввод размерности")
        x = round(x)
        if x < 1:
            raise ValueError("Размерность должна быть больше 0")
        return x

    # проверка элементов матрицы из веб-формы
    def elements_validate(raw_val):

        try:
            x = float(raw_val)
        except (ValueError, TypeError):
            raise ValueError("Все элементы должны быть вещественными числами")
        return x

    # заполнение матрицы данными из веб-интерфейса
    def matrix_filling(e_matrix, n, m, raw_values):

        for i in range(n):
            for j in range(m):
                e_matrix[i][j] = elements_validate(raw_values[i][j])
        return e_matrix  # возвращаем заполненную матрицу

    # обертка для проверки и сборки матрицы из формы или api
    def validate_and_parse_matrix(raw_n, raw_m, raw_values):

        n = size_validate(raw_n)
        m = size_validate(raw_m)
        e_matrix = e_matrix_create(n, m)
        return matrix_filling(e_matrix, n, m, raw_values)

    # сохранение исходной матрицы в базу данных
    def save_initial_matrix(matrix, n, m, name=None):

        matrix_name = name.strip() if name and name.strip() else f"Матрица {n}x{m}"

        record = MatrixRecord.objects.create(
            name=matrix_name,
            rows=n,
            cols=m,
            status="created",
        )

        for i in range(n):
            for j in range(m):
                MatrixElement.objects.create(
                    matrix=record,
                    row_idx=i,
                    col_idx=j,
                    value=float(matrix[i][j]),
                    is_transposed=False,
                )

        OperationLog.objects.create(
            matrix=record,
            action_type="CREATE",
            details=f"Создана матрица {n}x{m} через веб-интерфейс",
        )
        return record.id
