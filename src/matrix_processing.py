try:
    import os
    import sys
    import django
except ImportError:
    print("Критическая ошибка при импорте модуля")
else:
    # подключение настроек django для работы с базой данных
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)
    sys.path.insert(0, os.path.dirname(current_dir))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix_site.settings")
    django.setup()

    from matrix_app.models import MatrixRecord, MatrixElement, OperationLog

    # получение количества строк и столбцов
    def get_n_m(matrix):

        n = 0
        m = 0
        for sublist in matrix:
            n += 1
            for items in sublist:
                m += 1
        m = int(m / n)
        return (n, m)  # возвращаем размерность матрицы

    # создание пустой матрицы
    def e_matrix_create(n, m):

        e_matrix = []
        for i in range(n):
            e_matrix.append(list())
            for j in range(m):
                e_matrix[i].append(0)
        return e_matrix  # возвращем пустую (заполненную нулями) матрицу

    # транспонирование матрицы
    def matrix_transpose(matrix):

        n, m = get_n_m(matrix)
        t_matrix = e_matrix_create(m, n)
        for i in range(n):
            for j in range(m):
                t_matrix[j][i] = matrix[i][j]
        return t_matrix

    # сохранение транспонированной матрицы в базу данных
    def save_transposed_result(db_id, t_matrix):

        record = MatrixRecord.objects.get(id=db_id)
        t_n, t_m = get_n_m(t_matrix)

        # удаление старого результата при повторном запуске
        MatrixElement.objects.filter(matrix=record, is_transposed=True).delete()

        for i in range(t_n):
            for j in range(t_m):
                MatrixElement.objects.create(
                    matrix=record,
                    row_idx=i,
                    col_idx=j,
                    value=float(t_matrix[i][j]),
                    is_transposed=True,
                )

        record.status = "transposed"
        record.save()

        OperationLog.objects.create(
            matrix=record,
            action_type="TRANSPOSE",
            details="Матрица транспонирована в модуле matrix_processing",
        )
        return t_matrix
