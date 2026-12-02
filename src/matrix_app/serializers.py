from rest_framework import serializers
from .models import MatrixRecord, MatrixElement, OperationLog


# переводчик элементов матрицы в формат json
class MatrixElementSerializer(serializers.ModelSerializer):
    class Meta:
        model = MatrixElement
        fields = ["row_idx", "col_idx", "value", "is_transposed"]


# переводчик записей журнала операций в формат json
class OperationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperationLog
        fields = ["action_type", "details", "date"]


# основной сериализатор матрицы для api
class MatrixRecordSerializer(serializers.ModelSerializer):
    # поле для приема двумерного массива при создании матрицы через post
    matrix_data = serializers.ListField(
        child=serializers.ListField(child=serializers.FloatField()),
        write_only=True,
        required=False,
    )
    # вложенные списки элементов и логов из связанных таблиц
    elements = MatrixElementSerializer(source="matrixelement_set", many=True, read_only=True)
    logs = OperationLogSerializer(source="operationlog_set", many=True, read_only=True)

    class Meta:
        model = MatrixRecord
        fields = ["id", "name", "rows", "cols", "status", "date", "matrix_data", "elements", "logs"]
        read_only_fields = ["rows", "cols", "status", "date"]  # поля только для чтения
