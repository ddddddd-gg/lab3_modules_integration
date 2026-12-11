import os
import sys
from django.shortcuts import render, redirect, get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from .models import MatrixRecord, OperationLog
from .serializers import MatrixRecordSerializer
from .analytics import analyze_matrix, predict_next_size

# добавляем путь к папке src для импорта модулей проекта
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

# импорт функций из модулей ввода, обработки, вывода и экспертной системы
from main import validate_and_parse_matrix, save_initial_matrix
from matrix_processing import matrix_transpose, save_transposed_result
from matrix_output import get_matrix_for_web, format_matrix_text
from matrix_es import rules_checker, analyze_db_matrix, load_rules, save_rules


# набор представлений для rest api (методы get, post, put, delete)
class MatrixViewSet(viewsets.ModelViewSet):
    queryset = MatrixRecord.objects.all()
    serializer_class = MatrixRecordSerializer

    # создание новой матрицы через post-запрос api
    def create(self, request, *args, **kwargs):
        matrix_data = request.data.get("matrix_data")
        name = request.data.get("name")
        if not matrix_data:
            return Response(
                {"error": "Передайте двумерный массив matrix_data"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        n, m = len(matrix_data), len(matrix_data[0])
        parsed = validate_and_parse_matrix(n, m, matrix_data)  # проверка данных
        record_id = save_initial_matrix(parsed, n, m, name=name)  # запись в бд
        analyze_db_matrix(record_id)
        record = MatrixRecord.objects.get(id=record_id)
        return Response(
            self.get_serializer(record).data, status=status.HTTP_201_CREATED
        )

    # дополнительный метод api для транспонирования матрицы по id
    @action(detail=True, methods=["post"])
    def transpose(self, request, pk=None):
        record = self.get_object()
        orig = get_matrix_for_web(
            record, is_transposed=False
        )  # чтение исходной матрицы
        t_data = matrix_transpose(orig)  # транспонирование
        save_transposed_result(record.id, t_data)  # сохранение результата
        return Response(
            {"id": record.id, "status": "transposed", "transposed_matrix": t_data}
        )

    # дополнительный метод api для анализа матрицы из бд экспертной системой по id
    @action(detail=True, methods=["get", "post"])
    def expert_analyze(self, request, pk=None):
        record = self.get_object()
        result = analyze_db_matrix(record.id)
        return Response(result, status=status.HTTP_200_OK)


# rest api для анализа произвольной матрицы или матрицы из бд по matrix_id
@api_view(["POST"])
def expert_analyze_api(request):
    if "matrix_id" in request.data:
        try:
            result = analyze_db_matrix(request.data["matrix_id"])
            return Response(result, status=status.HTTP_200_OK)
        except MatrixRecord.DoesNotExist:
            return Response(
                {"error": "Матрица с указанным ID не найдена"},
                status=status.HTTP_404_NOT_FOUND,
            )

    matrix = request.data.get("matrix")
    if not matrix or not isinstance(matrix, list) or not matrix[0]:
        return Response(
            {"error": "Передайте двумерный массив matrix или matrix_id"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    n, m = len(matrix), len(matrix[0])
    recommendations, applied_rules = rules_checker(n, m, matrix)

    return Response(
        {
            "rows": n,
            "cols": m,
            "recommendations": recommendations,
            "explanation": applied_rules,
        },
        status=status.HTTP_200_OK,
    )


# rest api для просмотра и пополнения базы знаний rules.json
@api_view(["GET", "POST"])
def expert_rules_api(request):
    if request.method == "GET":
        return Response(load_rules(), status=status.HTTP_200_OK)

    condition = request.data.get("condition")
    action_val = request.data.get("action")
    if not condition or action_val is None:
        return Response(
            {"error": "Необходимо указать condition и action"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    rules = load_rules()
    new_rule = {
        "id": f"R{len(rules) + 1}",
        "condition": condition,
        "action": action_val,
    }
    rules.append(new_rule)
    save_rules(rules)
    return Response(new_rule, status=status.HTTP_201_CREATED)


# управляющая функция интеллектуального веб-интерфейса
def index_view(request):
    # адаптация под пользователя: сохранение и загрузка предпочтительной сортировки
    sort_param = request.GET.get("sort")
    if sort_param:
        OperationLog.objects.create(
            action_type="PREFERENCE",
            details=f"Выбрана сортировка: {sort_param}",
            user_sort=sort_param,
        )
    else:
        last_pref = (
            OperationLog.objects.filter(action_type="PREFERENCE")
            .order_by("-date")
            .first()
        )
        sort_param = last_pref.user_sort if last_pref else "-date"

    error_msg = None
    # обработка отправки формы создания новой матрицы
    if request.method == "POST":
        try:
            name = request.POST.get("name", "")
            rows = int(request.POST.get("rows", 2))
            cols = int(request.POST.get("cols", 2))
            raw_vals = [
                [request.POST.get(f"cell_{i}_{j}", 0) for j in range(cols)]
                for i in range(rows)
            ]

            # вызов модуля ввода (main.py)
            matrix_data = validate_and_parse_matrix(rows, cols, raw_vals)
            rec_id = save_initial_matrix(matrix_data, rows, cols, name=name)
            analyze_db_matrix(
                rec_id
            )  # автоматический анализ ЭС при создании через форму

            # вызов модуля обработки (matrix_processing.py), если выбрано автотранспонирование
            if request.POST.get("auto_transpose"):
                t_data = matrix_transpose(matrix_data)
                save_transposed_result(rec_id, t_data)

            return redirect(f"/?view_id={rec_id}")
        except ValueError as e:
            error_msg = f"Ошибка ввода: {e}"

    # фильтрация и сортировка списка матриц из базы данных
    status_filter = request.GET.get("status", "")
    matrices = MatrixRecord.objects.all()
    if status_filter:
        matrices = matrices.filter(status=status_filter)
    matrices = matrices.order_by(sort_param)

    # выбор матрицы для отображения результата на экране
    view_id = request.GET.get("view_id")
    if view_id and view_id.isdigit():
        selected_record = get_object_or_404(MatrixRecord, id=int(view_id))
    else:
        selected_record = matrices.first()

    # вызов модуля вывода для подготовки таблиц и текста
    orig_grid = (
        get_matrix_for_web(selected_record, is_transposed=False)
        if selected_record
        else None
    )
    transposed_grid = (
        get_matrix_for_web(selected_record, is_transposed=True)
        if selected_record
        else None
    )
    formatted_text = format_matrix_text(transposed_grid) if transposed_grid else ""

    # вызов модуля аналитики
    stats = analyze_matrix(selected_record.id) if selected_record else None
    prediction = predict_next_size()

    # передача всех данных в html-шаблон
    return render(
        request,
        "index.html",
        {
            "matrices": matrices,
            "status_filter": status_filter,
            "sort_param": sort_param,
            "selected_record": selected_record,
            "orig_grid": orig_grid,
            "transposed_grid": transposed_grid,
            "formatted_text": formatted_text,
            "error_msg": error_msg,
            "stats": stats,
            "prediction": prediction,
        },
    )


# обработчик кнопки транспонирования из таблицы истории
def transpose_web_view(request, pk):
    record = get_object_or_404(MatrixRecord, id=pk)
    orig_grid = get_matrix_for_web(record, is_transposed=False)
    if orig_grid:
        t_data = matrix_transpose(orig_grid)
        save_transposed_result(record.id, t_data)
    return redirect(f"/?view_id={pk}")
