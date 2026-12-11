# @title Анализ последовательности чисел
# @summary Шаблон для поиска пар соседних элементов, кратных минимуму.
# @tag файлы, пары, кратность

# @warning ! Шаблон не проверялся на практике

# @section Шаблон
d = [int(x) for x in open('1.txt')]
n = []
a = [x for x in d if x % 6 == 0]
m = min(a)

for i in range(len(d) - 1):
    s = d[i] + d[i + 1]
    if m % 6 == 0:
        if d[i] % m == 0 and d[i + 1] % m == 0:
            n.append(s)

print(len(n), max(n))
