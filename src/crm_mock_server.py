try:
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import json
except ImportError:
    print("Критическая ошибка при импорте модулей")
else:
    # локальное хранилище контактов и сделок эмулятора
    CRM_DB = {"contacts": [], "deals": []}

    # обработчик http-запросов к локальному api crm
    class MockCRMHandler(BaseHTTPRequestHandler):

        # отправка json-ответа клиенту
        def _send_json(self, data, status=200):
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            )  # кодируем ответ в utf-8

        # обработка get-запроса для просмотра базы в браузере
        def do_GET(self):
            self._send_json(
                {"status": "CRM Mock Server is running", "database": CRM_DB}
            )

        # обработка post-запросов методов rest api
        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length).decode("utf-8")
            payload = json.loads(raw) if raw else {}

            method = self.path.strip("/").split("/")[-1].replace(".json", "")
            fields = payload.get("fields", payload)

            if method == "crm.contact.add":
                new_id = len(CRM_DB["contacts"]) + 1
                record = {"ID": new_id, **fields}
                CRM_DB["contacts"].append(record)
                print(f"[CRM] Создан контакт ID={new_id}: {record}")
                self._send_json({"result": new_id})

            elif method == "crm.deal.list":
                filter_data = payload.get("filter", {})
                title_filter = filter_data.get("TITLE")
                matched = [
                    d
                    for d in CRM_DB["deals"]
                    if not title_filter or d.get("TITLE") == title_filter
                ]
                print(f"[CRM] Поиск сделок ({filter_data}): найдено {len(matched)}")
                self._send_json({"result": matched})

            elif method == "crm.deal.add":
                new_id = len(CRM_DB["deals"]) + 1
                record = {"ID": new_id, **fields}
                CRM_DB["deals"].append(record)
                print(f"[CRM] Создана сделка ID={new_id}: {record}")
                self._send_json({"result": new_id})

            elif method == "crm.deal.update":
                deal_id = payload.get("id")
                for deal in CRM_DB["deals"]:
                    if deal["ID"] == deal_id:
                        deal.update(fields)
                        print(f"[CRM] Обновлена сделка ID={deal_id}: {deal}")
                        self._send_json({"result": True})
                        return
                self._send_json({"error": "Deal not found"}, status=404)

            else:
                print(f"[CRM] Вызван метод {method}: {fields}")
                self._send_json({"result": 1, "method": method})

    # запуск локального сервера эмулятора
    def main():
        host, port = "127.0.0.1", 8080
        print(f"Эмулятор CRM запущен: http://{host}:{port}/rest/1/test/")
        print("Просмотр базы в браузере: http://127.0.0")
        HTTPServer((host, port), MockCRMHandler).serve_forever()

    if __name__ == "__main__":
        main()
