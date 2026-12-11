try:
    import json
    import os
    import sys
    import django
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

    RULES_FILE = os.path.join(current_dir, "rules.json")

    # загрузка правил из внешнего файла rules.json
    def load_rules(filepath=RULES_FILE):
        if not os.path.exists(filepath):
            print(f"Ошибка: файл {filepath} не найден")
            return []
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)

    # сохранение правил во внешний файл rules.json
    def save_rules(rules, filepath=RULES_FILE):
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(rules, file, ensure_ascii=False, indent=2)

    # определение типа элементов матрицы
    def get_type(matrix, n, m):
        tpe = "int"
        for i in range(n):
            for j in range(m):
                val = str(matrix[i][j])
                if "." in val:
                    try:
                        num = float(val)
                    except (TypeError, ValueError):
                        return "none"
                    else:
                        # если число из БД вида 2.0 (без дробной части), считаем целым
                        if num.is_integer() and not isinstance(matrix[i][j], str):
                            matrix[i][j] = int(num)
                        else:
                            matrix[i][j] = num
                            tpe = "float"
                else:
                    try:
                        matrix[i][j] = int(val)
                    except (TypeError, ValueError):
                        return "none"
        return tpe

    # механизм прямого вывода и подсистема объяснений
    def rules_checker(n, m, matrix, filepath=RULES_FILE):
        rules = load_rules(filepath)
        tpe = get_type(matrix, n, m)

        # рабочая память с исходными фактами и константами для условий без кавычек
        facts = {
            "rows": n,
            "cols": m,
            "type": tpe,
            "is_square": None,
            "size": "",
            "int": "int",
            "float": "float",
            "none": "none",
            "small": "small",
            "mid": "mid",
            "big": "big",
        }

        recommendations = []
        applied_rules = []

        # последовательная проверка правил из базы знаний
        for rule in rules:
            try:
                if eval(rule["condition"], {"__builtins__": {}}, facts):
                    action_text = rule["action"]

                    # сохраняем сработавшее правило для объяснения (Уровень 2)
                    if action_text:
                        applied_rules.append(
                            f"{rule['id']}: ЕСЛИ ({rule['condition']}) ТО ({action_text})"
                        )
                    else:
                        applied_rules.append(
                            f"{rule['id']}: ЕСЛИ ({rule['condition']}) ТО (доп. действия не требуются)"
                        )

                    # обработка действия: установка факта (через ==) или вывод рекомендации
                    if "==" in action_text:
                        key, val = action_text.split("==", 1)
                        key = key.strip()
                        val = val.strip()
                        if val == "True":
                            facts[key] = True
                        elif val == "False":
                            facts[key] = False
                        else:
                            facts[key] = val
                        recommendations.append(f"Установлен факт: {key} = {facts[key]}")
                    elif action_text != "":
                        recommendations.append(f"Рекомендация: {action_text}")
                    else:
                        recommendations.append(
                            "Рекомендация: стандартная обработка без изменений"
                        )

            except Exception as err:
                print(f"Ошибка при проверке правила {rule.get('id')}: {err}")

        print("-------------------Результат----------------")
        for rec in recommendations:
            print(f"- {rec}")

        print("-------------Объяснение вывода--------------")
        for step in applied_rules:
            print(f"* {step}")

        return recommendations, applied_rules

    # чтение матрицы из БД и запись в OperationLog
    def analyze_db_matrix(db_id, filepath=RULES_FILE):
        record = MatrixRecord.objects.get(id=db_id)
        elements = MatrixElement.objects.filter(matrix=record, is_transposed=False)

        grid = [[0.0 for _ in range(record.cols)] for _ in range(record.rows)]
        for el in elements:
            grid[el.row_idx][el.col_idx] = el.value

        recommendations, applied_rules = rules_checker(
            record.rows, record.cols, grid, filepath
        )

        OperationLog.objects.create(
            matrix=record,
            action_type="EXPERT_ANALYZE",
            details="; ".join(recommendations),
        )

        return {
            "matrix_id": record.id,
            "name": record.name,
            "rows": record.rows,
            "cols": record.cols,
            "recommendations": recommendations,
            "explanation": applied_rules,
        }

    # ввод размерности матрицы
    def size_input():
        print("---------------Ввод размерности-------------")
        while True:
            n = input("Введите количество строк: ")  # строк
            try:
                n = int(n)
                if n < 1:
                    print("Ввод должен быть больше 0!")
                    continue
            except ValueError:
                print("Недопустимый ввод, повторите попытку")
            else:
                break

        while True:
            m = input("Введите количество столбцов: ")  # столбцов
            try:
                m = int(m)
                if m < 1:
                    print("Ввод должен быть больше 0!")
                    continue
            except ValueError:
                print("Недопустимый ввод, повторите попытку")
            else:
                break

        return n, m

    # ввод элементов матрицы
    def elems_input(n, m):
        print("-----------Ввод элементов матрицы-----------")
        matrix = []
        for i in range(n):
            matrix.append([])
            print(f"---Строка {i + 1}/{n}")
            for j in range(m):
                matrix[i].append(input(f"-----Элемент {j + 1}/{m}: "))
        return matrix

    # добавление нового правила через консоль в rules.json
    def add_new_rule(filepath=RULES_FILE):
        print("----------Добавление нового правила---------")
        rules = load_rules(filepath)
        rule_id = f"R{len(rules) + 1}"

        print(
            "Доступные переменные: rows, cols, type (int / float / none), is_square, size"
        )
        condition = input("Введите условие (например, rows == 1 or cols == 1): ")
        action = input(
            "Введите рекомендованное действие (например, is_vector == True): "
        )

        new_rule = {"id": rule_id, "condition": condition, "action": action}
        rules.append(new_rule)
        save_rules(rules, filepath)
        print(f"Правило {rule_id} успешно добавлено в {filepath}!")

    # главная функция с консольным меню
    def main():
        run = True
        while run:
            print("====================Меню====================")
            print("1 - Ввести матрицу и получить рекомендацию")
            print("2 - Добавить новое правило в rules.json")
            print("3 - Проверить матрицу из базы данных по ID")
            print("0 - Выход")
            choice = input("Выберите действие: ")

            if choice == "1":
                n, m = size_input()
                matrix = elems_input(n, m)
                rules_checker(n, m, matrix)
            elif choice == "2":
                add_new_rule()
            elif choice == "3":
                try:
                    db_id = int(input("Введите ID матрицы из БД: "))
                    analyze_db_matrix(db_id)
                except ValueError:
                    print("ID должен быть целым числом")
                except MatrixRecord.DoesNotExist:
                    print("Матрица с таким ID не найдена в базе данных")
            elif choice == "0":
                run = False
                break
            else:
                print("Такого варианта нет, повторите попытку")

            while run:
                a = input("\nВернуться в меню? [д - да, н - нет]: ")
                if a.lower() == "д":
                    print("\n\n")
                    break
                elif a.lower() == "н":
                    run = False
                    break
                else:
                    print("Такого варианта нет, повторите попытку")


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix_site.settings")
if not django.apps.apps.ready:
    django.setup()

if __name__ == "__main__":
    main()
