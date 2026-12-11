# @title Анализ файла со строками чисел
# @summary Поиск строк по количеству повторов и максимуму.
# @tag файлы, повторения, статистика

# @warning ! Шаблон не проверялся на практике

# @section Шаблон
k = 0
for a in open('3.txt'):
    a = [int(x) for x in a.split()]
    nepov = [x for x in a if a.count(x) == 1]
    pov = [x for x in a if a.count(x) == 2]
    pov2 = [x for x in a if a.count(x) == 3]
    if len(pov) == 2 and len(pov2) == 3 and len(nepov) == 1:
        if max(pov + pov2) > max(nepov):
            k += 1
print(k)
