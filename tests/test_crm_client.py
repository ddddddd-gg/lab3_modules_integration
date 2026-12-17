try:
    from unittest.mock import patch, MagicMock
    import pytest
    import requests
    import crm_client
except ImportError:
    print("Критическая ошибка при импорте модулей")
else:
    # фикстура с подготовленными расчётными параметрами матрицы
    @pytest.fixture
    def sample_params():
        return {
            "title": "Расчёт заказа по матрице #47 (Матрица 2x2)",
            "rows": 2,
            "cols": 2,
            "elements_count": 4,
            "total_sum": 10.0,
            "status": "transposed",
            "estimated_cost": 1100.0,
            "expert_info": "Установлен факт: is_square = True",
        }

    # тест 1: проверка успешного post-запроса к rest api crm
    @patch("crm_client.requests.post")
    def test_call_crm_method_success(mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"result": 42}
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        result = crm_client.call_crm_method(
            "http://localhost:8080/rest/1/test",
            "crm.deal.add",
            {"fields": {"TITLE": "Тестовая сделка"}},
        )
        assert result == {"result": 42}
        mock_post.assert_called_once()

    # тест 2: проверка перехвата сетевой ошибки (connectionerror)
    @patch("crm_client.requests.post")
    def test_call_crm_method_connection_error(mock_post):
        mock_post.side_effect = requests.exceptions.ConnectionError(
            "Сервер CRM недоступен"
        )

        result = crm_client.call_crm_method(
            "http://localhost:8080/rest/1/test",
            "crm.deal.add",
            {"fields": {}},
        )
        assert result is None  # при сбое сети функция должна вернуть none

    # тест 3: проверка поиска существующей сделки по названию (защита от дубликатов)
    @patch("crm_client.call_crm_method")
    def test_find_existing_deal_found(mock_call):
        mock_call.return_value = {
            "result": [{"ID": 15, "TITLE": "Расчёт заказа по матрице #47"}]
        }

        deal_id = crm_client.find_existing_deal(
            "http://localhost:8080/rest/1/test",
            "Расчёт заказа по матрице #47",
        )
        assert deal_id == 15  # должен вернуться id найденной сделки

    # тест 4: проверка создания новой сделки, если дубликатов нет
    @patch("crm_client.OperationLog.objects.create")
    @patch("crm_client.call_crm_method")
    @patch("crm_client.calculate_order_params")
    @patch("crm_client.MatrixRecord.objects.get")
    def test_sync_matrix_creates_new_deal(
        mock_get, mock_calc, mock_call, mock_log, sample_params
    ):
        mock_get.return_value = MagicMock(id=47, name="Матрица 2x2", rows=2, cols=2)
        mock_calc.return_value = sample_params
        # первый вызов (поиск) возвращает пустой список, второй (создание) возвращает id=7
        mock_call.side_effect = [{"result": []}, {"result": 7}]

        deal_id = crm_client.sync_matrix_deal(
            "http://localhost:8080/rest/1/test", 47
        )
        assert deal_id == 7
        assert mock_call.call_count == 2
        mock_log.assert_called_once()

    # тест 5: проверка обновления сделки при обнаружении дубликата
    @patch("crm_client.OperationLog.objects.create")
    @patch("crm_client.call_crm_method")
    @patch("crm_client.calculate_order_params")
    @patch("crm_client.MatrixRecord.objects.get")
    def test_sync_matrix_updates_existing_deal(
        mock_get, mock_calc, mock_call, mock_log, sample_params
    ):
        mock_get.return_value = MagicMock(id=47, name="Матрица 2x2", rows=2, cols=2)
        mock_calc.return_value = sample_params
        # первый вызов находит сделку id=7, второй вызов обновляет её
        mock_call.side_effect = [
            {"result": [{"ID": 7, "TITLE": sample_params["title"]}]},
            {"result": True},
        ]

        deal_id = crm_client.sync_matrix_deal(
            "http://localhost:8080/rest/1/test", 47
        )
        assert deal_id == 7
        assert mock_call.call_count == 2
        mock_log.assert_called_once()
