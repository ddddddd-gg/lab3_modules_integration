# Документация модуля экспертной системы (src/expert_system.py)

## 1. Назначение и архитектура
Модуль реализует продукционную экспертную систему с прямым логическим выводом (Forward Chaining) для выбора метода обработки матрицы по её размеру (`rows`, `cols`) и типу элементов (`int`, `float`, `none`).

## 2. База знаний (`src/rules.json`)
- **R1, R5** — определение формы матрицы (`is_square = True / False`).
- **R2, R3, R4** — классификация размерности (`small` <= 25, `mid` 26..100, `big` > 100).
- **R6, R7, R8** — определение типа элементов и выдача рекомендации (`round up to 2`, `error: invalid type`).

## 3. Эндпоинты REST API (Django REST Framework)
- `POST /api/expert/analyze/` — анализ матрицы по переданному массиву `matrix` или по `matrix_id` из БД.
- `GET, POST /api/expert/rules/` — просмотр и пополнение базы правил `rules.json` без правки кода.
- `GET, POST /api/matrices/{id}/expert_analyze/` — анализ сохранённой матрицы из БД с записью результата в `OperationLog`.
