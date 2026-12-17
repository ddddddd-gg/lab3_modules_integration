from numpy import average


try:
    import json
    import logging
    import os
    import sys
    import django
    import time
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
    LOG_FILE = os.path.join(current_dir, "crm_sync.log")

    # настройка логирования обмена данными в файл crm_sync.log
    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
    )

    # загрузка адреса вебхука crm из файла конфигурации
    def load_config(filepath=CONFIG_FILE):
        if not os.path.exists(filepath):
            logging.error(f"Файл конфигурации не найден: {filepath}")
            raise FileNotFoundError(f"Файл конфигурации {filepath} не найден")
        with open(filepath, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data["crm_webhook_url"].rstrip("/")  # возвращаем адрес без слэша в конце

    # отправка post-запроса к методу rest api crm с логированием и обработкой ошибок
    def call_crm_method(webhook_url, method, payload):
        url = f"{webhook_url}/{method}.json"
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            result = response.json()
            logging.info(
                f"Операция: {method} | HTTP статус: {response.status_code} | Ответ: {result}"
            )
            return result  # возвращаем распарсенный json-ответ сервера
        except requests.exceptions.RequestException as err:
            logging.error(f"Операция: {method} | Ошибка соединения: {err}")
            print(f"[Ошибка соединения с CRM ({method})]: {err}")
            return None

    # расчёт параметров заказа по матрице из базы данных
    def calculate_order_params(record):
        total_sum = record.rows * record.cols * 0.1
        elements_count = record.rows * record.cols
        # расчётная стоимость обработки
        estimated_cost = elements_count * 0.1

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

    # проверка наличия дубликата сделки в crm по точному совпадению названия
    def find_existing_deal(webhook_url, deal_title):
        payload = {
            "filter": {"TITLE": deal_title},
            "select": ["ID", "TITLE"],
        }
        res = call_crm_method(webhook_url, "crm.deal.list", payload)
        if res and isinstance(res.get("result"), list) and len(res["result"]) > 0:
            return res["result"][0]["ID"]  # возвращаем id существующей сделки
        return None

    # синхронизация расчётных параметров матрицы в crm с защитой от дубликатов
    def sync_matrix_deal(webhook_url, db_id):
        try:
            record = MatrixRecord.objects.get(id=db_id)
        except MatrixRecord.DoesNotExist:
            logging.warning(f"Матрица ID={db_id} не найдена в базе данных")
            print(f"Матрица с ID={db_id} не найдена в базе данных")
            return None

        params = calculate_order_params(record)

        comments = (
            f"Размерность: {params['rows']}x{params['cols']} ({params['elements_count']} эл.) | "
            f"Сумма элементов: {params['total_sum']} | "
            f"Статус: {params['status']} | "
            f"Заключение ЭС: {params['expert_info']}"
        )

        deal_fields = {
            "TITLE": params["title"],
            "OPPORTUNITY": params["estimated_cost"],
            "CURRENCY_ID": "RUB",
            "COMMENTS": comments,
        }

        # проверяем, существует ли уже сделка для этой матрицы
        existing_id = find_existing_deal(webhook_url, params["title"])

        if existing_id:
            # обновляем существующую сделку вместо создания дубликата
            logging.info(
                f"Найден дубликат сделки ID={existing_id} для матрицы #{db_id}, выполняется обновление"
            )
            update_payload = {"id": existing_id, "fields": deal_fields}
            update_res = call_crm_method(webhook_url, "crm.deal.update", update_payload)
            if update_res and update_res.get("result"):
                OperationLog.objects.create(
                    matrix=record,
                    action_type="CRM_UPDATE",
                    details=f"Обновлена существующая сделка CRM ID={existing_id}",
                )
                print(
                    f"Дубликат предотвращён: обновлена сделка ID={existing_id} для матрицы #{db_id}"
                )
                return existing_id
            return None

        # создаём новую сделку, если дубликатов не найдено
        add_res = call_crm_method(webhook_url, "crm.deal.add", {"fields": deal_fields})
        if add_res and "result" in add_res:
            deal_id = add_res["result"]
            OperationLog.objects.create(
                matrix=record,
                action_type="CRM_SEND",
                details=f"Создана новая сделка CRM ID={deal_id}",
            )
            print(f"Создана новая сделка в CRM! ID сделки: {deal_id}")
            return deal_id

        return None

    # точка входа для запуска синхронизации матриц
    def main():
        try:
            crm_url = load_config()
        except FileNotFoundError as err:
            print(err)
            return

        records = MatrixRecord.objects.all()
        if not records.exists():
            logging.warning("Попытка запуска синхронизации при пустой базе матриц")
            print("В базе данных нет матриц для отправки в CRM")
            return

        elapsed = 0
        logging.info(f"Запуск синхронизации матриц с CRM (всего записей: {records.count()})")
        for rec in records:
            start = time.perf_counter()
            print(f"\n--- Синхронизация матрицы ID={rec.id} ({rec.name}) ---")
            sync_matrix_deal(crm_url, rec.id)
            elapsed += time.perf_counter() - start
            time.sleep(0.6)
        print("Среднее время создания/обновления сделки: ",elapsed / records.count())

    if __name__ == "__main__":
        main()
