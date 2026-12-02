import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from .models import MatrixRecord, MatrixElement


# статистический анализ элементов выбранной матрицы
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


# прогнозирование размерности следующей матрицы пользователя (scikit-learn)
def predict_next_size():
    records = list(MatrixRecord.objects.all().order_by("id").values("rows", "cols"))
    if len(records) < 2:
        return {"rows": 2, "cols": 3}  # базовый размер, если истории еще мало

    # формируем данные для обучения модели линейной регрессии
    x_steps = np.array([[i] for i in range(len(records))])
    y_rows = np.array([r["rows"] for r in records])
    y_cols = np.array([r["cols"] for r in records])

    # обучаем две модели scikit-learn для прогноза строк и столбцов
    model_r = LinearRegression().fit(x_steps, y_rows)
    model_c = LinearRegression().fit(x_steps, y_cols)

    # предсказываем размер для следующего шага
    next_step = np.array([[len(records)]])
    pred_r = max(1, min(10, round(float(model_r.predict(next_step)[0]))))
    pred_c = max(1, min(10, round(float(model_c.predict(next_step)[0]))))

    return {"rows": pred_r, "cols": pred_c}  # возвращаем рекомендованные размеры
