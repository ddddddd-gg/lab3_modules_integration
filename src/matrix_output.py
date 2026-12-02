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

    from matrix_app.models import MatrixElement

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

    # функция для расчета наиболее длинного элемента (для ровного столбика)
    def max_length(n, m, matrix):

        lens = []
        for i in range(n):
            for j in range(m):
                lens.append(len(str(matrix[i][j])))
        maxlen = max(lens)
        return maxlen

    # формирование ровного текстового вывода для веб-интерфейса
    def format_matrix_text(t_matrix):

        if not t_matrix:
            return ""

        n, m = get_n_m(t_matrix)
        maxlen = max_length(n, m, t_matrix) + 2

        lines = []
        for i in range(n):
            line = ""
            for j in range(m):
                if j == 0:
                    line += "| "
                if n > 1:
                    d = int(maxlen - len(str(t_matrix[i][j])))
                else:
                    d = 1
                line += str(t_matrix[i][j]) + d * " "
                if j == m - 1:
                    line += "|"
            lines.append(str(line))

        return "\n".join(lines)  # возвращаем отформатированный текст матрицы

    # чтение матрицы из базы данных для отрисовки в html
    def get_matrix_for_web(record, is_transposed=False):

        rows = record.cols if is_transposed else record.rows
        cols = record.rows if is_transposed else record.cols
        elements = MatrixElement.objects.filter(matrix=record, is_transposed=is_transposed)

        if not elements.exists():
            return None

        grid = [[0.0 for _ in range(cols)] for _ in range(rows)]
        for el in elements:
            grid[el.row_idx][el.col_idx] = el.value
        return grid
