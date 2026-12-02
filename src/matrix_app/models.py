from django.db import models


# таблица паспортов матриц (основная сущность)
class MatrixRecord(models.Model):
    id = models.AutoField(primary_key=True)  # первичный ключ
    name = models.CharField(max_length=100)  # название матрицы
    rows = models.IntegerField()  # количество строк
    cols = models.IntegerField()  # количество столбцов
    status = models.CharField(max_length=20, default="created")  # статус обработки
    date = models.DateTimeField(auto_now_add=True)  # дата и время создания

    def __str__(self):
        return f"{self.name} ({self.rows}x{self.cols})"


# таблица отдельных элементов матрицы (приведение к 3нф)
class MatrixElement(models.Model):
    id = models.AutoField(primary_key=True)  # первичный ключ
    matrix = models.ForeignKey(MatrixRecord, on_delete=models.CASCADE)  # внешний ключ на матрицу
    row_idx = models.IntegerField()  # номер строки элемента
    col_idx = models.IntegerField()  # номер столбца элемента
    value = models.FloatField()  # числовое значение ячейки
    is_transposed = models.BooleanField(default=False)  # метка транспонированного элемента


# таблица журнала операций и настроек пользователя
class OperationLog(models.Model):
    id = models.AutoField(primary_key=True)  # первичный ключ
    matrix = models.ForeignKey(MatrixRecord, on_delete=models.CASCADE, null=True, blank=True)  # связь с матрицей
    action_type = models.CharField(max_length=50)  # тип выполненного действия
    details = models.TextField()  # подробное описание события
    user_sort = models.CharField(max_length=30, default="-date")  # сохраненная настройка сортировки
    date = models.DateTimeField(auto_now_add=True)  # время записи в журнал
