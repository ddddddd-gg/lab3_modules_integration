from django.test import TestCase
from rest_framework.test import APIClient
from .models import MatrixRecord, MatrixElement


# тесты для проверки работы хранилища данных и rest api
class MatrixStorageAndAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_create_and_read_matrix(self):
        # проверка записи матрицы через post
        res = self.client.post(
            "/api/matrices/",
            {"name": "Тестовая матрица", "matrix_data": [[1, 2, 3], [4, 5, 6]]},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        mat_id = res.data["id"]

        # проверка чтения из базы данных через get
        res_get = self.client.get(f"/api/matrices/{mat_id}/")
        self.assertEqual(res_get.status_code, 200)
        self.assertEqual(res_get.data["rows"], 2)
        self.assertEqual(res_get.data["cols"], 3)
        self.assertEqual(MatrixElement.objects.filter(matrix_id=mat_id).count(), 6)

    def test_transpose_and_update_status(self):
        # проверка транспонирования и смены статуса в бд
        res = self.client.post(
            "/api/matrices/",
            {"name": "Для транспонирования", "matrix_data": [[10, 20], [30, 40]]},
            format="json",
        )
        mat_id = res.data["id"]

        res_tr = self.client.post(f"/api/matrices/{mat_id}/transpose/")
        self.assertEqual(res_tr.status_code, 200)
        self.assertEqual(res_tr.data["transposed_matrix"], [[10.0, 30.0], [20.0, 40.0]])

        record = MatrixRecord.objects.get(id=mat_id)
        self.assertEqual(record.status, "transposed")

    def test_delete_matrix(self):
        # проверка удаления записи из бд
        res = self.client.post(
            "/api/matrices/",
            {"name": "На удаление", "matrix_data": [[1, 1], [2, 2]]},
            format="json",
        )
        mat_id = res.data["id"]

        res_del = self.client.delete(f"/api/matrices/{mat_id}/")
        self.assertEqual(res_del.status_code, 204)
        self.assertEqual(MatrixRecord.objects.filter(id=mat_id).count(), 0)
