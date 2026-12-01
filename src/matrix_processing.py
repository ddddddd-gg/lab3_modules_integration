try:
    import os
    import sys
    import django
except:
    print("Критическая ошибка [django]")
else:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix_site.settings")
    django.setup()

try:
    from flask import Flask, request, jsonify
    from matrix_app.models import MatrixRecord, MatrixElement, OperationLog
except ImportError:
    print("Критическая ошибка [flask]")
else:

    app = Flask(__name__)

    def get_n_m(matrix):
        n = 0
        m = 0
        for sublist in matrix:
            n += 1
            for items in sublist:
                m += 1
        m = int(m / n)
        return (n, m)

    def e_matrix_create(n, m):
        e_matrix = []
        for i in range(n):
            e_matrix.append(list())
            for j in range(m):
                e_matrix[i].append(0)
        return e_matrix

    def matrix_transpose(matrix):
        n, m = get_n_m(matrix)
        t_matrix = e_matrix_create(m, n)
        for i in range(n):
            for j in range(m):
                t_matrix[j][i] = matrix[i][j]
        return t_matrix

    # сохранение результата транспонирования к существующей записи
    def save_transposed_result(db_id, t_matrix):
        record = MatrixRecord.objects.get(id=db_id)
        t_n, t_m = get_n_m(t_matrix)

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
            details="Матрица транспонирована в модуле processing",
        )

    @app.route("/transpose", methods=["POST"])
    def send_transposed():
        data = request.get_json(silent=True)
        if data:
            matrix = data.get("matrix")
            db_id = data.get("db_id")
        else:
            matrix = None
            db_id = None

        if not matrix:
            return jsonify({"error": "Данные матрицы отсутствуют"}), 400

        result = matrix_transpose(matrix)

        if db_id:
            save_transposed_result(db_id, result)

        return jsonify({"matrix": result}), 200

    if __name__ == "__main__":
        app.run(port=5001)
