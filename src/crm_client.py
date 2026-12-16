try:
    import json
    import os
    import sys
    import django
    import requests
except ImportError:
    print("Критическая ошибка при импорте модулей")
else:
    # подключение настроек django для работы с базой данных
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)
    sys.path.insert(0, os.path.dirname(current_dir))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix_site.settings")
    django.setup()

    from matrix_app.models import MatrixRecord, MatrixElement, OperationLog

    CONFIG_FILE = os.path.join(current_dir, "config.json")

    # загрузка адреса вебхука crm из файла конфигурации
    def load_config(filepath=CONFIG_FILE):
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Файл конфигурации {filepath} не найден")
        with open(filepath, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data["crm_webhook_url"].rstrip("/")  # возвращаем адрес без слэша в конце

    # отправка post-запроса к методу rest api crm с обработкой ошибок
    def call_crm_method(webhook_url, method, payload):
        url = f"{webhook_url}/{method}.json"
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            return response.json()  # возвращаем распарсенный ответ сервера
        except requests.exceptions.RequestException as err:
            print(f"[Ошибка соединения с CRM ({method})]: {err}")
            return None

    # расчёт параметров заказа по матрице из базы данных
    def calculate_order_params(record):
        elements = MatrixElement.objects.filter(matrix=record, is_transposed=False)
        total_sum = round(sum(el.value for el in elements), 2)
        elements_count = record.rows * record.cols
        # расчётная стоимость обработки (базовая ставка + сумма модулей элементов)
        estimated_cost = round(1000.0 + sum(abs(el.value) * 10 for el in elements), 2)

        last_log = (
            OperationLog.objects.filter(matrix=record, action_type="EXPERT_ANALYZE")
            .order_by("-date")
            .first()
        )
        expert_info = last_log.details if last_log else "Анализ не проводился"

        return {
            "title": f"Расчёт заказа по матрице #{record.id} ({record.name})",
            "rows": record.rows,
            "cols": record.cols,
            "elements_count": elements_count,
            "total_sum": total_sum,
            "status": record.status,
            "estimated_cost": estimated_cost,
            "expert_info": expert_info,
        }

    # операция 1: получение списка сделок в crm по названию
    def get_deals_by_title(webhook_url, deal_title):
        payload = {
            "filter": {"TITLE": deal_title},
            "select": ["ID", "TITLE"],
        }
        res = call_crm_method(webhook_url, "crm.deal.list", payload)
        if res and "result" in res:
            return res["result"]  # возвращаем список найденных сделок
        return []

    # операция 2: создание карточки сделки с расчётными параметрами матрицы
    def send_matrix_deal(webhook_url, db_id):
        try:
            record = MatrixRecord.objects.get(id=db_id)
        except MatrixRecord.DoesNotExist:
            print(f"Матрица с ID={db_id} не найдена в базе данных")
            return None

        params = calculate_order_params(record)

        # проверяем текущее состояние сделок в crm (операция 1)
        existing_deals = get_deals_by_title(webhook_url, params["title"])
        print(f"Найдено сделок с таким названием в CRM: {len(existing_deals)}")

        # формируем поля карточки сделки для битрикс24 (операция 2)
        comments = (
            f"Размерность: {params['rows']}x{params['cols']} ({params['elements_count']} эл.) | "
            f"Сумма элементов: {params['total_sum']} | "
            f"Статус: {params['status']} | "
            f"Заключение ЭС: {params['expert_info']}"
        )

        deal_payload = {
            "fields": {
                "TITLE": params["title"],
                "OPPORTUNITY": params["estimated_cost"],
                "CURRENCY_ID": "RUB",
                "COMMENTS": comments,
            }
        }

        deal_res = call_crm_method(webhook_url, "crm.deal.add", deal_payload)
        if deal_res and "result" in deal_res:
            deal_id = deal_res["result"]
            OperationLog.objects.create(
                matrix=record,
                action_type="CRM_SEND",
                details=f"Создана сделка в CRM ID={deal_id}",
            )
            print(f"Сделка успешно создана в CRM! ID сделки: {deal_id}")
            return deal_id
        return None

    # точка входа для тестового запуска модуля
    def main():
        try:
            crm_url = load_config()
        except FileNotFoundError as err:
            print(err)
            return

        records = MatrixRecord.objects.all()
        if not records.exists():
            print("В базе данных нет матриц для отправки в CRM")
            return

        for rec in records:
            print(f"\n--- Отправка матрицы ID={rec.id} ({rec.name}) ---")
            send_matrix_deal(crm_url, rec.id)

    if __name__ == "__main__":
        main()
