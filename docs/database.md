# Документация базы данных и REST API

## Описание схемы базы данных (PostgreSQL, 3НФ)

База данных `matrix_db` спроектирована в третьей нормальной форме (3НФ) и состоит из трёх связанных таблиц:

1. **`matrix_app_matrixrecord` (Паспорт матрицы):**
   - `id` (SERIAL, PK) — уникальный идентификатор матрицы.
   - `name` (VARCHAR(100)) — название матрицы.
   - `rows` (INTEGER) — количество строк.
   - `cols` (INTEGER) — количество столбцов.
   - `status` (VARCHAR(20)) — статус обработки (`created` или `transposed`).
   - `date` (TIMESTAMP) — дата и время создания записи.

2. **`matrix_app_matrixelement` (Элементы матрицы):**
   - `id` (SERIAL, PK) — уникальный идентификатор элемента.
   - `matrix_id` (INTEGER, FK -> `matrix_app_matrixrecord.id`) — ссылка на матрицу.
   - `row_idx` (INTEGER) — индекс строки (начиная с 0).
   - `col_idx` (INTEGER) — индекс столбца (начиная с 0).
   - `value` (DOUBLE PRECISION) — числовое значение ячейки.
   - `is_transposed` (BOOLEAN) — признак принадлежности к транспонированной матрице.

3. **`matrix_app_operationlog` (Журнал операций и настроек):**
   - `id` (SERIAL, PK) — уникальный идентификатор записи.
   - `matrix_id` (INTEGER, FK -> `matrix_app_matrixrecord.id`, NULL) — ссылка на матрицу.
   - `action_type` (VARCHAR(50)) — тип события (`CREATE`, `TRANSPOSE`, `PREFERENCE`).
   - `details` (TEXT) — описание выполненного действия.
   - `user_sort` (VARCHAR(30)) — сохранённая настройка сортировки пользователя.
   - `date` (TIMESTAMP) — время события.

---

## Описание методов REST API

Базовый URL: `http://127.0.0`
Интерактивная документация Swagger UI: `http://127.0.0docs/`

- `GET /api/matrices/` — получить список всех матриц.
- `POST /api/matrices/` — создать и сохранить новую матрицу в БД.
- `GET /api/matrices/{id}/` — получить подробную информацию о матрице, её элементах и логах.
- `PUT /api/matrices/{id}/` — обновить метаданные матрицы (например, название).
- `DELETE /api/matrices/{id}/` — удалить матрицу и все её элементы из БД.
- `POST /api/matrices/{id}/transpose/` — выполнить транспонирование матрицы и сохранить результат.

---

## Примеры запросов и ответов

### Создание матрицы (`POST /api/matrices/`)
**Запрос (JSON):**
```json
{
  "name": "Матрица А",
  "matrix_data": [,
    [4, 5, 6]
  ]
}
```

**Ответ (`201 Created`):**
```json
{
  "id": 1,
  "name": "Матрица А",
  "rows": 2,
  "cols": 3,
  "status": "created",
  "date": "2026-12-02T15:10:00Z",
  "elements": [
    {"row_idx": 0, "col_idx": 0, "value": 1.0, "is_transposed": false},
    {"row_idx": 0, "col_idx": 1, "value": 2.0, "is_transposed": false}
  ],
  "logs": [
    {"action_type": "CREATE", "details": "Создана матрица 2x3 через веб-интерфейс", "date": "2026-12-02T15:10:00Z"}
  ]
}
```

### Транспонирование матрицы (`POST /api/matrices/1/transpose/`)
**Ответ (`200 OK`):**
```json
{
  "id": "1",
  "status": "transposed",
  "transposed_matrix": [
    [1.0, 4.0],
    [2.0, 5.0],
    [3.0, 6.0]
  ]
}
```
