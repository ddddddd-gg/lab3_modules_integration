# база знаний для уровня 1

def rules_checker(n, m, matrix):

    tpe = get_type(matrix, n, m)
    print("-------------------Результат----------------")
    if n == m:   # R1
        print(f"Данная матрица {n}x{m} - квадратная\n-Рекомендация:\n\t-установить факт [is_squre == True]")
    if n*m <= 25:   # R2
        print(f"Данная матрица {n}x{m} - маленькая\nРекомендация:\n\t-установить факт [size == small]")
    if n*m > 25 and n*m <= 100:    #R3
        print(f"Данная матрица {n}x{m} - средняя\nРекомендация:\n\t-установить факт [size == mid]")
    if n*m > 100:    #R4
        print(f"Данная матрица {n}x{m} - большая\n:Рекомендация\n\t-установить факт [size == big]")
    if n != m:    #R5
        print(f"Данная матрица {n}x{m} - прямоугольная\nРекомендация:\n\t-установить факт [is_square == False]")
    if tpe == "int":    #R6
        print(f"Данная матрица {n}x{m} - целочисленная\nРекомендация:\n\t-установить факт [type == int]")
    if tpe == "float":    #R7
        print(f"Данная матрица {n}x{m} - вещественная\nРекомендация:\n\t-установить факт [type == float]\n\t-округлить числа до 2 знаков после запятой")
    if tpe == "none":    #R8
        print(f"Ошибка: тип данной матрицы {n}x{m} неопределен\nРекомендация:\n\t-установить факт [error: invalid type]")


def get_type(matrix, n, m):
    tpe = ""
    for i in range(n):
        for j in range(m):
            if "." in matrix[i][j]:
                try:
                    matrix[i][j] = float(matrix[i][j])
                except (TypeError, ValueError):
                    tpe = "none"
                    return tpe
                else:
                    tpe = "float"
                    return tpe    # если хотя бы один элемент float - все остальные тоже
            else:
                try:
                    matrix[i][j] = int(matrix[i][j])
                except (TypeError, ValueError):
                    tpe = "none"
                    return tpe
                else:
                    tpe = "int"
    return tpe


def size_input():

    print("---------------Ввод размерности-------------")
    while True:
        n = input("Введите количество строк: ")    # строк
        try: 
            n = int(n)
        except ValueError:
            print("Недопустимый ввод, повторите попытку")
        else:
            break
    while True:
        m = input("Введите количество столбцов: ")    # столбцов
        try: 
            m = int(m)
        except ValueError:
            print("Недопустимый ввод, повторите попытку")
        else:
            break
    return n, m
        

def elems_input(n, m):

    print("-----------Ввод элементов матрицы-----------")
    matrix = []
    for i in range(n):
        matrix.append([])
        print(f"---Строка {i+1}/{n}")
        for j in range(m):
            matrix[i].append(input(f"-----Элемент {j+1}/{m}: "))
    return matrix


def main():

    run = True
    while run:
        n, m = size_input()
        matrix = elems_input(n, m)
        rules_checker(n, m, matrix)

        while True:
            a = input("Продолжить? [д - да, н - нет]: ")
            if a.lower() == 'д':
                print("\n\n")
                break
            elif a.lower() == 'н':
                run = False
                break
            else:
                print("Такого варианта нет, повторите попытку")


if __name__ == '__main__':
    main()