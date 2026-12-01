from django.db import models


class MatrixRecord(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    rows = models.IntegerField()
    cols = models.IntegerField()
    status = models.CharField(max_length=20, default="created")
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.rows}x{self.cols})"


class MatrixElement(models.Model):
    id = models.AutoField(primary_key=True)
    matrix = models.ForeignKey(MatrixRecord, on_delete=models.CASCADE)
    row_idx = models.IntegerField()
    col_idx = models.IntegerField()
    value = models.FloatField()
    is_transposed = models.BooleanField(default=False)


class OperationLog(models.Model):
    id = models.AutoField(primary_key=True)
    matrix = models.ForeignKey(MatrixRecord, on_delete=models.CASCADE)
    action_type = models.CharField(max_length=50)
    details = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
