import numpy as np
import pandas as pd
from .models import MatrixRecord, MatrixElement


# статистический анализ элементов выбранной матрицы (numpy и pandas)
def analyze_matrix(record_id):
    # достаем из базы исходные элементы матрицы
    elements = MatrixElement.objects.filter(matrix_id=record_id, is_transposed=False).values(
        "row_idx", "col_idx", "value"
    )
    df = pd.DataFrame(list(elements))  # преобразуем в таблицу pandas

    if df.empty:
        return None

    values = df["value"].to_numpy()  # переводим значения в массив numpy
    return {
        "mean": round(float(np.mean(values)), 2),  # среднее арифметическое
        "std": round(float(np.std(values)), 2),  # стандартное отклонение
        "min": float(np.min(values)),  # минимальный элемент
        "max": float(np.max(values)),  # максимальный элемент
        "sum": float(np.sum(values)),  # сумма всех элементов
    }


# прогнозирование размерности следующей матрицы пользователя (numpy)
def predict_next_size():
    records = list(MatrixRecord.objects.all().order_by("id").values("rows", "cols"))
    if len(records) < 2:
        return {"rows": 2, "cols": 3}  # базовый размер, если истории еще мало

    # строим линейный тренд через numpy.polyfit
    x_steps = np.arange(len(records))
    y_rows = np.array([r["rows"] for r in records])
    y_cols = np.array([r["cols"] for r in records])

    k_r, b_r = np.polyfit(x_steps, y_rows, 1)  # коэффициенты прямой для строк
    k_c, b_c = np.polyfit(x_steps, y_cols, 1)  # коэффициенты прямой для столбцов

    next_step = len(records)
    pred_r = max(1, min(10, round(float(k_r * next_step + b_r))))
    pred_c = max(1, min(10, round(float(k_c * next_step + b_c))))

    return {"rows": pred_r, "cols": pred_c}  # возвращаем рекомендованные размеры
