try:
    import os
    import sys
    import django
except:
    print("Критическая ошибка [django]")
else:
    # подключение django orm
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix_site.settings")
    django.setup()


try:
    import requests
    from matrix_app.models import MatrixRecord, MatrixElement, OperationLog
except ImportError:
    print("Критическая ошибка flask")
else:

    # создание пустой матрицы
    def e_matrix_create(n, m):
        e_matrix = []
        for i in range(n):
            e_matrix.append(list())
            for j in range(m):
                e_matrix[i].append(0)
        return e_matrix

    # ввод размерности
    def size_input():
        x = 0
        while x < 1:
            x = input("Введите целое положительно число: ")
            try:
                x = float(x)
            except ValueError:
                print("Недопустимый ввод, повторите попытку")
                x = 0
                continue
            else:
                x = round(x)
                if x < 1:
                    print("Ввод должен быть больше 0!")
        return x

    # ввод элементов матрицы
    def elements_input():
        x = 0
        crct = True
        while crct:
            x = input("Введите число: ")
            try:
                x = float(x)
            except ValueError:
                print("Ввод должен быть вещественным числом, повторите попытку")
            else:
                break
        return x

    # заполнение матрицы
    def matrix_filling(e_matrix, n, m):
        for i in range(n):
            print(f"Введите элементы для {i+1} строки")
            for j in range(m):
                e_matrix[i][j] = elements_input()
        return e_matrix

    # сохранение исходной матрицы в бд
    def save_initial_matrix(matrix, n, m):
        record = MatrixRecord.objects.create(
            name=f"Матрица {n}x{m}",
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
            details=f"Создана исходная матрица {n}x{m} в модуле ввода",
        )
        print(f"[БД] Исходная матрица сохранена (ID={record.id}, статус='created')")
        return record.id

    # обновленный post_data, чтобы можно было передавать db_id
    def post_data(url, data, module_name, get, db_id=None):
        try:
            payload = {"matrix": data}
            if db_id is not None:
                payload["db_id"] = db_id

            response_proc = requests.post(url, json=payload, timeout=5)
            if response_proc.status_code == 200 and get == 1:
                return response_proc.json().get("matrix")
            elif response_proc.status_code != 200:
                print(f"Ошибка в {module_name}")
        except requests.exceptions.ConnectionError:
            print(f"Модуль {module_name} не отвечает")

    # управляющая функция
    def main():
        run = True
        while run:
            print("*Размер матрицы задается в виде целого положительного числа")
            print("Введите количество строк ->")
            n = size_input()
            print("Введите количество столбцов ->")
            m = size_input()

            e_matrix = e_matrix_create(n, m)
            matrix = matrix_filling(e_matrix, n, m)

            # сохранение исходное матрицы
            db_id = save_initial_matrix(matrix, n, m)

            t_matrix = post_data(
                "http://localhost:5001/transpose",
                matrix,
                "matrix_processing.py",
                1,
                db_id=db_id,
            )

            if t_matrix:
                post_data("http://localhost:5002/output", t_matrix, "matrix_output.py", 0)

            answ = ""
            while answ != "Д" and answ != "д" and answ != "Н" and answ != "н":
                answ = input("\nПовторить запуск?\n[Д] - да, [Н] - нет: ")
                if answ == "Н" or answ == "н":
                    run = False
                elif answ == "Д" or answ == "д":
                    run = True
                    print("\n")
                    n = 0
                    m = 0
                else:
                    print("Такого варианта ответа нет, повторите ввод")


if __name__ == "__main__":
    main()
